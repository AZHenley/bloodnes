# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.6.0", "pillow==13.0.0"]
# ///
"""Check long frame-based routes against independent local Libretro cores."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import csv
import json

from compatibility import read_cart
from differential import Image, np, best, core_hosts, edges, reference
from endings import cartridges
from playthroughs import HERE, traces, validate


def original(stream, trim):
    if len(stream) % 3 or not stream or any(cmd>1 for cmd in stream[::3]):
        raise ValueError('not a frame-based standard-pad run, or contains a power cycle')
    if trim < 0 and any(stream[:-trim*3]):
        raise ValueError('non-neutral leading input')
    return bytes(3*trim) + stream if trim > 0 else stream[-trim*3:]


def capture_movie(data,marks):
    movie = bytearray(marks[-1]*3)
    movie[:len(data):3] = data[1::3]
    movie[1:len(data):3] = data[2::3]
    movie[2:len(data):3] = bytes(cmd<<1 for cmd in data[::3])
    for n in marks:
        movie[3*n-1] |= 1
    return movie


def compare_route(case, root, index, hosts, expected, tmp, same_inputs=False):
    path = root/case['route']
    stream = (path/'inputs.bin').read_bytes()
    if sha256(stream).hexdigest() != case['stream_sha256']:
        raise ValueError('input mismatch')
    trace = [json.loads(line) for line in (path/'trace.jsonl').read_text().splitlines()]
    validate(expected, trace)
    shift = 0 if same_inputs else int(case['trim'])
    data = original(stream, shift)
    wanted = [row['frames'] for row in trace]
    marks = sorted({n+shift+i for n in wanted for i in (-1,0,1)})
    movie = capture_movie(data,marks)
    rom, controls = tmp/'game.nes', tmp/'movie.bin'
    rom.write_bytes(read_cart(index[case['cart_sha256']]))
    controls.write_bytes(movie)
    result = []
    for host, env in hosts:
        ref = reference(host, dict(env, BLOODNES_TAS_OPPOSITES='1'),
                        rom, controls, marks, tmp, timeout=1200)
        samples = {}
        for n in wanted:
            with Image.open(path/f'{n}.png') as image:
                rgb = np.asarray(image.convert('RGBA')).copy().view(np.uint32).reshape(240,256)
            samples[n] = best(edges(rgb), {i:ref[n+shift+i] for i in (-1,0,1)})
        result.append(samples)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('roms', type=Path)
    p.add_argument('captures', type=Path, help='playthroughs.py --output folder')
    p.add_argument('--core', action='append', type=Path, required=True)
    p.add_argument('--include', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--same-inputs', action='store_true',
                   help='give reference cores the exact Bloodnes stream, including startup adjustments')
    p.add_argument('--jobs', type=int, default=2)
    args = p.parse_args()
    index = cartridges(args.roms)
    checks = traces(HERE/'route_checks.csv')
    with (HERE/'playthroughs.csv').open() as file:
        cases = [r for r in csv.DictReader(file) if (args.captures/r['route']).is_dir()]
    if not cases or args.jobs < 1:
        p.error('expected matching captures and positive jobs')
    with TemporaryDirectory() as folder, args.output.open('x') as file:
        hosts = list(core_hosts(args, Path(folder).resolve()))

        def check(case):
            key = case['route']
            if case['port2'] in ('mat', 'zapper', 'four-score'):
                return dict(route=key, skipped='accessory input')
            if (case['movie'].endswith('.r08') or case['status']=='halt' or
                    any(cmd>1 for cmd in (args.captures/key/'inputs.bin').read_bytes()[::3])):
                return dict(route=key, skipped='latch input, halt or power cycle')
            with TemporaryDirectory() as tmp:
                results = compare_route(case, args.captures, index, hosts, checks[key],
                                        Path(tmp).resolve(), args.same_inputs)
            return dict(route=key, samples=results, same_inputs=args.same_inputs)

        with ThreadPoolExecutor(args.jobs) as pool:
            for row in pool.map(check, cases):
                print(json.dumps(row), file=file, flush=True)
                print(row['route'], row.get('skipped','compared'), flush=True)


if __name__ == '__main__':
    main()
