"""Check the 18th hole of the Golf console recording and compare its BK2."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs, replay

BK2 = dict(movie='link_7777v1-golf.bk2',
           input_sha256='ce8ebe39e78665299ef86a4bef56bbd0a903a6113f3bbd56c096df3221cba8ef')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    args = parser.parse_args()
    args.inputs.mkdir(exist_ok=True,parents=True)
    case = next(c for c in json.loads((ROOT/'tests/endings.json').read_text()) if c['movie']=='Golf.r08')
    rom = cartridges(args.roms).get(case['cart_sha256'])
    if not rom:
        parser.error('missing Golf cartridge')
    raw = inputs(case,args.inputs,args.fetch)
    frames = inputs(BK2,args.inputs,args.fetch)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        # Stop at HOLE OUT, 400 frames before the title displays TOP -40.
        score = dict(case['expected'],frames=18736,video=184507756,ram=2670391369)
        replay(dict(case,tail=800,expected=score),rom,raw,folder/'hole.png')
        print('PASS Golf 18th hole, 32 strokes, 40 under par')
        pads = folder/'frames.bin'
        pads.write_bytes(frames)
        out = folder/'latches.bin'
        env = dict(os.environ,BLOODNES_POWER_RAM='ones',BLOODNES_REGION='ntsc',
                   BLOODNES_LXA='FF',BLOODNES_POWER_PALETTE='measured')
        exe = ROOT/'bin/bloodnes'
        capture = json.loads(subprocess.check_output([exe,'latches',rom,pads,out],env=env,timeout=90))
        actual = out.read_bytes()
        first = next((i//2+1 for i,(a,b) in enumerate(zip(actual,raw)) if a!=b),None)
        if capture['polls']!=4476 or first!=1164:
            raise ValueError(f'review changed Golf BK2 timing, {first=}, {capture=}')
        end = json.loads(subprocess.check_output([exe,'run',rom,str(len(frames)//2+600),
                         folder/'bk2.png',pads],env=env,timeout=90))
        if end['halt'] or end['video']!=49284750 or end['ram']!=1636378134:
            raise ValueError(f'review changed BK2 outcome {end}')
        print('REVIEW frame recording reached hole 12, first differing latch',first)


if __name__=='__main__':
    main()
