"""Try interactive controller paths for local files without a selected long route.

Outputs are local evidence only. A changing screen does not imply successful
gameplay. Every candidate still requires review against the game's objective.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from hashlib import sha256
from itertools import groupby
import json
import os
from pathlib import Path
import random
from threading import Timer

from compatibility import read_cart
from explore import Bloodnes, SOLID, signature
from playthroughs import HERE


def action(style, phase, gun, target):
    """Return one 60-frame action, keeping opposite directions exclusive."""
    if gun:
        x, y = target
        return [[5, 0, 0, x, y, 1], [55, 0, 0, x, y, 0]]
    direction = (128, 144, 128, 160, 64, 16, 32, 0)[phase % 8]
    if style == 0:
        return [[27, 131, 0], [33, 130, 0]]
    if style == 1:
        return [[6, direction|3, 0], [9, direction, 0]]*4
    if style == 2:
        return [[8, direction, 0], [6, 0, 0], [5, 1, 0], [41, 0, 0]]
    if style == 3:
        return [[8, 1, 0], [7, 0, 0], [9, 2, 0], [36, direction, 0]]
    return [[23, direction|1, 0], [37, direction, 0]]


def encode(steps):
    out = bytearray()
    for n, first, second, *gun in steps:
        out.extend(bytes([0, first, *gun] if gun else [0, first, second])*n)
    return out


def play(nes, folder, digest, rounds, gun, retry):
    rng = random.Random(digest)
    seen = Counter()
    stream = bytearray()
    history = []
    probes = 0
    previous = 0

    def neutral(n, button=0):
        return [n, button, 0, 0, 240, 0] if gun else [n, button, 0]

    def aim():
        sprites = [s for s in nes.sprites() if 8 <= s['y'] < 219]
        if sprites and rng.randrange(3):
            s = rng.choice(sprites)
            return min(255, s['x']+4), s['y']+4
        return rng.randrange(256), rng.randrange(20, 221)

    def advance(steps):
        stream.extend(encode(steps))
        return nes.request('run', moves=steps)

    def record(state):
        mark = signature(state)
        history.append(mark)
        (folder/f"{state['frame']}.png").write_bytes(nes.image())

    if retry:
        # Break fixed-period loops in title animations. Try Start and A at
        # irregular intervals, then sample at a new offset on each pass.
        intro = [neutral(170)]
        for n in (83, 131, 79, 137, 95):
            intro += [neutral(5, 8), neutral(n), neutral(3, 1), neutral(29)]
        state = advance(intro)
    else:
        state = advance([neutral(350)])
    for turn in range(rounds*3):
        if state['jammed']:
            break
        # A decision every ten seconds. Try idle, several movement or
        # shot patterns, and menu confirmation when the screen repeats.
        phase = rng.randrange(8)
        patterns = [0, 1, 2, 3, 4]
        rng.shuffle(patterns)
        patterns = [previous] + [x for x in patterns if x != previous][:2]
        trials = [[neutral(60)]] + [[neutral(3, 8), neutral(57)]]
        trials += [action(k, phase, gun, aim() if gun else None) for k in patterns]
        predictions = nes.request('predict', paths=trials)
        idle = predictions[0]
        # Allow Start at each 30-second checkpoint even on animated menus.
        stuck = (turn < 2 or turn % 3 == 0 or seen[state['image_crc']] > 1 or
                 state['image_crc'] in SOLID)

        def rank(i):
            t = predictions[i]
            picture = t['image_crc']
            return (t['jammed'], i == 1 and turn == 0, i != 1 or stuck,
                    picture not in SOLID, picture != idle['image_crc'],
                    not seen[picture], t['memory_crc'] != idle['memory_crc'],
                    i == 1 and stuck, i != 0, rng.random())
        selected = max(range(len(trials)), key=rank)
        probes += len(trials)
        state = advance(trials[selected])
        if state != predictions[selected]:
            record(state)
            return 'prediction mismatch', history, stream, probes
        if state['jammed']:
            break
        if selected >= 2:
            previous = patterns[selected-2]
        for i in range(9):
            steps = action(previous, phase+i+1, gun, aim() if gun else None)
            state = advance(steps)
            if state['jammed']:
                break
        if retry and not state['jammed']:
            state = advance([neutral(rng.randrange(11, 104))])
        seen[state['image_crc']] += 1
        if turn % 3 == 2 and not state['jammed']:
            record(state)
    if not history or state['frame'] != history[-1]['frame']:
        record(state)
    status = 'halt' if state['jammed'] else 'captured'
    return status, history, stream, probes


def environment():
    return dict(os.environ, BLOODNES_REGION='ntsc', BLOODNES_POWER_RAM='zero',
                BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')


def replay(nes, data, stream):
    """Replay only the selected controls, without any prediction or branching."""
    if sha256(stream).hexdigest() != data['stream_sha256']:
        raise ValueError('controller stream changed')
    width = {'frames': 3, 'zapper': 5}[data['device']]
    if not stream or len(stream) % width or not data['checks']:
        raise ValueError('missing or malformed capture')
    pos = 0
    for check in data['checks']:
        stop = width*check['frame']
        if not pos < stop <= len(stream):
            raise ValueError('invalid checkpoint frame')
        moves = []
        rows = (stream[i:i+width] for i in range(pos, stop, width))
        for row, repeat in groupby(rows):
            if row[0]:
                raise ValueError('unexpected reset')
            n = sum(1 for _ in repeat)
            if width == 3:
                moves.append([n, row[1], row[2]])
            else:
                moves.append([n, row[1], 0, *row[2:]])
        for start in range(0, len(moves), 128):
            actual = nes.request('run', moves=moves[start:start+128])
        if signature(actual) != check:
            raise ValueError(f"replay diverged at frame {check['frame']}")
        pos = stop
    if pos != len(stream) and not data['checks'][-1]['jammed']:
        raise ValueError('extra input after final checkpoint')
    return len(data['checks'])


def verify(path, out):
    data = json.loads((out/'evidence.json').read_text())
    if path.name != data['file'] or sha256(path.read_bytes()).hexdigest() != data['sha256']:
        raise ValueError('cartridge changed')
    if (data['status'] not in ('captured', 'halt') or not data['checks'] or
            data['checks'][-1]['jammed'] != (data['status'] == 'halt')):
        raise ValueError('inconsistent capture status')
    with Bloodnes(path, env=environment()) as nes:
        timer = Timer(600, nes.proc.kill)
        timer.start()
        try:
            points = replay(nes, data, (out/'inputs.bin').read_bytes())
        finally:
            timer.cancel()
            timer.join()
    return points, data['checks'][-1]['frame']


def verify_report(roms, folder, jobs):
    with (folder/'report.csv').open() as file:
        rows = list(csv.DictReader(file))
    if not rows or len({r['file'] for r in rows}) != len(rows):
        raise ValueError('empty or duplicate scouting report')
    pending = {}
    with ThreadPoolExecutor(jobs) as pool:
        for row in rows:
            name = row['file']
            key = sha256(os.fsencode(name)).hexdigest()[:16]
            if (not name or Path(name).name != name or key != row['key'] or
                    row['status'] not in ('captured', 'halt')):
                raise ValueError(f'invalid or incomplete capture for {name}')
            data = json.loads((folder/key/'evidence.json').read_text())
            if (data['status'] != row['status'] or not data['checks'] or
                    str(data['checks'][-1]['frame']) != row['frames']):
                raise ValueError(f'report disagrees with evidence for {name}')
            pending[pool.submit(verify, roms/name, folder/key)] = name
        checks = frames = 0
        for job in as_completed(pending):
            n, length = job.result()
            print('MATCH', pending[job], length, flush=True)
            checks += n
            frames += length
    print(f'{len(rows)} files matched, {checks} checkpoints, {frames} frames')
    return int(any(row['status']=='halt' for row in rows))


def scout(path, folder, digest, rounds, retry=False):
    gun = path.name.startswith(('Freedom Force', 'Shooting Range', 'Barker Bill', "Hogan's Alley"))
    key = sha256(os.fsencode(path.name)).hexdigest()[:16]
    out = folder/key
    out.mkdir()
    with Bloodnes(path, env=environment()) as nes:
        timer = Timer(600, nes.proc.kill)
        timer.start()
        try:
            status, checks, stream, probes = play(nes, out, digest, rounds, gun, retry)
        finally:
            timer.cancel()
            timer.join()
    (out/'inputs.bin').write_bytes(stream)
    data = dict(file=path.name, cart_sha256=digest, sha256=sha256(path.read_bytes()).hexdigest(),
                device='zapper' if gun else 'frames', stream_sha256=sha256(stream).hexdigest(),
                status=status, checks=checks, probes=probes, retry=retry)
    (out/'evidence.json').write_text(json.dumps(data))
    return dict(file=path.name, key=key, status=status, frames=checks[-1]['frame'],
                screens=len({x['image_crc'] for x in checks}), probes=probes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--rounds', type=int, default=20)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--retry-static', type=Path, metavar='CAPTURE',
                      help='retry files with one or two sampled pictures using different timings')
    mode.add_argument('--alternate-start', action='store_true',
                      help='use alternate menu inputs and varied timing on every unrouted file')
    mode.add_argument('--verify', action='store_true', help='replay a completed report from power-on')
    args = parser.parse_args()
    if not 1 <= args.rounds <= 500 or args.jobs < 1:
        parser.error('expected positive jobs and 1 to 500 rounds')
    if args.verify:
        return verify_report(args.roms, args.output, args.jobs)
    covered = set()
    for manifest in ('playthroughs.csv', 'variant_routes.csv'):
        with (HERE/manifest).open() as file:
            covered.update(r['cart_sha256'] for r in csv.DictReader(file))
    retry = set()
    if args.retry_static:
        with (args.retry_static/'report.csv').open() as file:
            retry = {r['file'] for r in csv.DictReader(file)
                     if r['status'] == 'captured' and int(r['screens']) <= 2}
    jobs = []
    for path in sorted(args.roms.iterdir()):
        if path.is_file() and path.suffix.lower() in ('.nes','.zip'):
            digest = sha256(read_cart(path)[16:]).hexdigest()
            if (path.name in retry if args.retry_static else digest not in covered):
                alternate = args.alternate_start or args.retry_static is not None
                jobs.append((path, args.output, digest, args.rounds, alternate))
    if not jobs:
        parser.error('no eligible cartridges')
    args.output.mkdir(parents=True)
    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool, (args.output/'report.csv').open('x', newline='') as file:
        report = csv.DictWriter(file, ['file','key','status','frames','screens','probes'], lineterminator='\n')
        report.writeheader()
        pending = {pool.submit(scout, *job): job[0] for job in jobs}
        for future in as_completed(pending):
            try:
                row = future.result()
            except (OSError, RuntimeError, ValueError) as exc:
                row = dict(file=pending[future].name,status='error')
                print(row['file'], exc, flush=True)
            report.writerow(row)
            file.flush()
            print(row['status'], row['file'], row.get('frames'), flush=True)
            failed += row['status'] != 'captured'
    return int(failed > 0)


if __name__ == '__main__':
    raise SystemExit(main())
