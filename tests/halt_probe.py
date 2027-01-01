"""Reproduce the two recorded CPU stops at instruction and frame granularity."""
import argparse
import csv
from hashlib import sha256
from itertools import groupby
import os
from pathlib import Path

from endings import ROOT, cartridges
from playthroughs import HERE, traces
from protocol import Bloodnes
from route_inputs import recording


def row(mask, connected):
    return [1, mask[1], mask[2] if connected else 'unplugged']


def advance(nes, data, connected):
    # Keep batches within the agent's 256 segments and 3600 frames per call.
    for start in range(0, len(data), 3*256):
        batch = []
        for frame, copies in groupby(data[i:i+3] for i in range(start, min(start+768, len(data)), 3)):
            count = sum(1 for _ in copies)
            if frame[0]:
                if frame[0] != 1:
                    raise ValueError('unsupported console event')
                if batch:
                    nes.request('run', moves=batch)
                    batch = []
                for _ in range(count):
                    nes.request('reset')
                    nes.request('run', moves=[row(frame, connected)])
            else:
                move = row(frame, connected)
                move[0] = count
                batch.append(move)
        if batch:
            nes.request('run', moves=batch)


def probe(case, final, rom, inputs, fetch):
    data, connected = recording(case, inputs, fetch)
    if (case['port2'] != ('pad' if connected else 'empty') or
            sha256(data).hexdigest() != case['stream_sha256']):
        raise ValueError('unexpected input or port configuration')
    limit = final['frames']*3
    stream = (data+bytes(int(case['tail'])*3))[:limit]
    if len(stream) != limit or stream[-3]:
        raise ValueError('missing final input or reset at stop')
    env = dict(os.environ, BLOODNES_POWER_RAM=case['ram'], BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    with Bloodnes(rom, env=env) as nes:
        advance(nes, stream[:-3], connected)
        nes.request('save', slot=0)
        held = [row(stream[-3:], connected)]
        full = nes.request('run', moves=held)
        if (not full['jammed'] or full['memory_crc'] != final['ram'] or
                full['image_crc'] != final['video'] or full['frame'] != final['frames'] or
                full['cycles'] != final['cycles'] or full['pc'] != final['pc']):
            raise ValueError('wrong final frame')
        memory = nes.ram()
        nes.request('restore', slot=0)
        pc = (full['pc']-1) & 65535
        before = nes.request('cpu', pc=pc, steps=30000, moves=held, watch=[pc])
        if before['pc'] != pc or before['jammed'] or before['watched'] != [2]:
            raise ValueError('failed to stop immediately before opcode $02')
        after = nes.request('cpu', steps=1, moves=held)
        if (not after['jammed'] or after['pc'] != full['pc'] or nes.ram() != memory or
                after['cycles'] > full['cycles']):
            raise ValueError('step did not reproduce the halt')
        print(f"{case['route']} frame {full['frame']}, opcode $02 at ${pc:04X}, "
              f"cycle {before['cycles']}, same RAM after one instruction")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('--inputs', type=Path, default=ROOT/'.cache/campaign/inputs')
    parser.add_argument('--fetch', action='store_true', help='fetch missing controller files only')
    args = parser.parse_args()
    args.inputs.mkdir(exist_ok=True, parents=True)
    files = cartridges(args.roms)
    checks = traces(HERE/'route_checks.csv')
    with (HERE/'playthroughs.csv').open() as f:
        cases = {r['route']:r for r in csv.DictReader(f)}
    for key in ('tas4468', 'tas2635'):
        case = cases[key]
        probe(case, checks[key][-1], files[case['cart_sha256']], args.inputs, args.fetch)


if __name__ == '__main__':
    main()
