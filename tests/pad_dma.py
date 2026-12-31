"""Inspect an eight-read LDA $4016/$4017 loop during one neutral-input frame."""
import argparse
from pathlib import Path

from protocol import Bloodnes


def inspect(rom,frame,pc):
    with Bloodnes(rom) as nes:
        if frame>1:
            nes.run([dict(frames=frame-1)])
        origin=nes.export_state()
        outcome=nes.predict([[dict(frames=1)]])[0]
        bits=0
        for i in range(8):
            start=nes.request('cpu',steps=30000,pc=pc)
            if not start['stopped'] or start['frame']!=frame-1:
                raise ValueError('Expected eight visits to the controller read in the requested frame')
            op,port,high=nes.request('read',address=pc,size=3)
            if op!=0xad or port not in (22,23) or high!=64:
                raise ValueError('Expected LDA absolute from a controller port')
            events=nes.request('dmc_trace',steps=1)['events']
            end=nes.request('cpu',steps=1)
            if end['pc']!=pc+3:
                raise ValueError('Instruction interrupted')
            bit=end['a']&1
            bits|=bit<<i
            fetch=events[0]['location']!=events[-1]['location']
            print(f"read {i+1} cycle {start['cycles']} clocks {end['cycles']-start['cycles']} "
                  f"sample fetch {fetch} bit {bit}")
        if nes.run([dict(frames=1)])!=outcome:
            raise ValueError('Instruction stepping diverged from ordinary frame execution')
        nes.import_state(origin)
        assert nes.run([dict(frames=1)])==outcome
        print(f'Neutral input, sampled mask ${bits:02x}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path)
    parser.add_argument('--frame',type=int,required=True)
    parser.add_argument('--pc',type=lambda s:int(s,0),required=True)
    args=parser.parse_args()
    if not 1<=args.frame<=3601 or not 0<=args.pc<=65533:
        parser.error('Frame or PC outside supported range')
    inspect(args.rom,args.frame,args.pc)
