"""Replay Lord Tom's six-track Excitebike inputs and expose outstanding desyncs.

Published track times and the unmodified FM2 are at https://tasvideos.org/1348M.
The R08 is the independent console resync from the pinned front-loader archive.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs

CART = 'e9f4c9d1b7c66c6af83f2db5d4f704cf5f4b3c86e26a49c05539237807d8875e'
MOVIES = {
    '1348.zip':'963f16033a78f6ec78151bc01842ce98819e67cd9ecc16f9b422587691a057c8',
    'Excite_Bike.r08':'82742ff8297f722fdbe6b209e158419219aa0521a5e037a35aaf8f884adefd13',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--screens',type=Path,default=ROOT/'.cache/top10/excitebike/screens')
    parser.add_argument('--require-times',action='store_true',help='fail while any track is unverified')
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
    print('No verified six-track replay yet. Review the saved endpoints before accepting a new result.')
    return int(args.require_times)


if __name__=='__main__':
    raise SystemExit(main())
