"""Run the long-form NES regression corpus. Finishing an input is not a win."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import json
import os
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from endings import ROOT, cartridges, inputs
from route_inputs import recording
from match_inputs import MULTICARTS, mario_menu, TEAM_COURSES, super_team
from target_inputs import GALLERIES, gallery_stream
from quiz_inputs import QUIZZES, quiz_stream
from match_inputs import match_stream, tournament, TRACK_MEETS, wild_gunman

HERE = Path(__file__).resolve().parent
FIELDS = ('frames', 'input_frame', 'polls', 'cycles', 'pc', 'halt',
          'video', 'ram', 'samples', 'pcm')


def legacy(row, folder, fetch):
    stream = inputs(row, folder, fetch)
    if 'polls' in row['expected']:
        return 'polls', stream, True
    data = bytearray(len(stream)//2*3)
    data[1::3], data[2::3] = stream[::2], stream[1::2]
    return 'frames', data, True


def poll_stream(data, trim):
    """Adjust only neutral pad pairs at power-on. An r08 row is one latch."""
    if len(data) % 2 or not data or abs(trim) > 8 or trim*2 >= len(data):
        raise ValueError('invalid latch stream or adjustment')
    if trim < 0:
        return bytes(-trim*2) + data
    if any(data[:2*trim]):
        raise ValueError('cannot discard active latch input')
    return data[2*trim:]


def traces(path):
    checkpoints = {}
    with path.open() as file:
        for row in csv.DictReader(file):
            checkpoints.setdefault(row['route'], []).append(
                {key: int(row[key]) for key in FIELDS})
    return checkpoints


def variant_cases(cases):
    """Reuse a pinned controller stream on a different, explicitly named payload."""
    variants = {}
    with (HERE/'variant_routes.csv').open() as f:
        for row in csv.DictReader(f):
            key = row['route']
            base = cases[key]
            if (key in variants or base['cart_sha256'] == row['cart_sha256'] or
                    base['game'] != row['game'] or
                    (base['source'] == 'script' and key not in GALLERIES) or
                    not re.fullmatch('[0-9a-f]{64}', row['cart_sha256'])):
                raise ValueError('invalid variant '+key)
            variants[key] = dict(base, input_cart=base['cart_sha256'], cart_sha256=row['cart_sha256'], frames=row['frames'],
                                 status=row['status'], observation=row['observation'],
                                 first_difference=row['first_difference'])
    return variants


def validate(expected, actual, halt=False):
    for wanted, got in zip(expected, actual):
        diffs = [f'{k}={got[k]} expected {wanted[k]}' for k in FIELDS
                 if wanted[k] != got[k]]
        if diffs:
            raise ValueError(f"checkpoint {wanted['frames']}: " + ', '.join(diffs))
    if len(actual) != len(expected):
        raise ValueError(f'{len(actual)} checkpoints, expected {len(expected)}')
    if halt:
        if not actual or not actual[-1]['halt'] or any(r['halt'] for r in actual[:-1]):
            raise ValueError('expected CPU halt at the final checkpoint')
        return
    if not actual or not actual[-1]['input_frame'] or any(v['halt'] for v in actual):
        raise ValueError('halt or incomplete recording')


def saved_script(case, folder):
    """Reuse controller bytes from an earlier survey, never its emulator state."""
    if folder is None:
        return None
    key = case['route']
    if not re.fullmatch('[a-z]+[0-9]*', key):
        raise ValueError('invalid script route')
    path = folder/key/'inputs.bin'
    if not path.is_file():
        return None
    stream = path.read_bytes()
    if sha256(stream).hexdigest() != case['stream_sha256']:
        raise ValueError('saved controller stream checksum mismatch')
    return stream


def play(case, original, rom, args, work, expected, input_rom=None):
    env = dict(os.environ, BLOODNES_POWER_RAM=case['ram'], BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    if original:
        mode, stream, connected = legacy(original, args.legacy_inputs, args.fetch)
    elif case['source'] == 'script':
        cached = saved_script(case, args.reuse_scripts)
        if cached is not None:
            stream = cached
        elif case['movie'] == 'match131':
            from match_inputs import finish_tecmo_bowl
            with (HERE/'playthroughs.csv').open() as file:
                base = next(r for r in csv.DictReader(file) if r['route'] == 'sub524')
            prefix, two = recording(base, args.inputs, args.fetch)
            if not two or base['cart_sha256'] != case['cart_sha256']:
                raise ValueError('incorrect Tecmo Bowl inputs')
            stream = finish_tecmo_bowl(prefix)
        elif case['movie'] == 'match130':
            import pinball
            if case['cart_sha256'] != pinball.CART:
                raise ValueError('unexpected Pinball cartridge')
            stream = pinball.recording(rom, env)
        elif case['movie'] in ('warp2', 'warp3'):
            size = int(case['movie'][-1])
            if case['cart_sha256'] != MULTICARTS[size][1]:
                raise ValueError('unexpected Mario cartridge')
            # Same warp rescue as legacy12, including the original checksum.
            base = next(r for r in json.loads((HERE/'endings.json').read_text())
                        if r['movie'] == '1715.zip')
            _, stream, _ = legacy(base, args.legacy_inputs, args.fetch)
            stream = mario_menu(size, stream)
        elif case['movie'] in ('duckgame', 'duck2', 'duck3'):
            import record_duck
            size = None if case['movie'] == 'duckgame' else int(case['movie'][-1])
            digest = record_duck.CART if size is None else MULTICARTS[size][1]
            if case['cart_sha256'] != digest:
                raise ValueError('unexpected Duck Hunt cartridge')
            stream = record_duck.recording(rom, env, size)
        elif case['movie'] == 'duel002':
            stream = wild_gunman()
        elif case['movie'] in TEAM_COURSES:
            stream = super_team(TEAM_COURSES[case['movie']])
        elif case['movie'] in GALLERIES:
            stream = gallery_stream(case['movie'], input_rom or rom, env)
        elif case['movie'] in QUIZZES:
            stream = quiz_stream(case['movie'], rom, env)
        elif case['movie'] in TRACK_MEETS:
            stream = tournament(case['movie'])
        else:
            stream = match_stream(case['movie'], int(case['frames']))
        if sha256(stream).hexdigest() != case['input_sha256'] or int(case['trim']):
            raise ValueError('script checksum or alignment mismatch')
        mode, connected = 'frames', case['movie'] != 'match130'
    elif case['source'] == 'r08':
        if not re.fullmatch(r'[A-Za-z0-9_]+\.r08', case['movie']):
            raise ValueError('invalid latch recording name')
        data = inputs(case, args.legacy_inputs, args.fetch)
        mode, stream, connected = 'polls', poll_stream(data, int(case['trim'])), True
    else:
        stream, connected = recording(case, args.inputs, args.fetch)
        mode = 'frames'
    if case['port2'] in ('mat', 'zapper', 'four-score'):
        mode = case['port2']
    if sha256(stream).hexdigest() != case['stream_sha256']:
        raise ValueError('decoded input checksum mismatch')
    if connected != (case['port2'] in ('pad', 'mat', 'zapper', 'four-score')):
        raise ValueError('controller topology mismatch')
    width = {'frames': 3, 'mat': 4, 'zapper': 5, 'four-score': 5}.get(mode)
    if width and len(stream) != width*int(case['frames']):
        raise ValueError('wrong frame count')
    pad = work/'inputs.bin'
    pad.write_bytes(stream)
    cmd = [ROOT/'bin/bloodnes', 'survey', rom, mode, pad, case['frames'], case['tail'], work]
    if not connected:
        cmd.append('--unplugged')
    result = subprocess.run(cmd, env=env, capture_output=True, timeout=1200)
    (work/'trace.jsonl').write_bytes(result.stdout)
    halt = case['status'] == 'halt'
    if result.returncode != (2 if halt else 0):
        message = result.stderr.decode(errors='replace')[-300:]
        raise ValueError(message or f'survey exit {result.returncode}: {result.stdout[-250:]}')
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    validate(expected, rows, halt)
    if not halt and rows[-1]['frames'] != int(case['frames']) + int(case['tail']):
        raise ValueError('unexpected run length')
    if mode == 'polls' and not halt and rows[-1]['polls']*2 != len(stream):
        raise ValueError('unconsumed latch input')
    # The legacy ending assertion belongs only to its original cartridge.
    # A variant has its own checkpoints and may have a different outcome.
    if original and case['cart_sha256'] == original['cart_sha256']:
        for key, value in original['expected'].items():
            if key in rows[-1] and rows[-1][key] != value:
                raise ValueError('original ending check changed: '+key)
    return len(rows), rows[-1]['frames']


def goal_status(cases):
    return 2 if any(c['status'] not in ('ending', 'result') for c in cases) else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('roms', type=Path)
    p.add_argument('--fetch', action='store_true', help='fetch missing controller files only')
    p.add_argument('--inputs', type=Path, default=ROOT/'.cache/campaign/inputs')
    p.add_argument('--legacy-inputs', type=Path, default=ROOT/'.cache/endings/inputs')
    p.add_argument('--output', type=Path, help='new directory for pictures, traces and failures')
    p.add_argument('--route', action='append', help='restrict to a route ID (repeatable)')
    p.add_argument('--jobs', type=int, default=4)
    p.add_argument('--reuse-scripts', type=Path, metavar='CAPTURES',
                   help='reuse verified script inputs from an earlier --output folder')
    p.add_argument('--variants', action='store_true',
                   help='use alternate cartridges with their own checkpoints')
    p.add_argument('--require-goals', action='store_true', help='require an ending or result on every route')
    args = p.parse_args()
    with (HERE/'playthroughs.csv').open() as f:
        cases = {r['route']: r for r in csv.DictReader(f)}
    if args.variants:
        cases = variant_cases(cases)
    checks = traces(HERE/('variant_checks.csv' if args.variants else 'route_checks.csv'))
    old = {r['movie']: r for r in json.loads((HERE/'endings.json').read_text())}
    if cases.keys() != checks.keys() or not cases:
        p.error('missing routes or checkpoints')
    if args.route:
        if set(args.route) - cases.keys():
            p.error('unknown route')
        cases = {key: cases[key] for key in args.route}
    if args.jobs < 1:
        p.error('expected positive job count')
    index = cartridges(args.roms)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
    for folder in (args.inputs, args.legacy_inputs):
        folder.mkdir(parents=True, exist_ok=True)

    def check(case):
        key = case['route']
        original = old[case['movie']] if case['source']=='legacy' else None
        try:
            rom = index.get(case['cart_sha256'])
            if not rom:
                raise ValueError('no matching cartridge')
            with TemporaryDirectory() as tmp:
                work = Path(tmp)
                if args.output:
                    work = args.output/key
                    work.mkdir()
                # Generate adaptive inputs on the source cartridge. The alternate
                # copy must receive the identical sequence, even if the game diverges.
                source = index[case['input_cart']] if 'input_cart' in case and key in GALLERIES else rom
                points, frames = play(case, original, rom, args, work, checks[key], source)
        except (ValueError, OSError, KeyError, BadZipFile, subprocess.SubprocessError) as e:
            print('FAIL', key, case['game'], str(e), flush=True)
            if args.output:
                (args.output/(key+'.error')).write_text(str(e)+'\n')
            return 0, 0
        print('MATCH', key, case['game'], case['status'], frames, flush=True)
        return points, frames

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(check, cases.values()))
    passed = sum(int(bool(n)) for n, _ in results)
    print(f'{passed}/{len(cases)} traces matched, {sum(n for n,_ in results)} checkpoints, '
          f'{sum(f for _,f in results)} frames')
    if passed != len(cases):
        return 1
    counts = Counter(c['status'] for c in cases.values())
    print(counts['ending'], 'recordings reached an ending')
    print(counts['result'], 'recordings met another goal')
    print(counts['milestone'], 'recordings reached a milestone only')
    print(counts['draw'], 'completed matches drawn')
    print(counts['loss'], 'completed matches lost')
    print(counts['miss'], 'recorded target misses')
    print(counts['halt'], 'known CPU halt reproductions')
    print(counts['review'], 'recordings awaiting outcome review')
    return goal_status(cases.values()) if args.require_goals else 0


if __name__ == '__main__':
    raise SystemExit(main())
