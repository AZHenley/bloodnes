"""Compare sensor sequences with idle from identical points on US Power Pad games."""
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


def stadium_race(rom):
    # The US release finishes the tournament's first 100 m race with
    # this cadence. Check a stationary control and replay from the gun.
    with Bloodnes(rom) as nes:
        warmup=[pad(150,[])]+[pad(3,[1],'Start'),pad(185,[])]*2
        start=nes.run(warmup+[pad(160,[]),pad(360,[5,6])])
        assert not start['jammed'] and start['frame']==1046
        snap=nes.export_state()
        stride=[pad(3,[5]),pad(3,[6])]
        sprint=stride*40
        active,idle=nes.predict([sprint,[pad(240,[5,6])]])
        assert not active['jammed'] and active['image_crc']!=idle['image_crc']
        assert nes.run(sprint)==active
        finish=nes.run(stride*100)
        assert not finish['jammed'] and finish['frame']==1886
        assert finish['image_crc']==2918233999, 'unexpected 100 m finish screen'
        expected=nes.export_state()
        nes.import_state(snap)
        assert nes.run(sprint)==active
        assert nes.run(stride*100)==finish and nes.export_state()==expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('athletic_world','dance_aerobics','world_class_track_meet'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--stadium-events',type=Path,help='also run the US 100 m race')
    args = parser.parse_args()
    check(args.athletic_world, [pad(30,[2,3]),pad(180,[6,7])]+[pad(5,[6]),pad(5,[7])]*40)
    check(args.dance_aerobics, [pad(140,[6,7])])
    check(args.world_class_track_meet, [pad(180,[5,6])]+[pad(5,[5]),pad(5,[6])]*40)
    print('PASS Power Pad input, idle comparison and branch replay on all three cartridges')
    if args.stadium_events:
        stadium_race(args.stadium_events)
        print('PASS Stadium Events 100 m finish, stationary control and exact replay')
