"""Play NTSC Duck Hunt Game A from power-on to the round-zero kill screen.

Guinness World Records describes the transition from round 99 to round 0.
https://www.guinnessworldrecords.com/world-records/89265-highest-level-achievable-on-duck-hunt-nes
The console player reports hitting one duck there before Game Over.
https://www.youtube.com/watch?v=sWfoUmCf0OI
Duck values and perfect bonuses follow https://nindb.net/guides/duck-hunt/game-a.html
The input hashes, frame numbers and picture checks are local regressions.
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from struct import pack

from endings import cartridges
from lightgun import HITS, aim
from protocol import Bloodnes
from agent import moves

CART = '7026334a7e8742b61b450f4b3b182922c6a69fc723d7cd19c83db365f15e45ba'
ROUND = 0xc1
# A shorter search interval catches ducks near the edges in these rounds.
FAST = {27,28,36,46,53,66,75,99}
TRACE = 'd36bd9440c22e246be46a6931451faf88dcd94fcd6e2bafa0480aeadf0a75302'


def score(nes):
    return int(bytes(nes.request('read',address=0xc4,size=3)).hex())


def perfect(n):
    if n<=10:
        return 10000
    if n<=15:
        return 15000
    if n<=20:
        return 20000
    return 30000


def lead(nes):
    if not 0 < len(nes.sprites()) < 19:
        return None
    # The target moves while the game handles the trigger. Inspect four
    # frames ahead, then return to the frame where we would fire.
    nes.request('save',slot=0)
    nes.run([aim(4)])
    sprites = nes.sprites()
    nes.request('restore',slot=0)
    if 0 < len(sprites) < 19:
        x,y = (sum(s[key]+4 for s in sprites)//len(sprites) for key in ('x','y'))
        if 5<x<250 and 6<y<143:
            return x,y
    return None


def append_inputs(data, steps):
    if data is not None:
        for n, pad, _, x, y, trigger in moves(steps):
            data.extend(bytes((0, pad, x, y, trigger))*n)


def recording(rom, env):
    """Regenerate only the committed steps, omitting lookahead and restores."""
    data = bytearray()
    with Bloodnes(rom, env=env) as nes:
        play(nes, data=data)
    return bytes(data)


def finish(nes, replay=None, data=None):
    # Our shot coordinates are local. The console footage documents the
    # outcome without providing a frame-by-frame Zapper input recording.
    checkpoints = [
        ([aim(1000)], 337024, 0, 667300, 1287421016),
        ([aim(5,240,26,True),aim(12,240,26)], 337041, 1, 667800, 2213619418),
        ([aim(188),aim(3100),aim(200)], 340529, 1, 667800, 1840754084),
        ([aim(400)], 340929, 1, 667800, 967084721),
        ([aim(400)], 341329, 1, 667800, 528136677),
    ]
    for steps,frame,hits,total,image in checkpoints:
        append_inputs(data, steps)
        state = nes.run(steps,watch=[ROUND,HITS])
        if (state['frame']!=frame or state['watched']!=[0,hits] or
                score(nes)!=total or state['jammed'] or state['image_crc']!=image):
            raise ValueError(f'unexpected round-zero state at {frame}')
        if replay is not None:
            replay.run(steps)
            if replay.export_state()!=nes.export_state():
                raise ValueError(f'linear replay differed at frame {frame}')
    print('PASS 990/990 then round 0, one hit, Game Over and title at frame 341329')


def play(nes, replay=None, data=None):
    digest = sha256()
    points = 0
    for n in range(1,100):
        steps = [aim(150,120,100), aim(4,120,100,True,'Start'), aim(660,120,100)] if n==1 else [aim(552)]
        nes.run(steps)
        if score(nes)!=points:
            raise ValueError(f'unexpected starting score in round {n}')
        value = 500 if n<=5 else 800 if n<=10 else 1000
        for hits in range(1,11):
            for _ in range(80):
                point = lead(nes)
                if point:
                    shot = [aim(5,*point,True),aim(12,*point)]
                    if nes.predict([shot],watch=[HITS])[0]['watched']==[hits]:
                        if nes.run(shot,watch=[HITS])['watched']!=[hits]:
                            raise ValueError(f'prediction failed in round {n} on shot {hits}')
                        steps.extend(shot)
                        break
                wait = aim(8 if n in FAST else 13)
                nes.run([wait])
                steps.append(wait)
            else:
                raise ValueError(f'no target in round {n} for shot {hits}')
            steps.append(aim(188))
            state = nes.run(steps[-1:])
            total = score(nes)
            if (total-points)%1000000 not in (value,2*value,3*value):
                raise ValueError(f'unexpected award in round {n} on shot {hits}')
            points = total
        points = (points+perfect(n))%1000000
        ram = nes.ram()
        if ram[ROUND]!=int(str(n),16) or ram[0xc2]!=min(n,20) or ram[HITS]!=10:
            raise ValueError(f'unexpected round or hit count after round {n}')
        append_inputs(data, steps)
        for step in steps:
            gun = step['zapper']
            digest.update(pack('<HBBBB',step['frames'],bool(step['p1']),gun['x'],gun['y'],gun['trigger']))
        digest.update(ram[0xc1:0xc7])
        if replay is not None:
            # A second console gets only the selected shots, never a snapshot.
            for start in range(0,len(steps),32):
                replay.run(steps[start:start+32])
            if replay.export_state()!=nes.export_state():
                raise ValueError(f'linear replay differed at round {n}')
        if n%10==0 or n==99:
            print(n,state['frame'],ram[0xc4:0xc7].hex(),digest.hexdigest(),flush=True)
    if digest.hexdigest()!=TRACE:
        raise ValueError('shot timeline or round scores changed')
    finish(nes,replay,data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--repeat',action='store_true')
    args = parser.parse_args()
    rom = cartridges(args.roms).get(CART)
    if not rom:
        parser.error('missing standalone US Duck Hunt cartridge')
    env = dict(os.environ,BLOODNES_POWER_RAM='zero',BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF')
    with Bloodnes(rom,env=env) as nes:
        if args.repeat:
            with Bloodnes(rom,env=env) as replay:
                play(nes,replay)
        else:
            play(nes)


if __name__=='__main__':
    main()
