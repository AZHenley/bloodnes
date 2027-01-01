"""Exercise all eight NTSC emphasis settings during an active scanline."""
import argparse
from itertools import groupby
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from protocol import Bloodnes, probe
from agent import EXE
from compare import core_hosts
from states import checked

ROOT=Path(__file__).resolve().parents[1]
# PPUMASK grayscale on the cold-boot backdrop selects color $00.
GRAY=(0x626262,0x674837,0x376037,0x43472a,0x4f4680,0x4f3a4f,0x37464f,0x3c3c3c)


def stripes(setup=False):
    image=bytearray(probe())
    # Six clocks (18 dots) per LDA/STA pair and three more for JMP.
    code=bytearray()
    if setup:
        # Other cores can cold-boot with different color RAM. Wait two
        # vblanks and explicitly set the backdrop before the stripe loop.
        code+=bytes.fromhex('2c022010fb 2c022010fb a93f8d0620 a9008d0620 8d0720 8d06208d0620')
    start=len(code)
    for bank in range(8):
        code+=bytes([0xa9,bank*32+1,0x8d,1,0x20])
    code+=bytes([0x4c,start,0x80])
    image[16:16+len(code)]=code
    return image


def pixels(png):
    assert png[24:26]==b'\x08\x02'
    at=8
    data=bytearray()
    while at<len(png):
        count=int.from_bytes(png[at:at+4],'big')
        chunk=png[at+4:at+8+count]
        assert zlib.crc32(chunk)==int.from_bytes(png[at+8+count:at+12+count],'big')
        if chunk[:4]==b'IDAT':
            data+=chunk[4:]
        at+=12+count
    raw=zlib.decompress(data)
    assert len(raw)==240*769 and not any(raw[::769])
    for y in range(240):
        row=raw[y*769+1:(y+1)*769]
        yield [int.from_bytes(row[x:x+3],'big') for x in range(0,len(row),3)]


def transitions(rows):
    return sum(a!=b for row in rows for a,b in zip(row,row[1:]))


def compare(args,folder,rom,pads):
    rom.write_bytes(stripes(setup=True))
    with Bloodnes(rom) as nes:
        nes.run([dict(frames=10)])
        count=transitions(pixels(nes.image()))
        assert count>3000
        print('Bloodnes',count,'horizontal color transitions')
    pads.write_bytes(bytes(29)+bytes([1]))
    for cmd,env in core_hosts(args,folder):
        with TemporaryDirectory(dir=folder) as work:
            subprocess.run([*cmd,'--capture',rom,pads],cwd=work,env=env,check=True,capture_output=True)
            raw=(Path(work)/'screens.bin').read_bytes()
            width=raw[0]
            assert width in (2,4) and len(raw)==1+61440*width
            colors=[raw[i:i+width] for i in range(1,len(raw),width)]
            rows=[colors[i:i+256] for i in range(0,61440,256)]
            print(transitions(rows),'horizontal color transitions')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--include',type=Path)
    parser.add_argument('--core',type=Path,action='append',default=[])
    args=parser.parse_args()
    if args.core and not args.include:
        parser.error('provide --include with --core')
    with TemporaryDirectory() as tmp:
        rom=Path(tmp)/'stripes.nes'
        pads=Path(tmp)/'idle.bin'
        rom.write_bytes(stripes())
        pads.write_bytes(bytes(4))
        h=0
        with Bloodnes(rom) as a, Bloodnes(rom) as b:
            initial=a.export_state()
            assert a.image()[25]==3
            for _ in range(2):
                a.run([dict(frames=1)])
                picture=a.image()
                rows=list(pixels(picture))
                for row in rows[::16]:
                    for rgb in row[::16]:
                        h=(h*33+rgb)&0xffffffff
            for row in rows:
                runs=[(GRAY.index(rgb),len(list(run))) for rgb,run in groupby(row)]
                for (bank,width),(nxt,_) in zip(runs[1:-1],runs[2:]):
                    assert width==(27 if bank==7 else 18) and nxt==(bank+1)%8
                assert {bank for bank,_ in runs}==set(range(8))
            state=a.export_state()
            b.import_state(state)
            assert b.image()==picture
            # A bad bank with a valid state CRC must fail atomically.
            try:
                b.import_state(checked(state[:-5]+b'\x08'))
            except ValueError:
                assert b.export_state()==state
            else:
                raise AssertionError('accepted out-of-range emphasis bank')
            b.import_state(initial)
            assert b.image()[25]==3 and b.export_state()==initial
        report=json.loads(subprocess.check_output([EXE,'bench',rom,pads]))
        assert report['video']==h,report
        if args.core:
            compare(args,Path(tmp).resolve(),rom.resolve(),pads.resolve())
    # Only a plain run may write the table. A misspelled check is an error.
    for option,code in [('--check',0),('--help',0),('--chekc',2)]:
        table=(ROOT/'src/display.blood').stat().st_mtime_ns
        done=subprocess.run([sys.executable,ROOT/'tools/emphasis.py',option],capture_output=True)
        assert done.returncode==code and table==(ROOT/'src/display.blood').stat().st_mtime_ns,option
    print('PASS timed NTSC stripes, PNG, desktop raster, cross-process snapshot and generator options')


if __name__=='__main__':
    main()
