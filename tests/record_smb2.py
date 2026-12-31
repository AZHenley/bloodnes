"""Replay three PRG0 Super Mario Bros. 2 movies on a local cartridge.

These are diagnostics, not approved endings. No startup samples are removed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from endings import LIMIT, ROOT, cartridges, fm2, single_member
from explore import Bloodnes
from ram_compare import core_hosts, trace, sample

PRG1 = '728d0ca6751b0c039fc3e34f2e7f27a870afcab30f5e270244ac40979c5f69ca'
# TASVideos publication number, SHA-256 of extracted release, controller frames.
MOVIES = {
    1724: ('a86e49b17620a4e9026931168cb2da9d43daed2cb84da2c99b93a9cd910a42a4',27715),
    3640: ('191968e6bb55845229c432f9cb801c6bca0c5232f90f65b3d592eeac6dbc39ab',30099),
    6366: ('b315634dbadef8d93c2426f28f7e454812d1515c84510fdce4e7dbf932f88e07',66221),
}
# Level, area, lives, health, X, Y, world, mode.
WATCH = [0x531,0x532,0x4ed,0x4c2,0x28,0x32,0x635,0x4ec]


def movie(number, folder, fetch):
    digest,frames = MOVIES[number]
    path = folder/f'{number}.zip'
    if not fetch and not path.exists():
        raise ValueError(f'missing {path.name}, use --fetch')
    raw = path.read_bytes() if path.exists() else subprocess.check_output([
        'curl','-fsSL','--max-time','45','--max-filesize',str(LIMIT),
        f'https://tasvideos.org/{number}M?handler=Download'])
    data = single_member(BytesIO(raw),'.bk2' if number==6366 else '.fm2')
    if sha256(data).hexdigest()!=digest:
        raise ValueError('movie checksum mismatch')
    if not path.exists():
        path.write_bytes(raw)
    if number==6366:
        with ZipFile(BytesIO(data)) as archive:
            rows = archive.read('Input Log.txt').splitlines()[2:-1]
        stream = bytearray()
        for row in rows:
            if len(row)!=22 or not row.startswith(b'|..|') or row[12:]!=b'|........|':
                raise ValueError('unexpected BK2 input')
            stream.extend((sum(bit for c,bit in zip(row[4:12],(16,32,64,128,8,4,2,1)) if c!=46),0))
    else:
        # Movie 1724 explicitly powers on at the first frame. Movie 3640
        # leaves the second controller field empty. Supply a neutral pad.
        if number==3640:
            data = data.replace(b'port1 0',b'port1 1').replace(b'|||',b'|........||')
        stream = fm2(data,0)
    if len(stream)!=2*frames or any(stream[1::2]):
        raise ValueError('unexpected input length or second player')
    return stream


def collect(rom, stream):
    with Bloodnes(rom) as nes:
        result = sample(nes,stream,WATCH)
        n = len(stream)//2
        end = nes.request('run',moves=[[1400,0,0]])
        if end['jammed'] or end['frame']!=n+1400:
            raise ValueError('incomplete neutral tail')
    return result,end['image_crc']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--include',type=Path)
    parser.add_argument('--core',type=Path,action='append',default=[])
    parser.add_argument('--fail-on-continue',action='store_true',help='fail if the continue menu is observed')
    args = parser.parse_args()
    if args.core and not args.include:
        parser.error('--core needs --include')
    rom = cartridges(args.roms).get(PRG1)
    if not rom:
        parser.error('requires the USA PRG1 cartridge')
    args.inputs.mkdir(exist_ok=True,parents=True)
    os.environ.update(BLOODNES_POWER_RAM='zero',BLOODNES_REGION='ntsc',
                      BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF')
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        hosts = list(core_hosts(args,folder,'ram_host.c'))
        cart = folder/'game.nes'
        cart.write_bytes(single_member(rom,'.nes') if rom.suffix.lower()=='.zip' else rom.read_bytes())

        def check(number):
            data = movie(number,args.inputs,args.fetch)
            values,last = collect(rom,data)
            first = next((i+1 for i,v in enumerate(values[::8]) if v==1),None)
            death = next((i+1 for i,v in enumerate(values[2::8]) if i>10 and v==0),None)
            print(f'{number}M, {len(data)//2} frames, first 1-2 {first}, zero lives {death},',
                  'REVIEW continue menu' if last==1432379369 else f'REVIEW new endpoint {last}',flush=True)
            path = folder/f'{number}.bin'
            # Only compare the opening through the first lost life.
            count = 4200
            path.write_bytes(data[:count*2])
            for core,host in zip(args.core,hosts):
                raw = trace(host,cart,path,count,folder)
                for index in range(count):
                    actual = values[index*8:index*8+8]
                    ref = bytes(raw[index*2048+i] for i in WATCH)
                    if actual!=ref:
                        print(number,core.name,'first watched difference',index+1,actual.hex(),ref.hex())
                        break
                else:
                    print(number,core.name,'watched bytes matched for the first 4200 frames')
            return last==1432379369

        with ThreadPoolExecutor(3) as pool:
            menus = list(pool.map(check,MOVIES))
    return int(args.fail_on_continue and any(menus))


if __name__=='__main__':
    raise SystemExit(main())
