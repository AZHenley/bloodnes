"""Play Duck Hunt Game A on a user-supplied US standalone cartridge."""
import argparse
from pathlib import Path

from protocol import Bloodnes

# Observed in the standalone US game. Other builds may use different RAM.
HITS = 0xaa


def aim(frames, x=0, y=240, trigger=False, p1=''):
    return dict(frames=frames, p1=p1, zapper=dict(x=x, y=y, trigger=trigger))


def play(nes):
    nes.run([aim(150,120,100), aim(4,120,100,True,'Start'), aim(660,120,100)])
    hits = 0
    for _ in range(120):
        objects = nes.sprites()
        if 0 < len(objects) < 19:
            x = sum(s['x']+4 for s in objects)//len(objects)
            y = sum(s['y']+4 for s in objects)//len(objects)
            if 10 < x < 247 and 8 < y < 134:
                target = [aim(5,x,y,True), aim(65,x,y)]
                miss = [aim(5,trigger=True), aim(65)]
                shot, control = nes.predict([target,miss],watch=[HITS])
                if shot['watched'] == [hits+1] and control['watched'] == [hits]:
                    if hits == 0:
                        nes.request('history',frames=70)
                        before = nes.export_state()
                        assert nes.run(miss,watch=[HITS]) == control
                        nes.request('rewind',frames=70)
                        assert before == nes.export_state()
                        nes.request('history',frames=0)
                    assert nes.run(target,watch=[HITS]) == shot
                    hits += 1
                    nes.run([aim(145)])
                    if hits == 10:
                        return
                    continue
        nes.run([aim(24)])
    raise AssertionError(f'Only {hits} hits before the exploration budget expired')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    args = parser.parse_args()
    with Bloodnes(args.rom) as console:
        play(console)
        assert console.ram()[HITS] == 10
        print('PASS 10/10 hits with off-screen controls, exact rewind and prediction checks')
