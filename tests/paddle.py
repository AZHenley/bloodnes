"""Exercise the US Arkanoid paddle against the user's local cartridge."""
import argparse
from pathlib import Path

from protocol import Bloodnes


def knob(frames,position=72,fire=False,buttons=''):
    return dict(frames=frames,p1=buttons,paddle=dict(position=position,fire=fire))


def ball(nes):
    return next(s for s in nes.sprites() if s['tile']==30)


def check(nes):
    nes.run([knob(150),knob(4,fire=True,buttons='Start'),knob(590)])
    initial=nes.export_state()
    for position in range(145):
        nes.import_state(initial)
        result=nes.run([knob(6,position)])
        assert not result['jammed']
        bat=[s['x'] for s in nes.sprites() if s['y']==209]
        assert min(bat)==16+position and max(bat)==40+position,(position,bat)
        assert ball(nes)['x']==32+position
    nes.import_state(initial)
    hold,launch=[knob(16)],[knob(4,fire=True),knob(12)]
    still,flying=nes.predict([hold,launch])
    assert still['image_crc']!=flying['image_crc']
    assert nes.run(hold)==still and ball(nes)['y']==205
    nes.import_state(initial)
    nes.request('history',frames=16)
    assert nes.run(launch)==flying and ball(nes)['y']<205
    end=nes.export_state()
    nes.request('rewind',frames=16)
    assert nes.export_state()==initial
    assert nes.run(launch)==flying and nes.export_state()==end


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path)
    with Bloodnes(parser.parse_args().rom) as nes:
        check(nes)
    print('PASS 145 Vaus positions, launch vs held ball, prediction, rewind and exact state replay')
