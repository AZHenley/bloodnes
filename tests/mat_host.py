"""Verify every Power Pad sensor on trusted reference cores before comparing games."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts
from protocol import probe


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core',type=Path,action='append',required=True)
    parser.add_argument('--include',type=Path,required=True)
    args=parser.parse_args()
    with TemporaryDirectory() as td:
        folder=Path(td).resolve()
        rom=folder/'sensor.nes'
        # After vblank, strobe OUT0 then record eight samples of D3 and D4.
        image=bytearray(probe())
        code=bytearray.fromhex('2c 02 20 10 fb a9 01 8d 16 40 a9 00 8d 16 40')
        for n in range(8):
            code.extend((0xad,0x17,0x40,0x29,24,0x85,0x80+n))
        code.extend((0x4c,0,0x80))
        image[16:16+len(code)]=code
        rom.write_bytes(image)
        pads=folder/'sensors.bin'
        errors=0
        for core,(cmd,env) in zip(args.core,core_hosts(args,folder)):
            for mask in [0,4095]+[1<<i for i in range(12)]:
                pads.write_bytes(bytes([0,mask&255,(mask>>8)<<1])*5)
                p=subprocess.run([*cmd,'--power-pad',rom,pads,'--outer-banks'],cwd=folder,env=env,
                                 text=True,capture_output=True,timeout=20)
                if p.returncode:
                    raise ValueError((core.name,p.returncode,p.stderr[-100:]))
                data=bytes.fromhex(json.loads(p.stdout.splitlines()[-1])['results'])[:8]
                expected=bytes((8 if mask>>(a-1)&1 else 0) | (16 if not b or mask>>(b-1)&1 else 0)
                               for a,b in zip([2,1,5,9,6,10,11,7],[4,3,12,8,0,0,0,0]))
                if data!=expected:
                    print(core.name,mask,data.hex(),expected.hex())
                    errors+=1
            print('Checked 12 sensors, all pressed and all released on',core.name)
    return int(errors!=0)


if __name__=='__main__':
    raise SystemExit(main())
