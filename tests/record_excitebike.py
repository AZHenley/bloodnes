"""Replay Lord Tom's six-track Excitebike inputs and expose outstanding desyncs.

Published track times and the unmodified FM2 are at https://tasvideos.org/1348M.
The R08 is the independent console resync from the pinned front-loader archive.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs, replay
from explore import Bloodnes

CART = 'e9f4c9d1b7c66c6af83f2db5d4f704cf5f4b3c86e26a49c05539237807d8875e'
MOVIES = {
    '1348.zip':'963f16033a78f6ec78151bc01842ce98819e67cd9ecc16f9b422587691a057c8',
    'Excite_Bike.r08':'82742ff8297f722fdbe6b209e158419219aa0521a5e037a35aaf8f884adefd13',
}


# Sample after the ranking digit appears. It flashes on and off.
PODIUMS = [(3400,'36.19'),(6580,'37.84'),(10150,'38.67'),
           (13716,'41.96'),(17300,'41.00'),(20401,'31.34')]
EXPECTED = dict(frames=20401,polls=19797,last_cycle=589660788,video=3817760730,ram=3728868863)


def verify_races(rom,stream,screens):
    case = dict(expected=EXPECTED,tail=600,power_dot=26,power_odd=1)
    replay(case,rom,stream,screens/'podium.png')

    # The first four frames have no polls. Verify the entire conversion
    # back to latches before using the frame API to inspect the scoreboard.
    data = bytes(2*4)+stream+bytes(2*case['tail'])
    env = dict(os.environ,BLOODNES_POWER_RAM='zero',BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF',
               BLOODNES_POWER_DOT=str(case['power_dot']),BLOODNES_POWER_ODD=str(case['power_odd']))
    with TemporaryDirectory() as tmp:
        frames,trace = Path(tmp)/'frames',Path(tmp)/'trace'
        frames.write_bytes(data)
        result = json.loads(subprocess.check_output(
            [ROOT/'bin/bloodnes','latches',rom,frames,trace],env=env,timeout=180))
        if trace.read_bytes()!=data[8:] or any(result[k]!=EXPECTED[k] for k in ('frames','ram','video')):
            raise ValueError('frame conversion changed controller polls or final state')

    with Bloodnes(rom,env=env) as nes:
        last = 0
        for race,(frame,time) in enumerate(PODIUMS,1):
            for start in range(last,frame,250):
                block = data[2*start:2*min(frame,start+250)]
                moves = [[len(list(group)),*pads] for pads,group in groupby(zip(block[::2],block[1::2]))]
                state = nes.request('run',moves=moves)
            last = frame
            names = bytes(nes.request('nametables'))
            (screens/f'race-{race}.png').write_bytes(nes.image())
            a,b,c,d = map(int,time.replace('.',''))
            # YOUR TIME at $2232, ranking digit at $2275.
            if names[562:569]!=bytes([0,251,a,b,251,c,d]) or names[629]!=1:
                raise ValueError(f'race {race}, expected {time} in first place at frame {frame}')
            print('PASS race',race,time,'rank 1',flush=True)
        if state['image_crc']!=EXPECTED['video'] or state['memory_crc']!=EXPECTED['ram']:
            raise ValueError('agent endpoint differs from poll replay')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--screens',type=Path,default=ROOT/'.cache/top10/excitebike/screens')
    parser.add_argument('--require-times',action='store_true',help='require all six R08 results (now always enforced)')
    args = parser.parse_args()
    rom = cartridges(args.roms).get(CART)
    if not rom:
        parser.error('missing NTSC Excitebike cartridge')
    args.inputs.mkdir(parents=True,exist_ok=True)
    args.screens.mkdir(parents=True,exist_ok=True)
    streams = {name:inputs(dict(movie=name,input_sha256=digest),args.inputs,args.fetch)
               for name,digest in MOVIES.items()}

    def check(job):
        name,power = job
        stream = streams[name]
        env = dict(os.environ,BLOODNES_POWER_RAM=power,BLOODNES_REGION='ntsc',
                   BLOODNES_POWER_DOT='auto',BLOODNES_POWER_ODD='0',
                   BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF')
        with TemporaryDirectory() as tmp:
            pads = Path(tmp)/'movie.bin'
            pads.write_bytes(stream)
            screen = args.screens/f'{name}-{power}.png'
            if name.endswith('.r08'):
                cmd = ['replay',rom,pads,'25000','600',screen]
            else:
                cmd = ['run',rom,str(len(stream)//2+600),screen,pads]
            report = json.loads(subprocess.check_output([ROOT/'bin/bloodnes',*cmd],env=env,timeout=180))
            if report['halt'] or not report.get('complete',True) or report.get('polls',len(stream)//2)!=len(stream)//2:
                raise ValueError('incomplete movie playback')
            endpoint = {213066499:'track selection',965499216:'title screen'}.get(report['video'],'new picture')
            print('REVIEW',name,power,endpoint,report,flush=True)

    print('Published times in track order 36.19, 37.84, 38.67, 41.96, 41.00, 31.34 seconds')
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(check,[(name,power) for name in MOVIES for power in ('zero','striped')]))
    verify_races(rom,streams['Excite_Bike.r08'],args.screens)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
