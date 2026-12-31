"""Inspect an eight-read LDA $4016/$4017 loop during one neutral-input frame.

NTSC examples from a deterministic power-on with neutral input:
  python3 tests/pad_dma.py "$MUPPET" --frame 122 --pc 0xebba --expect-fetch 0xc20a --expect-mask 0x80
  python3 tests/pad_dma.py "$THUNDER" --frame 187 --pc 0x868e --skip-reads 21 --expect-fetch 0xebf6 --expect-mask 0

Thunder & Lightning starts another poll after 21 visits in that frame.
The sample address shares the port's low five bits, keeping /OE asserted.
Muppet Adventure sees a gap instead. These regression checks cover a single
power-on phase. Physical consoles may start at a different phase.
"""
import argparse
from pathlib import Path

from protocol import Bloodnes


def inspect(rom,frame,pc,skip_reads=0,expect_fetch=None,expect_mask=None):
    with Bloodnes(rom) as nes:
        if frame>1:
            nes.run([dict(frames=frame-1)])
        origin=nes.export_state()
        outcome=nes.predict([[dict(frames=1)]])[0]
        bits=0
        fetches=[]
        for visit in range(skip_reads+8):
            start=nes.request('cpu',steps=30000,pc=pc)
            if not start['stopped'] or start['frame']!=frame-1:
                raise ValueError('Expected eight visits to the controller read in the requested frame')
            op,port,high=nes.request('read',address=pc,size=3)
            if op!=0xad or port not in (22,23) or high!=64:
                raise ValueError('Expected LDA absolute from a controller port')
            if visit<skip_reads:
                nes.request('cpu',steps=1)
                continue
            i=visit-skip_reads
            events=nes.request('dmc_trace',steps=1)['events']
            end=nes.request('cpu',steps=1)
            if end['pc']!=pc+3:
                raise ValueError('Instruction interrupted')
            bit=end['a']&1
            bits|=bit<<i
            fetch=events[0]['location']!=events[-1]['location']
            if fetch:
                fetches.append(events[0]['location'])
                print(f"sample address ${fetches[-1]:04x}")
            print(f"read {i+1} cycle {start['cycles']} clocks {end['cycles']-start['cycles']} "
                  f"sample fetch {fetch} bit {bit}")
        if nes.run([dict(frames=1)])!=outcome:
            raise ValueError('Instruction stepping diverged from ordinary frame execution')
        nes.import_state(origin)
        assert nes.run([dict(frames=1)])==outcome
        print(f'Neutral input, sampled mask ${bits:02x}')
        if expect_fetch is not None and fetches!=[expect_fetch]:
            raise ValueError(f'Expected exactly one fetch at ${expect_fetch:04x}, saw {list(map(hex,fetches))}')
        if expect_mask is not None and bits!=expect_mask:
            raise ValueError(f'Expected controller mask ${expect_mask:02x}, saw ${bits:02x}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path)
    parser.add_argument('--frame',type=int,required=True)
    parser.add_argument('--pc',type=lambda s:int(s,0),required=True)
    parser.add_argument('--skip-reads',type=int,default=0,help='skip earlier visits to this PC within the same frame')
    parser.add_argument('--expect-fetch',type=lambda s:int(s,0),help='require one sample fetch at this address')
    parser.add_argument('--expect-mask',type=lambda s:int(s,0),help='require this sampled controller byte')
    args=parser.parse_args()
    if not 1<=args.frame<=3601 or not 0<=args.pc<=65533:
        parser.error('Frame or PC outside supported range')
    if args.skip_reads<0:
        parser.error('Reads to skip must be nonnegative')
    inspect(args.rom,args.frame,args.pc,args.skip_reads,args.expect_fetch,args.expect_mask)
