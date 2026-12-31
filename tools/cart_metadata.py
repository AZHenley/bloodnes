"""Build the legacy header correction table from the benchmark's pinned XML."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
DIGEST='29b4a049071ca76419ff8db03084c5c0edcbf7eedd61f70720648d5003c9a11a'


# Legacy CHR overdumps with a complete chip at a known bank offset.
# Full PRG+CHR CRC -> mapper, PRG units, CHR units, start, length, chip CRC
# (the last CRC covers PRG and the actual CHR chip, as in NesCartDB).
OVERDUMPS={
    0x398a627d: (0,2,4,0,1,0x77833016),  # Chubby Cherub
    0x703e1948: (3,2,4,0,2,0xab2006b4),  # Donkey Kong Classics
    0x2a79d3ba: (119,8,16,0,8,0x383cabbf),  # High Speed
    0x238e1848: (3,2,4,2,2,0xbbed6e6e),  # The Legend of Kage
    0x0fc72a80: (1,8,16,0,8,0x20353e63),  # Peter Pan & the Pirates
    0x06c4fd92: (1,16,32,0,16,0x06961be4),  # Skate or Die 2
    0x9474c09c: (1,8,16,0,4,0xe7ead93b),  # Yoshi
}


# Legacy captures recorded eight full CPU windows of a 128 KiB UNROM.
# Container CRC -> CRC of the PRG chip after removing fixed-bank copies.
UNROM_WINDOWS={
    0x932ff06e: 0xa3c0d49f,  # Classic Concentration
    0xa8138860: 0x3869e598,  # Hollywood Squares
    0x3c9fe649: 0xa0230d75,  # WWF WrestleMania Challenge
}


def overdump_table(boards):
    result=['', '// Original CRC and geometry -> catalog CRC, starting CHR bank, CHR bank count.',
            'fn legacy_chr(crc: u32, id: u8, pages: u8, tiles: u8) -> u64 {',
            '    match crc {']
    for source,(mapper,pages,tiles,start,length,crc) in sorted(OVERDUMPS.items()):
        key=crc<<24 | mapper<<16 | pages<<8 | length
        if key not in boards or not (0<length<tiles and 0<=start<=tiles-length):
            raise ValueError(f'bad CHR overdump metadata {source:08x}')
        result.append(f'        0x{source:08x} => if id=={mapper} && pages=={pages} && tiles=={tiles} '
                      f'{{ 0x{crc:08x}{start:02x}{length:02x} }} else {{ 0 }},')
    result.extend(['        _ => 0','    }','}', '',
                   '// CRC of a legacy window capture -> CRC of the UNROM chip.',
                   'fn legacy_unrom(crc: u32) -> u32 {', '    match crc {'])
    for source,crc in sorted(UNROM_WINDOWS.items()):
        if (crc<<24 | 2<<16 | 8<<8) not in boards:
            raise ValueError(f'bad UNROM metadata {source:08x}')
        result.append(f'        0x{source:08x} => 0x{crc:08x},')
    return '\n'.join(result+['        _ => 0','    }','}',''])


def mmc1_table(records):
    result=['', '// Fixed 32 KiB PRG (5) and SOROM split RAM (2).',
            'fn legacy_mmc1(crc: u32, pages: u8, tiles: u8) -> u8 {',
            '    match crc {']
    for crc,variants in sorted(records.items()):
        if len(variants)!=1:
            continue
        pages,tiles,board=next(iter(variants))
        if board in ('NES-SEROM','NES-SHROM','NES-SH1ROM'):
            assert pages==2
            sub=5
        elif board=='NES-SOROM':
            assert pages==16 and not tiles
            sub=2
        else:
            continue
        result.append(f'        0x{crc:08x} => if pages=={pages} && tiles=={tiles} {{ {sub} }} else {{ 0 }},')
    return '\n'.join(result+['        _ => 0','    }','}',''])


def generate(data):
    if sha256(data).hexdigest()!=DIGEST:
        raise ValueError('expected pinned NesCartDB XML from tests/compatibility.py --fetch')
    boards=defaultdict(set)
    non_pal=set()
    mmc1=defaultdict(set)
    for game in ET.fromstring(data):
        for cart in game.findall('cartridge'):
            system=cart.get('system','')
            if not system.startswith('NES-PAL'):
                non_pal.add(cart.get('sha1'))
            # Also include hardwired Japanese NROM, UxROM and CNROM boards.
            # Include overlapping entries in the same ambiguity check.
            if system=='Famicom':
                if cart.find('board').get('mapper') not in ('0','2','3'):
                    continue
            elif not system.startswith('NES-'):
                continue
            if (game.get('class')!='Licensed' or
                game.get('subclass') in ('Unreleased','Test Cart') or cart.get('dump')!='ok'):
                continue
            board=cart.find('board')
            mapper=int(board.attrib['mapper'])
            prg=sum(int(x.attrib['size'][:-1]) for x in board.findall('prg'))
            tiles=sum(int(x.attrib['size'][:-1]) for x in board.findall('chr'))
            # A legacy iNES header cannot express an 8 KiB PRG chip.
            if system=="Famicom" and prg==8:
                continue
            assert prg%16==tiles%8==0 and mapper<256
            key=int(cart.attrib['crc'],16)<<24 | mapper<<16 | prg//16<<8 | tiles//8
            if mapper==1:
                mmc1[int(cart.attrib['crc'],16)].add((prg//16,tiles//8,board.get('type')))
            pad=board.find('pad')
            # The horizontal solder pad connects CIRAM A10 to PPU A10,
            # producing vertical mirroring. Skip ambiguous board wiring.
            wiring=0 if pad is None else 1+int(pad.attrib['h'])
            boards[key].add((cart.attrib['sha1'],wiring))
    entries=[]
    for key,variants in sorted(boards.items()):
        if len(variants)!=1:
            continue
        digest,flags=next(iter(variants))
        if digest not in non_pal:
            flags|=4
        if flags:
            entries.append(f'0x{key<<3 | flags:015x}')
    lines=['    '+','.join(entries[i:i+5])+',' for i in range(0,len(entries),5)]
    return ('namespace bloodnes\n\n'
            '// Generated by tools/cart_metadata.py from BootGod’s NesCartDB (2016-08-20).\n'
            '// CRC32, mapper, PRG count, CHR count, PAL-only bit, two wiring bits.\n'
            f'const CART_PINS:[u64;{len(entries)}]=[\n'+'\n'.join(lines)+'\n]\n'+overdump_table(boards)+mmc1_table(mmc1))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog',type=Path,default=ROOT/'.cache/licensed/nes.xml')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    output=ROOT/'src/cart_pins.blood'
    generated=generate(args.catalog.read_bytes())
    if args.check:
        if output.read_text()!=generated:
            parser.error('cartridge metadata out of date')
    else:
        output.write_text(generated)
