"""Send 6502 bank-selection programs through NES multicarts and Famicom boards."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts
from protocol import Bloodnes


def cartridge(mapper,sub=0):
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

    def ppu_read(address,marker):
        write(0x2006,address>>8)
        write(0x2006,address&255)
        code.extend((0xad,7,0x20))
        record(0x2007,marker)

    def nametables(mode):
        # Write to all four quadrants, then identify physical aliases.
        for i in range(4):
            write(0x2006,0x20+4*i)
            write(0x2006,0)
            write(0x2007,10+i)
        for i,marker in enumerate(mode):
            ppu_read(0x2000+1024*i,marker)

    # The G-101 submapper 1 cartridge uses 128 KiB of each chip.
    count=16 if mapper==75 or (mapper==32 and sub==1) else 32
    if mapper in (16,159):
        base=0x6000 if sub==4 else 0x8000
        write(base+8,9)
        windows(18,19,30,31)
        for i in range(8):
            write(base+i,31*i+2)
            ppu_read(1024*i,31*i+2)
        for mode,alias in enumerate(([12,13,12,13],[11,11,13,13],[13]*4,[13]*4)):
            write(base+9,mode)
            nametables(alias)
    elif mapper==18:
        for i,bank in enumerate([21,13,26,19,224,85,108,123,213,180,255]):
            port=(0x8000 if i<3 else 0xa000)+((i if i<3 else i-3)//2)*0x1000
            port+=((i if i<3 else i-3)%2)*2
            write(port,bank&15)
            write(port+1,bank>>4)
        windows(21,13,26,31)
        for i,bank in enumerate([19,224,85,108,123,213,180,255]):
            ppu_read(1024*i,bank)
        for mode,alias in enumerate(([11,11,13,13],[12,13,12,13],[13]*4,[13]*4)):
            write(0xf002,mode)
            nametables(alias)
    elif mapper==210:
        for i in range(8):
            write(0x8000+i*2048,255-i*17)
            ppu_read(1024*i,255-i*17)
        write(0xe800,9)
        write(0xf000,27)
        for mode,alias in enumerate(([13]*4,[12,13,12,13],[13]*4,[11,11,13,13])):
            write(0xe000,mode*64+18)
            windows(18,9,27,31)
            nametables([11,11,13,13] if sub==1 else alias)
    elif mapper==32:
        write(0x8000,17)
        write(0xa000,29)
        write(0x9000,0)
        initial=(1,13,14,15) if sub else (17,29,30,31)
        windows(*initial)
        nametables([13]*4 if sub else [12,13,12,13])
        write(0x9000,3)
        windows(*(initial if sub else (30,29,17,31)))
        write(0x8000,3)
        windows(*((3,13,14,15) if sub else (30,29,3,31)))
        nametables([13]*4 if sub else [11,11,13,13])
        for i in range(8):
            write(0xb000+i,255-i*31)
        for i in range(8):
            ppu_read(1024*i,(255-i*31)%(count*8))
    elif mapper==75:
        for address,value in ((0x8000,12),(0xa000,4),(0xc000,9)):
            write(address,value)
        windows(12,4,9,15)
        write(0xe000,5)
        write(0xf000,12)
        for mode,low,high in [(0,5,12),(3,21,12),(4,5,28),(7,21,28)]:
            write(0x9000,mode)
            ppu_read(0,low*4)
            ppu_read(0x1fff,high*4+3)
            nametables([11,11,13,13] if mode&1 else [12,13,12,13])
        write(0xe000,8)
        write(0xf000,3)
        ppu_read(0,96)
        ppu_read(0x1000,76)
    elif mapper==105:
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
            ppu_read(0,tile)
    assert slot<63
    write(0xbf,0x5a)
    expected[-1]=0x5a
    loop=0xe100+len(code)
    code.extend((0x4c,loop&255,loop>>8))
    assert len(code)<0x1efa
    # Execute identical instructions on all pages across each remap.
    program=bytearray()
    for marker in range(count):
        page=bytearray(8192)
        page[0]=marker
        page[256:256+len(code)]=code
        page[-6:]=b'\x00\xe1'*3
        program.extend(page)
    tiles=b'' if mapper==105 else b''.join(bytes([i])*1024 for i in range(count*8))
    nes2=8 if mapper in (16,18,32,75,159,210) else 0
    header=b'NES\x1a'+bytes([count//2,len(tiles)//8192,(mapper&15)<<4,(mapper&240)|nes2,sub<<4])+bytes(7)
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
        for mapper,sub in ((37,0),(47,0),(105,0),(32,0),(32,1),(75,0),(18,0),(210,1),(210,2),(16,4),(16,5),(159,0)):
            data,expected=cartridge(mapper,sub)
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
                    print('PASS',mapper,sub,name)
                else:
                    print('DIFFERENCE',mapper,sub,name,values.hex() or 'unavailable','expected',expected.hex())
                    failed |= name=='Bloodnes'
        return int(failed)


if __name__=='__main__':
    raise SystemExit(main())
