"""Sweep the DMC timer and bit counter in a temporary SMB3 latch recorder."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs
from player_fixture import build
from smb3_polls import RAW


def timer_probe(folder):
    main = folder/'src/main.blood'
    source = main.read_text()
    marker = '            machine.bus.recording=true'
    if source.count(marker)!=1:
        raise ValueError('inspect the latch recorder before inserting the timer probe')
    # Change only startup clocks and remaining bits before running CPU code.
    main.write_text(source.replace(marker,marker+'''
            let n=std.num.parse_u64(std.os.env("PROBE_PHASE") ?? "0") ?? 0
            let dot=std.num.parse_u64(std.os.env("PROBE_DOT") ?? "0") ?? 0
            machine.bus.video.dot+=dot.to_u16()
            machine.bus.video.ticks+=dot
            machine.bus.synth.countdown=(1+n%428).to_u16()
            machine.bus.synth.bits=(1+n/428).to_u8()'''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--dot',type=int,choices=range(6),default=0,help='extra picture clocks at power-on')
    parser.add_argument('--jobs',type=int,default=8)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    args = parser.parse_args()
    if args.jobs<1:
        parser.error('expected a positive job count')
    case = next(c for c in json.loads((ROOT/'tests/endings.json').read_text()) if c['game']=='Super Mario Bros. 3')
    rom = cartridges(args.roms).get(case['cart_sha256'])
    if not rom:
        parser.error('missing local Super Mario Bros. 3 cartridge')
    frames = inputs(case,args.inputs,False)
    raw = inputs(RAW,args.inputs,False)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        exe = build(folder,timer_probe)
        budgets = [600,2500,len(frames)//2]
        for n in budgets:
            (folder/f'{n}.bin').write_bytes(frames[:2*n])

        def match(phase):
            env = dict(os.environ,PROBE_DOT=str(args.dot),PROBE_PHASE=str(phase),BLOODNES_POWER_RAM=case['power_ram'],
                       BLOODNES_POWER_PALETTE='measured',BLOODNES_REGION='ntsc',BLOODNES_LXA='FF')
            # A mismatched prefix is sufficient to reject a state. Continue
            # matching prefixes from power-on with a larger frame budget.
            for n in budgets:
                out = folder/f'capture-{phase}.bin'
                subprocess.run([exe,'latches',rom,folder/f'{n}.bin',out,'--unplugged'],
                               check=True,env=env,stdout=subprocess.DEVNULL,timeout=180)
                data = out.read_bytes()
                out.unlink()
                if not raw.startswith(data):
                    return next((i//2+1 for i,(a,b) in enumerate(zip(raw,data)) if a!=b),len(raw)//2+1)
            return None if data==raw else len(data)//2+1

        with ThreadPoolExecutor(args.jobs) as pool:
            first = list(pool.map(match,range(428*8)))
    print('Extra dots',args.dot,'initial states',len(first),'identical streams',first.count(None))
    print('First differing poll and number of initial states', sorted(Counter(i for i in first if i).items()))
    best = None if None in first else max(first)
    candidates = [(i%428+1,i//428+1) for i,v in enumerate(first) if v==best]
    print('Longest prefixes (initial divider, bits)',len(candidates),'states, first 16',candidates[:16])


if __name__=='__main__':
    main()
