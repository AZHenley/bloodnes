"""Pack NES RP2A03 bus traces into a compact stream for the Blood CPU harness."""
import concurrent.futures as futures
import json
import os
from pathlib import Path
import struct
import subprocess

PIN = '2f6980a2d95757486c7bee24355c360e40e2a224'
URL = f'https://raw.githubusercontent.com/SingleStepTests/65x02/{PIN}/nes6502/v1/'
CACHE = Path(os.environ.get('VECTOR_CACHE', '.cache/vectors'))
CACHE.mkdir(parents=True, exist_ok=True)


def registers(state):
    return struct.pack('<H5B', *(state[k] for k in ['pc','s','a','x','y','p']))


def prepare(op):
    dest = CACHE / f'{op:02x}.bin'
    if dest.exists():
        return
    buf = bytearray()
    raw = subprocess.check_output(['curl','--retry','4','-fsSL','--compressed',URL+f'{op:02x}.json'])
    scenarios = json.loads(raw)
    assert len(scenarios) == 10000
    for case in scenarios:
        buf += registers(case['initial']) + registers(case['final'])
        # First read of any address supplies its initial value. Subsequent reads
        # must see the previous write. The driver checks every access in order.
        buf.append(len(case['cycles']))
        for addr, val, rw in case['cycles']:
            buf += struct.pack('<HBB',addr,val,rw=='write')
    dest.write_bytes(buf)


if __name__ == '__main__':
    with futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(prepare,range(256)))
