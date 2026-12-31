"""Replay TASVideos 4210M (B 19-5 all clear) and 4853M (A maximum score).

The published outcomes are at https://tasvideos.org/4210M and
https://tasvideos.org/4853M. Intermediate RAM and image hashes are local.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from itertools import groupby
import os
from pathlib import Path
import subprocess
from zipfile import ZipFile

from endings import LIMIT, ROOT, cartridges, fm2, single_member
from explore import Bloodnes

CART = '2ae5fb18a1bf841077e3872ba05060f030ea0bfc573994b2f8fe2fb570dc7853'
HASHES = {
    4210: '450a37bbf20d900d27383ac5619cb184db059d28d73fa0177faa2abbf28c6c67',
    4853: '5529dc97ac0d7914c488c4bd9d5d962b26ac0ac9b191e394dc2e2fbf26739a8a',
}


def movie(number, folder, fetch):
    path = folder / f'{number}.zip'
    if not path.exists() and not fetch:
        raise ValueError(f'missing {path.name}, use --fetch')
    data = path.read_bytes() if path.exists() else subprocess.check_output([
        'curl','-fsSL','--max-time','45','--max-filesize',str(LIMIT),
        f'https://tasvideos.org/{number}M?handler=Download'])
    raw = single_member(BytesIO(data),'.bk2' if number==4210 else '.fm2')
    if sha256(raw).hexdigest()!=HASHES[number]:
        raise ValueError('unexpected controller movie hash')
    if not path.exists():
        path.write_bytes(data)
    # Drop the initial neutral pad row in both recordings. The BK2 reset
    # on that row is applied separately before the first frame.
    if number==4853:
        raw = raw.replace(b'port1 0',b'port1 1').replace(b'|||',b'|........||')
        return fm2(raw,1)
    with ZipFile(BytesIO(raw)) as archive:
        rows = archive.read('Input Log.txt').splitlines()[2:-1]
    if rows[0]!=b'|.r|........|':
        raise ValueError('unexpected startup command')
    result = bytearray()
    for row in rows[1:]:
        if len(row)!=13 or row[:4]!=b'|..|' or row[-1:]!=b'|':
            raise ValueError('unexpected BK2 row')
        result.extend((sum(bit for c,bit in zip(row[4:12],(16,32,64,128,8,4,2,1)) if c!=46),0))
    return result


# Frame, level, decimal lines remaining (B) or cleared (A), score,
# number of occupied cells and picture CRC. The B success banner itself
# occupies 30 cells one frame after the empty playfield.
CHECKS = {
    4210: [(440,19,25,0,70,1561092827), (2216,19,3,36400,18,3327949315),
           (2390,19,0,39200,0,1474618419), (2516,19,0,39200,30,1196420716)],
    4853: [(440,18,0,2,12,3312881674), (10404,22,168,988831,36,2613345161),
           (10484,23,172,999999,0,3469245814), (10704,23,172,999999,20,3786184947)],
}


def play(rom, number, args):
    data = movie(number,args.inputs,args.fetch) + bytes(600)
    if len(data)!=2*CHECKS[number][-1][0] or any(data[1::2]):
        raise ValueError('invalid length or second player input')
    env = dict(os.environ,BLOODNES_REGION='ntsc',BLOODNES_POWER_RAM='zero',
               BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF')
    with Bloodnes(rom,env=env) as nes:
        if number==4210:
            nes.request('reset')
        offset = 0
        for expected in CHECKS[number]:
            end = expected[0]
            for start in range(offset,end,100):
                buttons = data[2*start:2*min(end,start+100):2]
                moves = [[len(list(g)),key,'unplugged'] for key,g in groupby(buttons)]
                report = nes.request('run',moves=moves)
                if report['jammed']:
                    raise ValueError(f'{number}M halted')
            offset = end
            ram = nes.ram()
            lines = int(ram[0x50:0x52][::-1].hex())
            score = int(ram[0x53:0x56][::-1].hex())
            count = sum(v!=0xef for v in ram[0x400:0x4c8])
            actual = report['frame'],ram[0x44],lines,score,count,report['image_crc']
            if actual!=expected or (number==4210 and ram[0x59]!=5):
                raise ValueError(f'{number}M got {actual}, expected {expected}, height {ram[0x59]}')
        print(f'PASS {number}M, {offset} frames, level {ram[0x44]}, score {score}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    args = parser.parse_args()
    rom = cartridges(args.roms).get(CART)
    if not rom:
        parser.error('missing Nintendo Tetris US cartridge')
    args.inputs.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda number: play(rom,number,args),CHECKS))


if __name__=='__main__':
    main()
