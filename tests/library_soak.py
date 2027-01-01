"""Exercise every local game file, including duplicate releases, with controller inputs.

This catches crashes, halts and long periods of identical sampled output. It
does not infer progress or completion from a changing picture.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
from types import SimpleNamespace
from zipfile import BadZipFile
import subprocess

from compatibility import read_cart
from endings import ROOT
import explore


def stream():
    data = bytearray()
    # Boot and confirm. Alternate sustained platformer, vertical shooter,
    # menu navigation and action patterns, with periodic attempts to restart.
    for segment in range(10):
        for t in range(1800):
            if t < 300:
                buttons = 8 if t in (60, 61, 195, 196) else int(t % 31 < 4)
            else:
                mode = segment % 5
                if mode == 0:
                    buttons = 130 | int(t % 71 < 29)
                elif mode == 1:
                    buttons = (64 if t % 142 < 71 else 128) | (3 if t % 6 < 3 else 0)
                elif mode == 2:
                    buttons = (16, 128, 32, 64, 0)[t//93 % 5] | int(t % 25 < 3)
                elif mode == 3:
                    buttons = (128, 144, 16, 160)[t//67 % 4] | (2 if t % 7 < 4 else 1)
                else:
                    buttons = (0, 32, 0, 128, 0, 16)[t//45 % 6] | int(t % 17 < 3)
            data.extend((0, buttons, 0))
    return bytes(data)


def run(cart, folder, movie, frames):
    digest = sha256(cart.read_bytes()).hexdigest()
    out = folder/(digest+"-"+sha256(os.fsencode(cart.name)).hexdigest()[:12])
    out.mkdir()
    result = dict(file=cart.name, sha256=digest, cart_sha256='', status='error',
                  frames=0, pictures=0, last_video='', last_ram='', pcm='')
    try:
        result['cart_sha256'] = sha256(read_cart(cart)[16:]).hexdigest()
        env = {k:v for k,v in os.environ.items() if not k.startswith('BLOODNES_')}
        cmd = [ROOT/'bin/bloodnes', 'survey', cart, 'frames', movie, str(frames), '0', out]
        proc = subprocess.run(cmd, capture_output=True, env=env, timeout=240)
        (out/'trace.jsonl').write_bytes(proc.stdout)
        (out/'stderr.txt').write_bytes(proc.stderr)
        trace = [json.loads(line) for line in proc.stdout.splitlines()]
        if trace:
            last = trace[-1]
            result.update(frames=last['frames'], pictures=len({x['video'] for x in trace}),
                          last_video=last['video'], last_ram=last['ram'], pcm=last['pcm'])
            if last['halt']:
                result['status'] = 'halt'
            elif proc.returncode == 0 and last['input_frame'] == frames and last['frames'] == frames:
                result['status'] = 'ran'
    except (ValueError, OSError, BadZipFile, RuntimeError, subprocess.SubprocessError) as exc:
        (out/'stderr.txt').write_text(str(exc))
    print(result['status'], result['frames'], cart.name, flush=True)
    return result


def investigate(roms, folder, jobs):
    """Explore the least varied runs again and save replayable branch choices."""
    with (folder/'report.csv').open() as file:
        rows = [r for r in csv.DictReader(file) if r['status']=='ran' and int(r['pictures'])<=2]

    def probe(row):
        name = row['file']
        if not name or name != Path(name).name or name in ('.', '..'):
            raise ValueError('invalid cartridge name')
        path = roms/name
        if sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('cartridge changed since original test')
        # This is a hint for the local filenames. Unrecognized titles get two pads.
        device = 'two-pads'
        if name.startswith(('Stadium Events','Athletic World','World Class Track Meet','Dance Aerobics')):
            device = 'mat'
        elif name.startswith(('Duck Hunt','Freedom Force','Gumshoe','Shooting Range','Mechanized Attack')):
            device = 'zapper'
        args = SimpleNamespace(exe=explore.EXE, timeout=200, replay=False, rerecord=False,
                               rounds=96, frames=37, warmup=350, start_taps=3, device=device)
        result = explore.exercise(path, args, None)
        print(name, device, result['status'], flush=True)
        return result

    failed = False
    with (folder/'probes.jsonl').open('x') as f, ThreadPoolExecutor(jobs) as pool:
        for result in pool.map(probe, rows):
            print(json.dumps(result), file=f, flush=True)
            failed |= result['status'] not in ('EXPLORED','REVIEW_STATIC','REVIEW_NO_EFFECT','REVIEW_SOLID')
    return int(failed)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('roms', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--investigate', action='store_true',
                   help='read the previous report and branch on files with <=2 distinct sampled pictures')
    args = p.parse_args()
    carts = sorted(x for x in args.roms.iterdir() if x.is_file() and x.suffix.lower() in ('.nes','.zip'))
    if not carts or args.jobs < 1:
        p.error('expected game files and positive job count')
    if args.investigate:
        return investigate(args.roms, args.output, args.jobs)
    args.output.mkdir(parents=True)
    movie = args.output/'inputs.bin'
    data = stream()
    movie.write_bytes(data)
    with ThreadPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(lambda path: run(path, args.output, movie, len(data)//3), carts))
    with (args.output/'report.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return int(any(r['status'] != 'ran' for r in rows))


if __name__ == '__main__':
    raise SystemExit(main())
