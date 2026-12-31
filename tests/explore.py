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
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from agent import Bloodnes, EXE

# The native image CRC covers 256x240 raw palette indices.
SOLID = {zlib.crc32(bytes([i])*61440) for i in range(64)}
FIELDS = ('frame', 'cycles', 'pc', 'image_crc', 'memory_crc', 'jammed')


def signature(report):
    return {field: report[field] for field in FIELDS}


def neutral(device, frames):
    if device=='paddle':
        return [frames,0,'paddle',72,0]
    extra = {'zapper': [0,240,0], 'mat': [0], 'four-score': [0,0]}.get(device, [])
    return [frames,0,0,*extra]


def choices(rng, tap, frames, device, nes):
    # Always measure the idle counterfactual. Release Start between taps.
    paths = [[neutral(device, frames)]]
    if device=='paddle':
        # Aim near the lowest object above the bat, with two alternatives.
        objects=[s for s in nes.sprites() if 24<=s['y']<209]
        target=max(objects,key=lambda s:s['y'])['x']-32 if objects else 72
        for i,position in enumerate((max(0,min(144,target)),rng.randrange(145),rng.choice([0,144]))):
            paths.append([[2,8 if tap and i==0 else 0,'paddle',position,int(i==0)],
                          [frames-2,0,'paddle',position,0]])
        return paths
    if device == 'zapper':
        # Keep the aim steady through the target flash. One candidate
        # samples visible sprites, while another samples the whole screen.
        objects = nes.sprites()
        x, y = rng.randrange(256), rng.randrange(240)
        if objects:
            obj = rng.choice(objects)
            x, y = min(255,obj['x']+4), min(239,obj['y']+4)
        pulse = min(5, frames-1)
        for px, py in [(128,120), (x,y), (rng.randrange(256),rng.randrange(240))]:
            start = 8 if tap and len(paths)==1 else 0
            paths.append([[pulse,start,0,px,py,1],[frames-pulse,0,0,px,py,0]])
        return paths
    if device == 'mat':
        paths.append([[2,8,0,1],[frames-2,0,0,0]] if tap else [[frames,0,0,96]])
        paths.append([[frames,0,0,rng.choice([1,2,6,48,96,192,1536])]])
        # Alternate pressure on adjoining sensors at roughly 6 Hz.
        left = rng.choice([16,32,64])
        paths.append([[min(5,frames-i),0,0,left << ((i//5)%2)] for i in range(0,frames,5)])
        return paths
    if device == 'four-score':
        if tap:
            paths.append([[2,8,8,8,8],[frames-2,0,0,0,0]])
        else:
            paths.append([[frames,129,65,130,66]])
        for player in (2,3):
            buttons=[0]*4
            buttons[player]=rng.choice([1,2,4,8,16,32,64,128])
            paths.append([[2,*buttons],[frames-2,0,0,0,0]])
        return paths
    if device == 'two-pads':
        paths.append([[2,8,8],[frames-2,0,0]] if tap else [[frames,129,65]])
        # Team selection often needs separate D-pad and confirm edges.
        button = rng.choice([1,2,4,16,32,64,128])
        paths.append([[2,button,0],[frames-2,0,0]])
        paths.append([[2,0,1],[frames-2,0,0]])
        return paths
    if tap:
        paths.append([[2, 8, 0], [frames-2, 0, 0]])
    else:
        paths.append([[frames, 128 | rng.randrange(4), 0]])
    for pad in rng.sample([1, 2, 3, 4, 16, 32, 64, 65, 66, 128, 129, 130, 131], 2):
        paths.append([[frames, pad, 0]])
    return paths


def explore(nes, result, rounds, frames, device, start_taps, warmup):
    result['device'] = device
    rng = random.Random(result['sha256'])
    screens, memory = set(), set()
    sensitive = 0
    for turn in range(-1, rounds):
        if turn < 0:
            moves = [neutral(device, warmup)]
            forecast = None
        else:
            tap = turn % 4 == 0 and (start_taps is None or turn//4 < start_taps)
            paths = choices(rng, tap, frames, device, nes)
            trials = nes.request('predict', paths=paths)
            idle = trials[0]
            if any(t['image_crc'] != idle['image_crc'] or
                   t['memory_crc'] != idle['memory_crc'] for t in trials):
                sensitive += 1

            def priority(i):
                t = trials[i]
                # Reproduce a CPU halt first. Otherwise prefer periodic Start
                # taps and inputs whose result differs from waiting.
                return (t['jammed'], tap and i == 1,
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
    if len(tail) >= 3 and all(s['end']['image_crc'] in SOLID for s in tail[-3:]):
        return 'REVIEW_SOLID'
    if len({s['end']['image_crc'] for s in tail}) == 1:
        return 'REVIEW_STATIC'
    return 'EXPLORED' if sensitive else 'REVIEW_NO_EFFECT'


def replay(nes, result, movie, *, record=False):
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
        if not record and end != step.get('end'):
            result.update(first_difference=index, expected=step.get('end'))
            return 'DIVERGED'
        if actual['jammed']:
            return 'HALT'
    return 'RECORDED' if record else 'MATCH'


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
                if not (args.replay or args.rerecord):
                    status = explore(nes, result, args.rounds, args.frames, args.device, args.start_taps, args.warmup)
                else:
                    status = replay(nes, result, movies[key], record=bool(args.rerecord))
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
    source.add_argument('--rerecord', type=Path, help='reuse recorded inputs, replacing expected results in a new output file')
    source.add_argument('--retry-review', type=Path, help='explore only review flags from an earlier run')
    parser.add_argument('--device', choices=('pad','two-pads','four-score','zapper','mat','paddle'), default='pad',
                        help='exploration inputs. Replay always uses the recorded devices')
    parser.add_argument('--exe', type=Path, default=EXE)
    parser.add_argument('--jobs', type=int, default=6)
    parser.add_argument('--warmup', type=int, default=150, help='neutral power-on frames before the first action')
    parser.add_argument('--start-taps', type=int, help='limit scheduled Start presses to avoid repeatedly pausing')
    parser.add_argument('--rounds', type=int, default=12)
    parser.add_argument('--frames', type=int, default=24)
    parser.add_argument('--timeout', type=int, default=45)
    args = parser.parse_args()
    if args.start_taps is not None and args.start_taps < 0:
        parser.error('start tap limit must be nonnegative')
    if not (1 <= args.warmup <= 3600 and 1 <= args.rounds <= 10000 and 3 <= args.frames <= 900 and
            1 <= args.jobs <= 64 and args.timeout > 0):
        parser.error('invalid exploration budget')
    inputs = [args.folder] if args.folder.is_file() else args.folder.rglob('*')
    files = sorted(p for p in inputs if p.is_file() and p.suffix.lower() in ('.zip','.nes'))
    if not files:
        parser.error('empty library')
    movies = None
    previous = args.replay or args.rerecord or args.retry_review
    if previous:
        movies = {m['sha256']: m for m in map(json.loads, previous.read_text().splitlines())
                  if args.replay or args.rerecord or m['status'].startswith('REVIEW_')}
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
    return int(bool(set(totals) - {'RECORDED','MATCH','EXPLORED','REVIEW_STATIC','REVIEW_NO_EFFECT','REVIEW_SOLID'}))


if __name__ == '__main__':
    raise SystemExit(main())
