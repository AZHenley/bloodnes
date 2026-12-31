"""Replay the two-player, reset-assisted Dr. Mario TAS on US Rev A.

The original 4058M by poco_cpp, inari80000 and tas_suki uses PRG0.
https://tasvideos.org/6518S describes the resets and virus removal glitch.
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

from endings import LIMIT, ROOT, cartridges, single_member
from explore import Bloodnes

CART = 'd2fbe8b10f762099d320016ddfd4d2961a591fe6dfaaab2efbeb77282264d06a'
MOVIE = '5fd7a60fed6a1907358429d76201f1bd0f578dc44292d01588d6c4a07484d0e2'


def read_movie(path,fetch):
    if not path.exists() and not fetch:
        raise ValueError('missing Dr. Mario controller file, use --fetch')
    raw = path.read_bytes() if path.exists() else subprocess.check_output([
        'curl','-fsSL','--max-time','45','--max-filesize',str(LIMIT),
        'https://tasvideos.org/4058M?handler=Download'])
    data = single_member(BytesIO(raw),'.bk2')
    if sha256(data).hexdigest()!=MOVIE:
        raise ValueError('unexpected input checksum')
    if not path.exists():
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(raw)
    with ZipFile(BytesIO(data)) as bk:
        rows = bk.read('Input Log.txt').splitlines()[2:-1]
    segments = [[]]
    for row in rows:
        if len(row)!=22 or row[:4] not in (b'|..|',b'|.r|'):
            raise ValueError('unexpected input')
        if row[2]==ord('r'):
            segments.append([])
        segments[-1].append(tuple(sum(bit for c,bit in zip(row[i:i+8],(16,32,64,128,8,4,2,1))
                                      if c!=46) for i in (4,13)))
    if len(rows)!=20614 or len(segments)!=21:
        raise ValueError('unexpected movie length')
    return segments


def check(rom,segments,extra):
    env = dict(os.environ,BLOODNES_POWER_RAM='zero',BLOODNES_REGION='ntsc',
               BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF')
    cleared = []
    with Bloodnes(rom,env=env) as nes:
        for level,rows in enumerate(segments):
            if level:
                if extra:
                    nes.request('run',moves=[[1,0,0]])
                nes.request('reset')
            for offset in range(0,len(rows),200):
                moves = [[len(list(g)),a,b] for (a,b),g in groupby(rows[offset:offset+200])]
                result = nes.request('run',moves=moves)
                if result['jammed']:
                    raise ValueError('CPU halted')
            nt = bytes(nes.request('nametables'))
            # Read the STAGE CLEAR panel and two decimal level tiles.
            if (nt[429:434]==bytes.fromhex('1c1d0a100e') and nt[462:467]==bytes.fromhex('0c150e0a1b')
                    and nt[635:637]==bytes(divmod(level,10))):
                cleared.append(level)
        end = nes.request('run',moves=[[600,0,0]])
        if end['jammed'] or end['frame']!=21214+20*extra:
            raise ValueError('incorrect frame count')
    print('Extra frames per reset',extra,'stage clear panels',cleared,'final frame',
          end['frame'],'image',end['image_crc'],'RAM',end['memory_crc'])
    return cleared


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    args = parser.parse_args()
    rom = cartridges(args.roms).get(CART)
    if not rom:
        parser.error('requires Dr. Mario US Rev A')
    segments = read_movie(args.inputs/'4058.zip',args.fetch)
    with ThreadPoolExecutor(2) as pool:
        panels = list(pool.map(lambda extra: check(rom,segments,extra),[0,1]))
    if panels!=[[0],list(range(5))]:
        raise ValueError('stage progress changed, review both runs')
    print('REVIEW neither replay reproduced the PRG0 ending on Rev A')


if __name__=='__main__':
    main()
