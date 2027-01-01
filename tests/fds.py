"""Boot original diagnostic code from an FDS image without distributing a BIOS."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from protocol import Bloodnes


def diagnostic():
    # Copy all four disk blocks including their two checksum bytes. The
    # fourth starts with a block type, followed by code for $8000.
    program=bytes.fromhex('a9 53 8d ff df ad ff df 85 10 4c 0a 80')
    code=bytearray.fromhex('78 d8 a9 83 8d 23 40')
    for address,length in [(0x6000,56),(0x6100,2),(0x6200,16),(0x7fff,len(program)+1)]:
        code.extend(bytes.fromhex('a9 25 8d 25 40 a9 65 8d 25 40 a2 00'))
        code.extend(bytes.fromhex('ad 30 40 10 fb ad 31 40 9d'))
        code.extend((address&255,address>>8,0xe8,0xe0,length+2,0xd0,0xf0))
    code.extend(bytes.fromhex('a9 24 8d 25 40 4c 00 80'))
    bios=bytearray(8192)
    bios[:len(code)]=code
    bios[-6:]=b'\x00\xe0'*3
    raw=bytearray(65500)
    raw[0]=1
    raw[56:59]=bytes((2,1,3))
    raw[69:75]=bytes((0,128,len(program),0,0,4))
    raw[75:75+len(program)]=program
    return bios,raw


def main():
    with TemporaryDirectory() as d:
        folder=Path(d)
        bios,side=diagnostic()
        firmware=folder/'bios.rom'
        firmware.write_bytes(bios)
        env=dict(os.environ,BLOODNES_FDS_BIOS=str(firmware))
        disk=folder/'fixture.fds'
        for sides in (1,2,8):
            image=(b'FDS\x1a'+bytes([sides])+bytes(11) if sides>1 else b'')+side*sides
            disk.write_bytes(image)
            with Bloodnes(disk,env=env) as nes:
                assert nes.request('disk')==dict(sides=sides,side=1,ready=False,dirty=False)
                nes.run([dict(frames=10)])
                state=nes.export_state()
                final=nes.run([dict(frames=25)],watch=[16,0x6000,0x6100,0x6200,0x7fff,0x8000,0xdfff])
                assert final['watched']==[83,1,2,3,4,169,83],final
                nes.request('disk',side=0)
                assert nes.request('read',address=0x4032,size=1)[0]&7==7
                assert nes.request('disk',side=sides)['side']==sides
                try:
                    nes.request('disk',side=sides+1)
                    raise AssertionError('out of range side accepted')
                except ValueError:
                    pass
            with Bloodnes(disk,env=env) as nes:
                nes.import_state(state)
                assert nes.request('disk')['side']==1
                assert nes.run([dict(frames=25)],watch=[16,0x6000,0x6100,0x6200,0x7fff,0x8000,0xdfff])==final
            assert disk.read_bytes()==image
        for invalid in (side[:-1],b'FDS\x1a'+bytes([2])+bytes(11)+side,side[:71]+b'\xff\xff'+side[73:]):
            disk.write_bytes(invalid)
            r=subprocess.run(['bin/bloodnes','info',disk],env=env,capture_output=True)
            assert r.returncode==1,r
    print('PASS FDS boot, RAM execution, disk selection, bounds and mid-read replay on 1, 2 and 8 sides')


if __name__=='__main__':
    main()
