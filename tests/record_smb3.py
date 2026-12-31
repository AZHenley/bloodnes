"""Check the front-loader archive's adaptation of the SMB3 warp route.

The route and commentary are at https://tasvideos.org/3922M and
https://tasvideos.org/6274S. Frame numbers, RAM and CRCs are local
regression data. The controller archive's BK2 is distinct from its R08.
Both controller headers name PRG0 (MD5 B76F978AD3076EA67F2B0ACA7399C9E9).
The local test cartridge is Rev A (MD5 55B7111567C1709E849C574078699577).
Both hashes exclude the iNES header.
"""
import argparse
import base64
from hashlib import sha256
from io import BytesIO
from itertools import groupby
import json
import os
from pathlib import Path
import subprocess

from endings import LIMIT, ROOT, cartridges, fm2, inputs, single_member
from explore import Bloodnes

# World index ($0727) and area tileset ($070A) on each change.
WORLDS = [(1,255),(3,0),(6597,8),(7176,7)]
AREAS = [
    (1,0),(412,1),(1717,0),(1908,3),(3122,0),(3296,1),(4405,7),
    (5013,0),(5238,2),(6298,0),(7463,10),(13895,0),(14072,10),
    (19156,0),(19385,14),(19593,0),(19802,10),(23358,0),(23570,14),
    (23777,0),(23930,1),(25319,0),(25481,14),(26973,0),(27169,2),
    (29346,0),(29605,14),(29812,0),(29947,10),(34459,0),(34751,2),
]
SCENES = [
    (1400,3479639479,'1-1'), (2600,1903668760,'1-2'),
    (4600,4119170328,'1-3 whistle'), (6000,2515465423,'1-Fortress whistle'),
    (6800,2254378371,'Warp Zone'), (7400,364904463,'World 8 map'),
    (13600,2175599381,'8-Tank'), (18800,44218958,'8-Navy'),
    (19400,610595545,'pipe'), (23200,3501383861,'8-Airship'),
    (23600,1139132028,'pipe'), (25000,4128634417,'8-1 clear'),
    (26600,1824839135,'8-2'), (29200,353702373,'8-Fortress'),
    (29600,2273799244,'pipe'), (34200,3075455868,'8-Tank 2'),
    (37200,2382539529,'Bowser room'), (38123,88736727,'rescue'),
]


def published(folder, fetch):
    path = folder/'3922.zip'
    if not path.exists() and not fetch:
        raise ValueError('missing 3922.zip, use --fetch')
    archive = path.read_bytes() if path.exists() else subprocess.check_output([
        'curl','-fsSL','--max-time','45','--max-filesize',str(LIMIT),
        'https://tasvideos.org/3922M?handler=Download'])
    payload = single_member(BytesIO(archive),'.fm2')
    if sha256(payload).hexdigest()!='c6913da04cbde71206bc7c148fee2e8b1408c9e4949ba6cbccc55392bf512426':
        raise ValueError('unexpected published input')
    if not path.exists():
        path.write_bytes(archive)
    # The original uses only player one. Pad the unused field for the parser.
    raw = fm2(payload.replace(b'port1 0',b'port1 1').replace(b'|||',b'|........||'),0)
    if len(raw)!=37522*2 or any(raw[:2]) or any(raw[2*22681:2*22782]):
        raise ValueError('expected neutral frames at startup and during the airship')
    # Only for comparing the two sources. Play the unmodified BK2 below.
    return raw[2:22782*2]+bytes(2)+raw[22782*2:]+bytes(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    args = parser.parse_args()
    args.inputs.mkdir(exist_ok=True,parents=True)
    case = next(c for c in json.loads((ROOT/'tests/endings.json').read_text())
                if c['game']=='Super Mario Bros. 3' and c['movie'].endswith('.bk2'))
    rom = cartridges(args.roms).get(case['cart_sha256'])
    if not rom:
        parser.error('missing local Super Mario Bros. 3 cartridge')
    data = inputs(case,args.inputs,args.fetch)
    if data!=published(args.inputs,args.fetch):
        raise ValueError('BK2 no longer matches the documented FM2 adaptation')
    data += bytes(2*case['tail'])
    env = dict(os.environ,BLOODNES_POWER_RAM=case['power_ram'],BLOODNES_REGION='ntsc',
               BLOODNES_LXA='FF',BLOODNES_POWER_PALETTE='measured')
    trace = bytearray()
    start = 0
    with Bloodnes(rom,env=env) as nes:
        for end,crc,label in SCENES:
            while start<end:
                block = data[2*start:2*min(start+256,end)]
                moves = [[len(list(g)),a,b] for (a,b),g in groupby(zip(block[::2],block[1::2]))]
                reply = nes.request('sample',moves=moves,watch=[0x727,0x70a,0x736])
                report = reply['end']
                start += len(block)//2
                if not block or report['jammed'] or report['frame']!=start:
                    raise ValueError(f'incomplete playback at {start}')
                trace.extend(base64.b64decode(reply['samples'],validate=True))
            if report['image_crc']!=crc or len(trace)!=end*3:
                raise ValueError(f'{label} changed at frame {end}')
    for column,want in enumerate((WORLDS,AREAS)):
        values = trace[column::3]
        changes = [(i+1,x) for i,x in enumerate(values) if i==0 or x!=values[i-1]]
        if changes!=want:
            raise ValueError(f'column {column} changed at {changes}')
    expected = case['expected']
    if (trace[-1]!=99 or report['cycles']!=expected['cycles'] or
            report['memory_crc']!=expected['ram'] or start*2!=len(data)):
        raise ValueError('unexpected rescue state')
    print('PASS 3922M archive adaptation, 18 scenes, all world and area transitions, 99 lives, rescue',start)


if __name__=='__main__':
    main()
