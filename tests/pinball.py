"""Search for a Pinball Game A score rollover using the native agent API."""
import base64
from itertools import groupby
from random import Random

from protocol import Bloodnes

# Six top score digits, balls in reserve, ball center and table indicator.
WATCH = [*range(0x10e, 0x114), 0x151, 0x20, 0x21, 0x60]
PLAYER = [*range(0x100, 0x106), 0x151]
FINISH = 332666
CART = '910ba4505b46a99b3779d84fd22ba8b18f3a649b0c1a11706c4609d06ce0bc18'
START = bytes(7) + bytes([8]) + bytes(298)
LAUNCH = bytes([2])*17 + bytes(5) + bytes([2]) + bytes(50)


def moves(buttons):
    return [[len(list(group)), mask, 'unplugged'] for mask, group in groupby(buttons)]


def points(state):
    return sum(x*10**(5-i) for i, x in enumerate(state[:6]))


def flippers(rng, state, nes):
    # Allow individual and simultaneous flips. Keep an idle branch so
    # the ball can roll past a flipper without disturbing its trajectory.
    trials = [bytes(66)]
    for _ in range(7):
        wait = rng.randrange(19)
        button = rng.choice((1, 16, 17, 17, 17))
        hold = rng.randrange(1, 15)
        release = rng.randrange(2, 15)
        trial = bytes(wait) + bytes([button])*hold + bytes(release) + bytes([17])*6
        trials.append(trial.ljust(66, b'\0'))
    results = nes.request('predict', paths=[moves(t) for t in trials], watch=WATCH)

    def rank(index):
        future = results[index]['watched']
        balls, x, y, table = future[6:]
        score = points(future)
        if points(state) > 960000 and score < 50000:
            score += 1000000
        return balls >= 2, x < 218, table == 32, score + rng.randrange(200) - max(0, y-140)*3

    # Re-evaluate before the end of the prediction window.
    choice = max(range(len(results)), key=rank)
    return trials[choice][:32]


def plan(nes, seed, budget=6000):
    rng = Random(seed)
    stream = bytearray()
    history = []
    saved = high = best_frame = retries = snapshots = 0

    def play(buttons):
        stream.extend(buttons)
        result = nes.request('run', moves=moves(buttons), watch=WATCH)
        if result['jammed']:
            raise ValueError('CPU halted during pinball search')
        return result['watched']

    state = play(START + LAUNCH)
    while len(stream) < FINISH:
        frame = len(stream)
        score = points(state)
        balls, x, y, _ = state[6:]
        if balls < 2 or (frame-best_frame > 3500 and score+3000 < high):
            if len(history) < 2:
                break
            # Broaden the rewind window when the same drain keeps recurring.
            first = max(0, len(history) - 5 - min(retries, 8))
            index = rng.randrange(first, len(history)-1)
            slot, saved, state = history[index]
            nes.request('restore', slot=slot)
            del stream[saved:]
            del history[index+1:]
            retries += 1
            continue
        if score > high:
            high, best_frame, retries = score, frame, 0
        if frame-saved > 145:
            snapshots += 1
            if snapshots > budget:
                break
            used = {entry[0] for entry in history}
            slot = next(n for n in range(16) if n not in used)
            if len(history) >= 15:
                history.pop(0)
            nes.request('save', slot=slot)
            history.append((slot, frame, state))
            saved = frame
        if x >= 218:
            state = play(bytes([2])*rng.randint(13, 23) + bytes(12))
        elif y < 155:
            state = play(bytes(8))
        else:
            state = play(flippers(rng, state, nes))
    if len(stream) != FINISH or high != 999920:
        raise ValueError(f'unexpected search result at {len(stream)}, best score {high}')
    return bytes(stream)


def recording(rom, env):
    with Bloodnes(rom, env=env) as nes:
        buttons = plan(nes, seed=1)
    data = bytearray(len(buttons)*3)
    data[1::3] = buttons
    return bytes(data)


def verify_rollover(nes, buttons):
    """Check the actual transition without branching or loading a save state."""
    peak = 0
    previous = 0
    for start in range(0, len(buttons), 512):
        chunk = buttons[start:start+512]
        result = nes.request('sample', moves=moves(chunk), watch=PLAYER)
        data = base64.b64decode(result['samples'], validate=True)
        if len(data) != 7*len(chunk) or result['end']['jammed']:
            raise ValueError('incomplete pinball sample')
        for i in range(len(chunk)):
            row = data[i*7:i*7+7]
            current = points(row)
            if previous > 990000 and current < 10000 and row[6] >= 2:
                return start + i + 1, previous, current
            peak = max(peak, current)
            previous = current
    raise ValueError(f'no rollover in the recorded inputs, high score {peak}')


if __name__ == '__main__':
    import argparse
    import csv
    from hashlib import sha256
    import os
    from pathlib import Path

    from endings import cartridges

    parser = argparse.ArgumentParser(description='Verify a Pinball score rollover from a survey capture.')
    parser.add_argument('roms', type=Path)
    parser.add_argument('inputs', type=Path)
    args = parser.parse_args()
    with Path(__file__).with_name('playthroughs.csv').open() as file:
        case = next(row for row in csv.DictReader(file) if row['route'] == 'match130')
    data = args.inputs.read_bytes()
    if sha256(data).hexdigest() != case['stream_sha256']:
        parser.error('unexpected Pinball recording')
    env = dict(os.environ, BLOODNES_POWER_RAM='zero', BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    with Bloodnes(cartridges(args.roms)[CART], env=env) as nes:
        frame, before, after = verify_rollover(nes, data[1::3])
    print(f'Pinball score rolled over from {before:,} to {after:,} at frame {frame:,}')
