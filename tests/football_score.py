"""Check the fourth-quarter touchdown in NES Play Action Football."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path

from endings import cartridges
from halt_probe import advance, row
from match_inputs import match_stream
from playthroughs import HERE
from protocol import Bloodnes


def probe(rom, case):
    data = match_stream(case['route'], int(case['frames']))
    if sha256(data).hexdigest() != case['stream_sha256']:
        raise ValueError('unexpected football input stream')
    env = dict(os.environ, BLOODNES_POWER_RAM=case['ram'], BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    with Bloodnes(rom, env=env) as nes:
        address = 0x691
        start = 342696
        advance(nes, data[:3*start], True)
        held = [row(data[start*3:start*3+3], True)]
        nes.request('save', slot=0)
        result = nes.request('run', moves=held, watch=[address])
        if result['watched'] != [4] or result['frame'] != start+1 or result['jammed']:
            raise ValueError('score rollover missing')
        nes.request('restore', slot=0)

        # The cartridge clears carry and adds the touchdown value at $00.
        def step(count, **kwargs):
            return nes.request('cpu', moves=held, steps=count,
                               watch=[address, 0], **kwargs)

        before = step(30000, pc=0xA68E)
        if (before['pc'], before['a'], before['x'], before['p'] & 1,
                before['watched']) != (0xA68E, 254, 1, 0, [254, 6]):
            raise ValueError(f'unexpected touchdown operands {before}')
        added = step(1)
        if (added['pc'], added['a'], added['p'] & 1, added['watched'][0]) != (0xA690, 4, 1, 254):
            raise ValueError(f'wrong accumulator or carry after addition {added}')
        stored = step(1)
        if (stored['pc'] != 0xA693 or stored['watched'][0] != 4 or
                stored['cycles'] != 10205675664 or stored['jammed']):
            raise ValueError(f'wrong score store {stored}')
        print(f"Frame {start+1:,} at cycle {stored['cycles']:,}, "
              "254 + 6 set carry and wrote 4 to $0691.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    args = parser.parse_args()
    with (HERE/'playthroughs.csv').open() as file:
        case = next(r for r in csv.DictReader(file) if r['route'] == 'match021')
    probe(cartridges(args.roms)[case['cart_sha256']], case)
