"""Check the warpless Zelda II publication and each crystal placement.

https://tasvideos.org/3254M and https://tasvideos.org/5263S establish
the route and input length. Frame-specific fingerprints are local tests.
"""
import argparse
from itertools import groupby
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs, single_member
from ram_compare import core_hosts, trace
from explore import Bloodnes

# Frame, crystals remaining, attack, magic, life, picture CRC and RAM CRC.
CRYSTALS = [
    (20, 6, 1, 1, 1, 3568011289, 464296487),
    (41317, 5, 2, 3, 1, 728831583, 519424344),
    (56416, 4, 3, 4, 1, 617857786, 1088593467),
    (71101, 3, 3, 5, 1, 2256736496, 543849208),
    (96180, 2, 4, 5, 1, 2045841658, 3086900156),
    (119369, 1, 5, 5, 1, 1696650827, 2370085493),
    (138899, 0, 6, 5, 1, 556265408, 2510273615),
]


def compare(args, rom, data):
    # The reference host supplies moves every frame. Compare changes from
    # the first six-crystal value to exclude the cores' different boot RAM.
    expected = [(row[0],row[1]) for row in CRYSTALS]
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        cart = folder/'game.nes'
        cart.write_bytes(single_member(rom,'.nes') if rom.suffix.lower()=='.zip' else rom.read_bytes())
        pads = folder/'input.bin'
        pads.write_bytes(data)
        for core,host in zip(args.core,core_hosts(args,folder,'ram_host.c')):
            host[1]['BLOODNES_TAS_OPPOSITES'] = '1'
            values = trace(host,cart,pads,len(data)//2,folder)[0x794::2048]
            actual = [(i+1,x) for i,x in enumerate(values) if i==0 or x!=values[i-1]]
            if (20,6) not in actual or actual[actual.index((20,6)):]!=expected:
                raise ValueError(f'{core.name} crystal transitions differ {actual[:18]}')
            print('PASS',core.name,'all crystal transitions')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('--inputs', type=Path, default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--include', type=Path)
    parser.add_argument('--core', type=Path, action='append', default=[])
    args = parser.parse_args()
    if args.core and not args.include:
        parser.error('--core requires --include')
    case = next(c for c in json.loads((ROOT/'tests/endings.json').read_text()) if c['movie']=='3254.zip')
    rom = cartridges(args.roms).get(case['cart_sha256'])
    if not rom:
        parser.error('missing US Zelda II cartridge')
    args.inputs.mkdir(exist_ok=True, parents=True)
    data = inputs(case, args.inputs, args.fetch)
    if len(data)!=163832*2:
        raise ValueError('input length differs from publication')
    data += bytes(case['tail']*2)
    env = dict(os.environ, BLOODNES_POWER_RAM='zero', BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    with Bloodnes(rom, env=env) as nes:
        events = 0
        frame = 0
        while frame<len(data)//2:
            part = data[2*frame:2*frame+480]
            moves = [[len(list(g)),a,b] for (a,b),g in groupby(zip(part[::2],part[1::2]))]
            state = nes.request('run',moves=moves,watch=[0x794,0x777,0x778,0x779],until=[0x794,256])
            if state['jammed'] or not frame<state['frame']<=frame+len(part)//2:
                raise ValueError(f'unexpected stop after frame {frame}')
            frame = state['frame']
            if state['stopped']:
                actual = (frame,*state['watched'],state['image_crc'],state['memory_crc'])
                if events>=len(CRYSTALS) or actual!=CRYSTALS[events]:
                    raise ValueError(f'unexpected crystal event {actual}')
                print('Frame', frame, 'crystals remaining', actual[1], flush=True)
                events += 1
        actual = dict(frames=frame,cycles=state['cycles'],video=state['image_crc'],ram=state['memory_crc'])
        if actual!=case['expected'] or events!=7:
            raise ValueError(f'expected six placements and reviewed Triforce scene, got {events} events and {actual}')
        print('PASS published 163832-frame input, six crystals and Triforce scene', frame)
        rescue = nes.request('run',moves=[[2400,0,0]])
        if (rescue['jammed'] or rescue['frame']!=166682 or rescue['image_crc']!=1235463622
                or rescue['memory_crc']!=1767369458):
            raise ValueError('rescue scene changed')
        print('PASS Zelda awake and Hyrule saved at frame 166682')
    if args.core:
        compare(args,rom,data)


if __name__=='__main__':
    main()
