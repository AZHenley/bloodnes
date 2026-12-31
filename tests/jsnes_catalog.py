# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.6.0", "pillow==13.0.0"]
# ///
"""Short NTSC run on the same catalog chips, controls and visual checks for both emulators."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from compare import ROOT, core_hosts
from compatibility import (MOVES, catalog, chip_image, inventory, mirrors,
                           ordered_entries, parts, read_cart)
from differential import Bloodnes, edges, reference
from jsnes_checks import host

SAMPLES = [180, 300, 360]
WINDOW = sorted({t+d for t in SAMPLES for d in range(-2,3)})


def image(key, labels, entries):
    digest, _, mapper = key
    kind, path, _ = ordered_entries(entries)[0]
    data = read_cart(path)
    if kind == 'overdump':
        data = chip_image(data, digest, mapper, labels)
    elif kind == 'mirrored':
        prg, chr_rom = parts(data)
        p, c = next((p,c) for p in mirrors(prg,16384) for c in mirrors(chr_rom,8192)
                    if sha1(p+c).hexdigest().upper()==digest)
        data = data[:4]+bytes([len(p)//16384,len(c)//8192])+data[6:16]+p+c
    # Old dumps sometimes contain copier text or use mapper 4 as a
    # stand-in for 206. Supply all four emulators the same catalog wiring.
    if data[7]&12 != 8 and any(data[12:16]):
        data = data[:7] + bytes(9) + data[16:]
    if (data[6]>>4 | data[7]&240) != mapper:
        if data[7]&12 == 8 or mapper>255:
            raise ValueError('Unexpected mapper in NES 2.0 image')
        data = data[:6]+bytes([(mapper&15)<<4 | data[6]&15, mapper&240])+data[8:]
    if sha1(b''.join(parts(data))).hexdigest().upper()!=digest:
        raise ValueError('Unverified cartridge')
    return data


def picture(pixels):
    return edges(pixels[8:-8,8:-8])


def check(js, rom, movie, refs, hosts):
    with Bloodnes(rom) as player:
        blood = {}
        for move in MOVES:
            state = player.request('run',moves=[move])
            if state['jammed']:
                break
            if state['frame'] in SAMPLES:
                with Image.open(BytesIO(player.image())) as png:
                    blood[state['frame']] = picture(np.asarray(png.convert('RGBA')).view(np.uint32).reshape(240,256))
    reply = js(rom, movie, capture=SAMPLES, directory=str(rom.parent))
    other = {}
    if 'error' not in reply:
        for t in SAMPLES:
            other[t] = picture(np.fromfile(rom.parent/f'{t}.bin',dtype=np.uint32).reshape(240,256))
    # Compare only non-solid patterns seen in BOTH independent cores within two frames.
    # Store the exact packed bits, so palette and pixel representation cannot affect equality.
    a, b = [reference(cmd, env, rom, refs, WINDOW, rom.parent, crop=8) for cmd,env in hosts]
    def patterns(table, t):
        return {np.packbits(table[i]).tobytes() for i in range(t-2,t+3) if table[i].any()}
    agreed = {t:patterns(a,t)&patterns(b,t) for t in SAMPLES}
    def result(images):
        return dict(complete=len(images)==len(SAMPLES),
                    matches=[t for t in images if np.packbits(images[t]).tobytes() in agreed[t]])
    return dict(eligible=[t for t in SAMPLES if agreed[t]],bloodnes=result(blood),
                jsnes=result(other),error=reply.get('error'))


def main(args):
    os.environ['BLOODNES_REGION']='ntsc'
    cases = catalog(args.catalog,False)
    index,_,_ = inventory(args.games, {k[0] for k in cases})
    keys = [k for k in sorted(cases) if k[1]=='ntsc' and index[k[0]]]
    if not keys:
        raise ValueError('No local NTSC cartridges')
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        hosts = list(core_hosts(args,root))
        movie, refs = root/'inputs.bin',root/'reference.bin'
        pads = b''.join(bytes([a,b])*n for n,a,b in MOVES)
        assert len(pads)==2*SAMPLES[-1]
        movie.write_bytes(pads)
        refs.write_bytes(b''.join(bytes([a,b,int(t in WINDOW)]) for t,(a,b) in
                         enumerate(zip(pads[::2]+bytes(2),pads[1::2]+bytes(2)),1)))
        def batch(chunk):
            results = []
            with host(args.package) as js:
                for key in chunk:
                    with TemporaryDirectory(dir=root) as td:
                        rom = Path(td)/'cart.nes'
                        rom.write_bytes(image(key,cases[key],index[key[0]]))
                        row = check(js,rom,movie,refs,hosts)
                        row.update(payload=key[0],mapper=key[2],title=cases[key][0]['name'])
                        results.append(row)
            return results
        with ThreadPoolExecutor(args.jobs) as pool:
            rows = [r for group in pool.map(batch,[keys[i::args.jobs] for i in range(args.jobs)]) for r in group]
    rows.sort(key=lambda r:(r['payload'],r['mapper']))
    args.output.write_text(json.dumps(rows,indent=2)+'\n')
    print(len(rows),'cases,',sum(len(r['eligible']) for r in rows),'eligible checkpoints')
    for which in ('bloodnes','jsnes'):
        print(which, sum(r[which]['complete'] for r in rows),'completed,',
              sum(len(r[which]['matches']) for r in rows),'exact matches')
    for row in rows:
        if row['error']:
            print(row['title'],row['mapper'],row['error'])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('package',type=Path)
    p.add_argument('games',type=Path)
    p.add_argument('--catalog',type=Path,default=ROOT/'.cache/licensed/nes.xml')
    p.add_argument('--include',type=Path,required=True)
    p.add_argument('--core',type=Path,action='append',required=True)
    p.add_argument('--jobs',type=int,default=6)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    if args.jobs<1 or len(set(args.core))!=2 or len(args.core)!=2:
        p.error('provide two distinct reference cores and positive --jobs')
    main(args)
