"""Check each Galaga challenge and Star Force target in the long-route suite."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path

from endings import ROOT, cartridges
from pacman_maze import advance
from playthroughs import HERE, traces
from protocol import Bloodnes
from route_inputs import recording

# Raw picture CRCs at manually reviewed result screens, before the next stage.
SCREENS = {
    'tas5557': (
        (3030, 866093389, 'Challenge 1'),
        (6720, 127334158, 'Challenge 2'),
        (10680, 2728317387, 'Challenge 3'),
        (14520, 367103907, 'Challenge 4'),
        (18330, 3364231306, 'Challenge 5'),
        (22320, 1020330614, 'Challenge 6'),
        (26370, 702938517, 'Challenge 7'),
        (30360, 3512057437, 'Challenge 8'),
    ),
    'tas7298': (
        (4380, 511558866, 'Alpha'),
        (8580, 1318157897, 'Beta'),
        (14100, 3246998873, 'Gamma'),
        (19860, 2392379185, 'Delta'),
        (24600, 971297023, 'Epsilon'),
        (29100, 577721135, 'Zeta'),
        (34080, 3594486646, 'Eta'),
        (37260, 1333908620, 'Theta'),
        (42000, 2180896619, 'Iota'),
        (47280, 427146242, 'Kappa'),
        (52020, 1798431977, 'Lambda'),
        (56760, 1768945655, 'Mu'),
        (61020, 2478124233, 'Nu'),
        (65520, 1048110532, 'Xi'),
        (69960, 1727384597, 'Omicron'),
        (74460, 1524611854, 'Pi'),
        (78960, 1711547699, 'Rho'),
        (82140, 2167979439, 'Sigma'),
        (86640, 1137139574, 'Tau'),
        (90660, 3310809377, 'Upsilon'),
        (95940, 734803971, 'Phi'),
        (100680, 3924799118, 'Chi'),
        (106200, 1994524811, 'Psi'),
        (111180, 1271792514, 'Omega'),
        (115980, 2876326631, 'Infinity'),
    ),
}


def check(case, path, inputs, fetch, final):
    data, two = recording(case, inputs, fetch)
    if (two or any(data[::3]) or any(data[2::3]) or
            sha256(data).hexdigest() != case['stream_sha256']):
        raise ValueError('unexpected controller stream')
    pads = data[1::3] + bytes(int(case['tail']))
    env = dict(os.environ, BLOODNES_POWER_RAM=case['ram'], BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    screens = SCREENS[case['route']]
    with Bloodnes(path, env=env) as nes:
        previous = 0
        for frame, crc, name in screens:
            state = advance(nes, pads[previous:frame])
            if state['frame'] != frame or state['jammed'] or state['image_crc'] != crc:
                raise ValueError(f"{case['game']} differs at {name}, frame {frame}")
            previous = frame
        state = advance(nes, pads[previous:])
        for field, key in [('frame','frames'), ('memory_crc','ram'), ('cycles','cycles'),
                           ('image_crc','video'), ('jammed','halt')]:
            if state[field] != final[key]:
                raise ValueError(f"{case['game']} final {field} differs")
    print(f"{case['game']} matched {len(screens)} result screens and frame {len(pads)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('--inputs', type=Path, default=ROOT/'.cache/campaign/inputs')
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    index = cartridges(args.roms)
    with (HERE/'playthroughs.csv').open() as f:
        cases = {row['route']: row for row in csv.DictReader(f)}
    checkpoints = traces(HERE/'route_checks.csv')
    for route in SCREENS:
        case = cases[route]
        check(case, index[case['cart_sha256']], args.inputs, args.fetch, checkpoints[route][-1])


if __name__ == '__main__':
    main()
