"""Explore a local NES library, record input movies, and replay them on another build."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from threading import Timer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from agent import Bloodnes, EXE

FIELDS = ('frame', 'cycles', 'pc', 'image_crc', 'memory_crc', 'jammed')


def signature(report):
    return {field: report[field] for field in FIELDS}


def choices(rng, turn, frames):
    # Always measure the idle counterfactual. Release Start between taps.
    paths = [[[frames, 0, 0]]]
    if turn % 4 == 0:
        paths.append([[2, 8, 0], [frames-2, 0, 0]])
    else:
        paths.append([[frames, 128 | rng.randrange(4), 0]])
    for pad in rng.sample([1, 2, 3, 4, 16, 32, 64, 65, 66, 128, 129, 130, 131], 2):
        paths.append([[frames, pad, 0]])
    return paths


def explore(nes, result, rounds, frames):
    rng = random.Random(result['sha256'])
    screens, memory = set(), set()
    sensitive = 0
    for turn in range(-1, rounds):
        if turn < 0:
            moves = [[150, 0, 0]]
            forecast = None
        else:
            paths = choices(rng, turn, frames)
            trials = nes.request('predict', paths=paths)
            idle = trials[0]
            if any(t['image_crc'] != idle['image_crc'] or
                   t['memory_crc'] != idle['memory_crc'] for t in trials):
                sensitive += 1

            def priority(i):
                t = trials[i]
                # Reproduce a CPU halt first. Otherwise prefer periodic Start
                # taps and inputs whose result differs from waiting.
                return (t['jammed'], turn % 4 == 0 and i == 1,
                        t['image_crc'] != idle['image_crc'], t['image_crc'] not in screens,
                        t['memory_crc'] != idle['memory_crc'], t['memory_crc'] not in memory,
                        i != 0, rng.random())

            selected = max(range(len(paths)), key=priority)
            moves, forecast = paths[selected], trials[selected]
        step = {'moves': moves}
        result['steps'].append(step)
        actual = nes.request('run', moves=moves)
        step['end'] = signature(actual)
        result['mapper'] = actual['mapper']
        screens.add(actual['image_crc'])
        memory.add(actual['memory_crc'])
        if forecast is not None and actual != forecast:
            step['predicted'] = signature(forecast)
            return 'PREDICTION_MISMATCH'
        if actual['jammed']:
            return 'HALT'
    result.update(screens=len(screens), responsive_rounds=sensitive)
    tail = result['steps'][-6:]
    if len({s['end']['image_crc'] for s in tail}) == 1:
        return 'REVIEW_STATIC'
    return 'EXPLORED' if sensitive else 'REVIEW_NO_EFFECT'


def replay(nes, result, movie):
    if not movie['steps']:
        return 'INCOMPLETE'
    for index, step in enumerate(movie['steps']):
        moves = step['moves']
        result['steps'].append({'moves': moves})
        if 'predicted' in step:
            forecast = nes.request('predict', paths=[moves])[0]
        actual = nes.request('run', moves=moves)
        result['mapper'] = actual['mapper']
        end = signature(actual)
        result['steps'][-1]['end'] = end
        if 'predicted' in step and actual != forecast:
            result['steps'][-1]['predicted'] = signature(forecast)
            return 'PREDICTION_MISMATCH'
        if end != step.get('end'):
            result.update(first_difference=index, expected=step.get('end'))
            return 'DIVERGED'
        if actual['jammed']:
            return 'HALT'
    return 'MATCH'


def exercise(path, args, movies):
    key = sha256(path.read_bytes()).hexdigest()
    result = {'sha256': key, 'steps': []}
    if movies is not None and key not in movies:
        return None
    try:
        with Bloodnes(path, executable=args.exe) as nes:
            # Bound hangs inside a single command, including a blocked pipe read.
            def expire():
                result['timeout'] = True
                nes.proc.kill()

            timer = Timer(args.timeout, expire)
            timer.start()
            try:
                if not args.replay:
                    status = explore(nes, result, args.rounds, args.frames)
                else:
                    status = replay(nes, result, movies[key])
            finally:
                timer.cancel()
                timer.join()
    except (BrokenPipeError, RuntimeError, ValueError):
        status = 'ERROR'
    result['status'] = 'TIMEOUT' if result.get('timeout') else status
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--replay', type=Path, help='play the recorded inputs and check each boundary')
    source.add_argument('--retry-review', type=Path, help='explore only review flags from an earlier run')
    parser.add_argument('--exe', type=Path, default=EXE)
    parser.add_argument('--jobs', type=int, default=6)
    parser.add_argument('--rounds', type=int, default=12)
    parser.add_argument('--frames', type=int, default=24)
    parser.add_argument('--timeout', type=int, default=45)
    args = parser.parse_args()
    if not (1 <= args.rounds <= 10000 and 3 <= args.frames <= 900 and
            1 <= args.jobs <= 64 and args.timeout > 0):
        parser.error('invalid exploration budget')
    files = sorted(p for p in args.folder.rglob('*') if p.is_file() and p.suffix.lower() in ('.zip','.nes'))
    if not files:
        parser.error('empty library')
    movies = None
    previous = args.replay or args.retry_review
    if previous:
        movies = {m['sha256']: m for m in map(json.loads, previous.read_text().splitlines())
                  if args.replay or m['status'].startswith('REVIEW_')}
        if not movies:
            parser.error('no matching input movies')
    totals = Counter()
    found = set()
    with args.output.open('x') as out, ThreadPoolExecutor(args.jobs) as pool:
        for result in pool.map(lambda p: exercise(p, args, movies), files):
            if result is None:
                continue
            found.add(result['sha256'])
            totals[result['status']] += 1
            print(json.dumps(result, separators=(',', ':')), file=out, flush=True)
    if movies is not None and movies.keys() - found:
        totals['MISSING'] = len(movies.keys() - found)
    print(dict(totals))
    return int(bool(set(totals) - {'MATCH','EXPLORED','REVIEW_STATIC','REVIEW_NO_EFFECT'}))


if __name__ == '__main__':
    raise SystemExit(main())
