"""Compare sensor sequences with idle from identical points on three US games."""
import argparse
from pathlib import Path

from protocol import Bloodnes


def pad(frames, sensors, p1=''):
    return dict(frames=frames, mat=sensors, p1=p1)


def check(rom, steps):
    with Bloodnes(rom) as nes:
        nes.run([pad(150,[])]+[pad(3,[1],'Start'),pad(185,[])]*2+[pad(160,[])])
        idle = [pad(sum(s['frames'] for s in steps),[])]
        active, waiting = nes.predict([steps,idle])
        assert active['image_crc'] != waiting['image_crc']
        assert not active['jammed'] and not waiting['jammed']
        state = nes.export_state()
        assert nes.run(idle) == waiting
        nes.import_state(state)
        assert nes.run(steps) == active


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('athletic_world','dance_aerobics','world_class_track_meet'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    check(args.athletic_world, [pad(30,[2,3]),pad(180,[6,7])]+[pad(5,[6]),pad(5,[7])]*40)
    check(args.dance_aerobics, [pad(140,[6,7])])
    check(args.world_class_track_meet, [pad(180,[5,6])]+[pad(5,[5]),pad(5,[6])]*40)
    print('PASS Power Pad input, idle comparison and branch replay on all three cartridges')
