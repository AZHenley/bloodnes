"""Exercise synthetic NES 2.0 cartridge geometries from the licensed audit.

Run after compatibility.py has cached nes.xml. Optionally pass --report the
audit JSON to map missing payloads to probes. No game data is used or tested.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple
import xml.etree.ElementTree as ET

from compatibility import catalog, DIGEST, ROOT, SYSTEMS
from outer_banks import cartridge as outer_cartridge
from protocol import Bloodnes


class Geometry(NamedTuple):
    mapper: int
    sub: int
    timing: str
    prg: int  # All memory sizes in KiB
    chr: int
    ram: int
    nvram: int
    vram: int
    mirror: int  # -1 mapper-controlled, 0 horizontal, 1 vertical, 4 four-screen

    def header(self):
        def shift(size):
            assert not size & (size-1)
            return size.bit_length()+3 if size else 0

        flags=(self.mirror==1) | (8 if self.mirror==4 else 0) | (2 if self.nvram else 0)
        # Extra nametable memory is signaled by bit 3, not CHR RAM.
        return b'NES\x1a'+bytes([self.prg//16,self.chr//8,(self.mapper&15)<<4 | flags,
                                self.mapper&240 | 8,self.sub<<4,0,
                                shift(self.ram) | shift(self.nvram)<<4,
                                shift(self.vram) if self.mirror!=4 else 0,
                                int(self.timing=='pal'),0,0,0])


def geometry(board,mapper,timing):
    def size(tag,battery=False):
        return sum(int(chip.attrib['size'].removesuffix('k')) for chip in board.findall(tag)
                   if (chip.get('battery')=='1')==battery)

    sub=0
    if board.get('type') in ('NES-SEROM','NES-SHROM','NES-SH1ROM'):
        sub=5
    if board.get('type')=='NES-HKROM':
        sub=1
    if mapper==34:
        sub=2
    pad=board.find('pad')
    mirror=int(pad.attrib['h']) if pad is not None else -1
    if mapper in (4,206) and size('chr') and size('vram'):
        mirror=4
    # MMC6 has 1 KiB of internal battery-backed RAM, no external WRAM chip.
    nvram=1 if mapper==4 and sub==1 else size('wram',True)
    return Geometry(mapper,sub,timing,size('prg'),size('chr'),size('wram'),
                    nvram,size('vram'),mirror)


def groups(path,cases):
    result=defaultdict(set)
    for game in ET.parse(path).getroot():
        if game.get('class')!='Licensed' or game.get('subclass') in ('Unreleased','Test Cart'):
            continue
        for cart in game.findall('cartridge'):
            timing=SYSTEMS.get(cart.get('system'))
            if not timing or cart.get('dump')!='ok':
                continue
            board=cart.find('board')
            mapper=int(board.attrib['mapper'])
            key=(cart.attrib['sha1'].upper(),timing,mapper)
            result[geometry(board,mapper,timing)].add(key)
    assert set().union(*result.values())==set(cases)
    return result


def cartridge(g):
    m,n,c=g.mapper,g.prg//8,g.chr
    if m in (37,47,105):
        data,expected=outer_cartridge(m)
        assert len(data)==16+1024*(g.prg+c)
        return g.header()+data[16:],expected

    # Disable interrupts and rendering, clear results, and wait two vblanks.
    code=bytearray.fromhex('78 d8 a2 ff 9a a9 00 8d 00 20 8d 01 20 '
                           'a2 3f 95 80 ca 10 fb 2c 02 20 10 fb 2c 02 20 10 fb')
    expected=bytearray()

    def write(addr,value):
        code.extend((0xa9,value,0x8d,addr&255,addr>>8))

    def serial(addr,value):
        for bit in range(5):
            write(addr,(value>>bit)&1)

    def read(addr,value):
        code.extend((0xad,addr&255,addr>>8,0x85,0x80+len(expected)))
        expected.append(value)

    def windows(*banks):
        for i,bank in enumerate(banks):
            read(0x8000+8192*i,bank)

    def ppu(addr,value,store=False):
        write(0x2006,addr>>8)
        write(0x2006,addr&255)
        if store:
            write(0x2007,value)
        else:
            code.extend((0xad,7,0x20))  # discard buffered byte
            read(0x2007,value)

    def nametables(mirror):
        for i in range(4):
            ppu(0x2000+i*1024,40+i,True)
        aliases={0:[41,41,43,43],1:[42,43,42,43],2:[43]*4,4:[40,41,42,43]}
        for i,value in enumerate(aliases[mirror]):
            ppu(0x2000+i*1024,value)

    if m in (0,3,13):
        windows(0,1,2%n,3%n)
        if m==0:
            ppu(0x1c00,7)
        if m==3:
            write(0x8fff,c//8-1)
            ppu(0,c-8)
        if m==13:
            for bank,value in ((3,42),(0,99)):
                write(0x8fff,bank)
                ppu(0x1000,value,True)
            write(0x8fff,3)
            ppu(0x1000,42)
    elif m==1:
        serial(0x8000,0x1e)
        serial(0xa000,0)
        serial(0xe000,0)
        read(0x8000,0)
        serial(0xe000,1)
        if g.sub==5:
            windows(0,1,2,3)
        else:
            windows(2,3,min(n,32)-2,min(n,32)-1)
        if g.ram+g.nvram:
            write(0x6000,73)
            read(0x6000,73)
        if c:
            serial(0xa000,c//4-1)
            ppu(0,c-4)
        if n==64:
            serial(0xa000,16)
            windows(34,35,62,63)
        if g.ram+g.nvram==16:
            serial(0xa000,8)
            write(0x6000,82)
            serial(0xa000,0)
            read(0x6000,73)
    elif m==2:
        write(0x8fff,0)
        read(0x8000,0)
        write(0x8fff,n//2-2)
        windows(n-4,n-3,n-2,n-1)
    elif m in (4,118,119,206):
        write(0x8000,6)
        write(0x8001,0)
        read(0x8000,0)
        for reg,value in ((6,n-3),(7,1)):
            write(0x8000,reg)
            write(0x8001,value)
        windows(n-3,1,n-2,n-1)
        if c:
            write(0x8000,2)
            write(0x8001,c-1)
            ppu(0x1000,c-1)
        if m==119:
            write(0x8001,64)
            ppu(0x1000,42,True)
            write(0x8001,c-1)
            ppu(0x1000,c-1)
            write(0x8001,64)
            ppu(0x1000,42)
        if g.ram+g.nvram==8:
            write(0xa001,128)
            write(0x6000,82)
            read(0x6000,82)
        if g.sub==1:  # Both MMC6 halves are mirrored across $7000-$7fff.
            write(0x8000,32)
            write(0xa001,240)
            write(0x7000,81)
            write(0x7200,82)
            read(0x7400,81)
            read(0x7e00,82)
    elif m==5:
        write(0x5100,3)
        write(0x5114,128)
        read(0x8000,0)
        write(0x5114,128+n-4)
        read(0x8000,n-4)
        read(0xe000,n-1)
        write(0x5101,3)
        write(0x5120,c-1)
        ppu(0,c-1)
        if g.nvram:
            write(0x5102,2)
            write(0x5103,1)
            # ETROM has two separate 8 KiB chips behind selects 0 and 4.
            banks={8:[0],16:[0,4],32:[0,1,2,3]}[g.ram+g.nvram]
            for bank in banks:
                write(0x5113,bank)
                write(0x6000,80+bank)
            for bank in banks:
                write(0x5113,bank)
                read(0x6000,80+bank)
    elif m in (7,34,66):
        write(0x8fff,0)
        read(0x8000,0)
        bank=n//4-1
        write(0x8fff,(bank<<4 | (c//8-1)) if m==66 else bank)
        windows(n-4,n-3,n-2,n-1)
        if m==66:
            ppu(0,c-8)
    elif m==9:
        write(0xa000,0)
        read(0x8000,0)
        write(0xa000,5)
        windows(5,n-3,n-2,n-1)
        for addr in (0xb000,0xc000):
            write(addr,3)
        ppu(0,12)
    elif m==69:
        write(0x8000,9)
        write(0xa000,0)
        read(0x8000,0)
        write(0xa000,n-2)
        read(0x8000,n-2)
        read(0xe000,n-1)
        write(0x8000,0)
        write(0xa000,c-1)
        ppu(0,c-1)
        if g.ram:
            write(0x8000,8)
            write(0xa000,192)
            write(0x6000,81)
            read(0x6000,81)
    else:
        raise ValueError(g)

    if not c:
        ppu(0,75,True)
        ppu(0,75)
    if g.mirror!=-1:
        nametables(g.mirror)
    elif m==7:
        nametables(2)
        write(0x8fff,16)
        ppu(0x2000,73,True)
        write(0x8fff,0)
        ppu(0x2000,43)
    elif m==118:
        # On TxSROM the upper bit of each 1 KiB CHR bank selects CIRAM A10.
        for mirror,pages in enumerate(((0,0,1,1),(0,1,0,1))):
            for i,page in enumerate(pages):
                write(0x8000,0x82+i)
                write(0x8001,page<<7)
            nametables(mirror)
    elif m in (1,4,5,9,69,119):
        for horizontal in (0,1):
            if m==1:
                serial(0x8000,0x1e+horizontal)
            elif m==5:
                write(0x5105,0x50 if horizontal else 0x44)
            elif m==69:
                write(0x8000,12)
                write(0xa000,horizontal)
            else:
                write(0xf000 if m==9 else 0xa000,horizontal)
            nametables(1-horizontal)

    assert len(expected)<63
    write(0xbf,90)
    loop=0xe100+len(code)
    code.extend((0x4c,loop&255,loop>>8))
    assert len(code)<0xeff
    # Replicate the reset stub across remaps. $8fff drives all bits high
    # on the discrete boards so bus conflicts cannot mask a bank number.
    page=bytearray(8192)
    page[0xfff]=255
    page[256:256+len(code)]=code
    page[-6:]=b'\x00\xe1'*3
    program=bytearray()
    for i in range(n):
        page[0]=i
        program.extend(page)
    tiles=b''.join(bytes([i])*1024 for i in range(c))
    return g.header()+program+tiles,bytes(expected).ljust(63,b'\0')+b'Z'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog',type=Path,default=ROOT/'.cache/licensed/nes.xml')
    parser.add_argument('--report',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if os.getenv('BLOODNES_REGION'):
        parser.error('unset BLOODNES_REGION to test header timing')
    cases=catalog(args.catalog,False)
    boards=groups(args.catalog,cases)
    missing=set()
    if args.report:
        report=json.loads(args.report.read_text())
        status={(r['payload'],r['region'],r['mapper']):r['status'] for r in report['cases']}
        if report['catalog']!=DIGEST or set(status)!=set(cases):
            parser.error('audit report does not match catalog')
        missing={k for k in cases if status[k]=='missing'}

    rows=[]
    failed=set()
    with TemporaryDirectory() as td:
        for i,(g,keys) in enumerate(sorted(boards.items())):
            rom=Path(td)/f'probe-{i}.nes'
            data,expected=cartridge(g)
            rom.write_bytes(data)
            with Bloodnes(rom) as nes:
                start=nes.run([dict(frames=2)])
                r=nes.run([dict(frames=4)],watch=list(range(0x80,0xc0)))
                actual=bytes(r['watched'])
            # Four complete frames in forced blank, allowing instruction overshoot.
            ticks=r['cycles']-start['cycles']
            cadence=4*341*(312/3.2 if g.timing=='pal' else 262/3)
            ok=(actual==expected and not r['jammed'] and r['frame']==6 and
                r['mapper']==g.mapper and abs(ticks-cadence)<=8)
            if not ok:
                failed.update(keys)
                print('FAIL',g,'cycles',ticks,'actual',actual.hex(),'expected',expected.hex())
            rows.append(dict(geometry=g._asdict(),passed=ok,cycles=ticks,cases=sorted(keys),
                             missing=sorted(keys&missing) if args.report else None))
    # The same payload and region can have several physical board variants.
    # Count its key once, and only pass it if every associated probe passes.
    summary=dict(geometries=len(rows),passed=sum(r['passed'] for r in rows),
                 by_timing={t:sum(g.timing==t for g in boards) for t in ('ntsc','pal')},
                 mappers=len({g.mapper for g in boards}),cases=len(cases),
                 cases_with_all_probes_passing=len(cases)-len(failed))
    if args.report:
        summary.update(missing_cases=len(missing),missing_with_all_probes_passing=len(missing-failed),
                       geometries_with_missing_cases=sum(bool(r['missing']) for r in rows),
                       geometries_only_missing=sum(r['cases']==r['missing'] for r in rows))
    print('Synthetic board probes',json.dumps(summary))
    if args.output:
        result=dict(catalog=DIGEST,summary=summary,probes=rows)
        args.output.write_text(json.dumps(result,indent=2)+'\n')
    return int(bool(failed))


if __name__=='__main__':
    raise SystemExit(main())
