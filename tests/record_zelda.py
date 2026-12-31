"""Run three US Rev A Zelda recordings and flag incomplete quests.

Use --fetch for controller files. Author notes and dungeon orders are at
https://tasvideos.org/7512S, https://tasvideos.org/7565S and https://tasvideos.org/8081S.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import json
import os
from pathlib import Path

from endings import ROOT, cartridges, inputs
from explore import Bloodnes

CART = 'ec0d4ebf6d2fcecd1d95fef7329954efe79676959bc281ea908b226459bc6dc2'
# Each local milestone records the frame, internal level, room, Triforce
# bit mask and picture hash. Second quest level IDs differ from HUD numbers.
ROUTES = {
    '4715.zip': ('a85bb356e6d1db82646d2518ab9878a08ca68f569d8edb0b644c23c0ddf164c5', [
        (5400, 1, 8, 1, 3858179732),
        (17040, 3, 27, 5, 2947358800),
        (19560, 6, 116, 5, 2394812544),
        (27360, 7, 38, 5, 634652212),
    ]),
    '4767.zip': ('e1a9124be8a2a55fbe2703c050c95a31817d732b6237ec3a472bc0500e192965', [
        (6720, 3, 61, 4, 309587852),
        (19560, 4, 3, 12, 2229299290),
        (29760, 1, 54, 13, 4059900577),
        (36840, 8, 126, 13, 3179600949),
    ]),
    '5187.zip': ('def0600b7ba3e6e15fc78a557f3434b36647255e099a0719a9567099451045fd', [
        (10560, 3, 27, 4, 166428779),
        (19560, 6, 82, 4, 4127319502),
        (21000, 0, 48, 4, 3568011289),
        (29760, 7, 43, 4, 120214989),
    ]),
}


def run(rom, args, movie):
    checksum, landmarks = ROUTES[movie]
    data = inputs(dict(movie=movie, input_sha256=checksum), args.inputs, args.fetch)
    frames = len(data)//2
    data += bytes(2*600)
    env = dict(os.environ, BLOODNES_POWER_RAM='zero', BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    target = {row[0]: row for row in landmarks}
    pieces = 0
    seen = []
    matched = 0
    with Bloodnes(rom, env=env) as nes:
        for start in range(0, frames+600, 120):
            end = min(start+120, frames+600)
            pads = zip(data[2*start:2*end:2], data[2*start+1:2*end:2])
            moves = [[len(list(group)), a, b] for (a,b),group in groupby(pads)]
            report = nes.request('run', moves=moves, watch=[0x10, 0xeb, 0x671])
            if report['jammed'] or report['frame'] != end:
                raise ValueError(f'{movie} stopped at {end}')
            level, room, mask = report['watched']
            if level and (not seen or level != seen[-1]):
                seen.append(level)
            pieces = max(pieces, bin(mask).count('1'))
            if end in target:
                actual = (end, level, room, mask, report['image_crc'])
                if actual != target[end]:
                    raise ValueError(f'{movie} changed landmark {actual}, expected {target[end]}')
                matched += 1
    # All three routes must collect the eight pieces and reach the final
    # dungeon. A new possible ending needs visual review before acceptance.
    if matched != len(target):
        raise ValueError(f'{movie} incomplete landmark coverage')
    return dict(movie=movie, frames=report['frame'], landmarks=matched,
                sampled_levels=seen, max_pieces=pieces, video=report['image_crc'],
                ram=report['memory_crc'], result='review endpoint' if pieces==8 and 9 in seen
                else 'incomplete quest')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('--inputs', type=Path, default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--require-final-dungeon', action='store_true')
    args = parser.parse_args()
    rom = cartridges(args.roms).get(CART)
    if not rom:
        parser.error('missing US Rev A cartridge')
    args.inputs.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda name: run(rom, args, name), ROUTES))
    for result in results:
        print(json.dumps(result))
    return int(args.require_final_dungeon and any(r['result']=='incomplete quest' for r in results))


if __name__ == '__main__':
    raise SystemExit(main())
