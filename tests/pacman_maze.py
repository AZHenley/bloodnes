"""Check the Namco Pac-Man route maze by maze, including score rollover."""
import argparse
import csv
from hashlib import sha256
from itertools import groupby
import os
from pathlib import Path
import re

from endings import ROOT, cartridges
from playthroughs import HERE, traces
from protocol import Bloodnes
from route_inputs import recording, unpack


# Points on entry to mazes 1 through 23. Difficulty then stays at 22
# (zero based) and the recording repeats a 2,777-frame solution.
START = (0, 2480, 4560, 6840, 9520, 12300, 15480, 19960, 24640, 30920,
         38400, 46480, 55160, 67240, 79520, 91600, 103880, 115960, 128440,
         141320, 153400, 165480, 177760)


def verify_maze(cleared, ram):
    if not 0 <= cleared <= 999:
        raise ValueError('unexpected maze number')
    digits = ram[0x70:0x76]
    if len(digits) != 6 or max(digits) > 9:
        raise ValueError('invalid decimal score')
    score = sum(d*10**i for i, d in enumerate(digits, 1))
    expected = START[cleared] if cleared < 23 else START[-1]+12080*(cleared-22)
    if score != expected % 10000000 or ram[0x68] != min(22, cleared):
        raise ValueError(f'after {cleared} mazes, score {score}, difficulty {ram[0x68]}')
    return score


def markers(movie):
    header = movie.split(b'\n|', 1)[0]
    marks = re.findall(rb'^subtitle (\d+) LEVEL (\d+)\s*$', header, re.M)
    if [int(level) for _, level in marks] != list(range(1, 1000)):
        raise ValueError('unexpected maze annotations')
    # One added neutral frame, then sample 50 frames into each maze.
    frames = [int(frame)+51 for frame, _ in marks]
    if any(b <= a for a, b in zip(frames, frames[1:])):
        raise ValueError('unordered maze annotations')
    return frames


def advance(nes, buttons):
    for pos in range(0, len(buttons), 3500):
        moves = [[len(list(group)), key, 'unplugged']
                 for key, group in groupby(buttons[pos:pos+3500])]
        for idx in range(0, len(moves), 256):
            status = nes.request('run', moves=moves[idx:idx+256])
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('--inputs', type=Path, default=ROOT/'.cache/campaign/inputs')
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    args.inputs.mkdir(exist_ok=True, parents=True)
    with (HERE/'playthroughs.csv').open() as f:
        case = next(r for r in csv.DictReader(f) if r['route']=='sub4955')
    data, two = recording(case, args.inputs, args.fetch)
    if (two or case['trim'] != '-1' or any(data[::3]) or any(data[2::3]) or
            sha256(data).hexdigest() != case['stream_sha256']):
        raise ValueError('unexpected controller stream')
    marks = markers(unpack((args.inputs/'s4955.zip').read_bytes()))
    pads = data[1::3]
    end = next(r for r in traces(HERE/'route_checks.csv')['sub4955'] if r['frames']==len(pads))
    env = dict(os.environ, BLOODNES_POWER_RAM=case['ram'], BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    with Bloodnes(cartridges(args.roms)[case['cart_sha256']], env=env) as nes:
        prev = 0
        for cleared, frame in enumerate(marks+[len(pads)]):
            status = advance(nes, pads[prev:frame])
            if status['frame'] != frame or status['jammed']:
                raise ValueError(f'stopped before frame {frame}')
            score = verify_maze(cleared, nes.ram())
            if cleared in (22, 835, 836, 999):
                print(f'{cleared} cleared, frame {frame}, score {score:,}', flush=True)
            prev = frame
        if (status['memory_crc'], status['image_crc'], status['cycles']) != (
                end['ram'], end['video'], end['cycles']):
            raise ValueError('final maze differs from frame replay')


if __name__ == '__main__':
    main()
