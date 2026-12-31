"""Send 6502 bank-selection programs through the three rare NES multicart boards."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts
from protocol import Bloodnes


def cartridge(mapper):
    # Disable interrupts and wait for two vblanks before touching PPUDATA.
    code=bytearray.fromhex('78 d8 a2 ff 9a a9 00 8d 00 20 8d 01 20 '
                           'a2 3f 95 80 ca 10 fb 2c 02 20 10 fb 2c 02 20 10 fb')
    expected=bytearray(64)
    slot=0

    def write(address,value):
        code.extend((0xa9,value,0x8d,address&255,address>>8))

    def serial(address,value):
        for bit in range(5):
            write(address,(value>>bit)&1)

    def record(address,bank):
        nonlocal slot
        code.extend((0xad,address&255,address>>8,0x85,0x80+slot))
        expected[slot]=bank
        slot+=1

    def windows(a,b,c,d):
        for address,bank in zip((0x8000,0xa000,0xc000,0xe000),(a,b,c,d)):
            record(address,bank)

    if mapper==105:
        # Boot lock, start/reset handshake, all four 32 KiB lower pages,
        # and the upper chip's 32 KiB and both 16 KiB configurations.
        serial(0xe000,3)
        serial(0xa000,6)
        windows(0,1,2,3)
        serial(0xa000,22)
        windows(12,13,14,15)
        for page in range(4):
            serial(0xa000,16+2*page)
            windows(*(4*page+i for i in range(4)))
        serial(0xa000,24)
        for mode,banks in [(0,(20,21,22,23)),(8,(16,17,22,23)),(12,(22,23,30,31))]:
            serial(0x8000,mode)
            windows(*banks)
    else:
        write(0xa001,128)
        for reg,value in ((6,9),(7,4),(0,6)):
            write(0x8000,reg)
            write(0x8001,value)
        # Each tuple is the physical 8 KiB PRG markers and first CHR marker.
        low=(1,4,6,7,6)
        high=(25,20,30,31,134)
        table={37:[low,low,low,(9,12,14,15,6),high,high,high,(25,28,30,31,134)],
               47:[(9,4,14,15,6),high]}
        for group,(a,b,c,d,tile) in enumerate(table[mapper]):
            write(0x6000,group)
            windows(a,b,c,d)
            write(0x2006,0)
            write(0x2006,0)
            code.extend((0xad,7,0x20))  # Discard the delayed PPUDATA read.
            record(0x2007,tile)
    assert slot<63
    write(0xbf,0x5a)
    expected[-1]=0x5a
    loop=0xe100+len(code)
    code.extend((0x4c,loop&255,loop>>8))
    assert len(code)<0x1efa
    # Execute identical instructions on all pages across each remap.
    program=bytearray()
    for marker in range(32):
        page=bytearray(8192)
        page[0]=marker
        page[256:256+len(code)]=code
        page[-6:]=b'\x00\xe1'*3
        program.extend(page)
    tiles=b'' if mapper==105 else b''.join(bytes([i])*1024 for i in range(256))
    header=b'NES\x1a'+bytes([16,len(tiles)//8192,(mapper&15)<<4,mapper&240])+bytes(8)
    return header+program+tiles,bytes(expected)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core',type=Path,action='append',default=[])
    parser.add_argument('--include',type=Path)
    args=parser.parse_args()
    if args.core and not args.include:
        parser.error('supply --include with --core')
    with TemporaryDirectory() as td:
        folder=Path(td).resolve()
        hosts=list(core_hosts(args,folder))
        pads=folder/'idle.bin'
        pads.write_bytes(bytes(12))
        failed=False
        for mapper in (37,47,105):
            data,expected=cartridge(mapper)
            rom=folder/f'board-{mapper}.nes'
            rom.write_bytes(data)
            with Bloodnes(rom) as nes:
                r=nes.run([dict(frames=6)],watch=list(range(0x80,0xc0)))
                measured=bytes(r['watched']) if not r['jammed'] and r['frame']==6 else b''
            results={'Bloodnes':measured}
            for core,(cmd,env) in zip(args.core,hosts):
                p=subprocess.run([*cmd,rom,pads,'--outer-banks'],cwd=folder,env=env,
                                 text=True,capture_output=True,timeout=20)
                report=json.loads(p.stdout.splitlines()[-1]) if p.returncode==0 else {}
                results[core.name]=bytes.fromhex(report['results']) if report.get('frames')==6 else b''
            for name,values in results.items():
                if values==expected:
                    print('PASS',mapper,name)
                else:
                    print('DIFFERENCE',mapper,name,values.hex() or 'unavailable','expected',expected.hex())
                    failed |= name=='Bloodnes'
        return int(failed)


if __name__=='__main__':
    raise SystemExit(main())
