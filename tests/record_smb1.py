"""Check every movement sample in TASVideos 1715M and 3728M, with optional FCEUmm."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs, single_member
from explore import Bloodnes
from ram_compare import core_hosts, trace, sample
from record_trace import compare
from speedrun import WATCH

# Local frame-major digests include the 450 neutral frames in the endpoint test.
DIGEST = {
    '1715.zip':'62bc800c124c661d52b16e6a4f4aa734934d375841b2b23f3e4f887b907433f3',
    '3728.zip':'93957ca0e8cf069e903e4e29d94ce8c615b1e2adf5a5ba15161665459f78686d',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--include',type=Path)
    parser.add_argument('--fceumm',type=Path)
    args = parser.parse_args()
    if args.fceumm and not args.include:
        parser.error('--fceumm requires --include')
    os.environ.update(BLOODNES_POWER_RAM='zero',BLOODNES_REGION='ntsc',
                      BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF',
                      BLOODNES_TAS_OPPOSITES='1')
    args.inputs.mkdir(exist_ok=True,parents=True)
    cases = {c['movie']:c for c in json.loads((ROOT/'tests/endings.json').read_text())}
    index = cartridges(args.roms)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        if args.fceumm:
            args.core = [args.fceumm]
            host, = core_hosts(args,folder,'ram_host.c')

        def check(name):
            case = cases[name]
            rom = index[case['cart_sha256']]
            pads = inputs(case,args.inputs,args.fetch)+bytes(2*case['tail'])
            with Bloodnes(rom) as nes:
                data = sample(nes,pads,WATCH)
            if sha256(data).hexdigest()!=DIGEST[name]:
                raise ValueError(f'{name} movement trace changed')
            # Mode 1, routine 8 is playable. Exclude the startup transient
            # before the player appears on frame 194.
            entries = {}
            width = len(WATCH)
            for i in range(194,len(data)//width):
                w,l,_,_,_,routine,_,mode = data[i*width:(i+1)*width]
                if mode==1 and routine==8:
                    entries.setdefault(f'{w+1}-{l+1}',i+1)
            expected = ([f'{w}-{l}' for w in range(1,9) for l in range(1,5)] if name=='3728.zip'
                        else '1-1 1-2 4-1 4-2 8-1 8-2 8-3 8-4'.split())
            if list(entries)!=expected:
                raise ValueError(f'{name} unexpected route {entries}')
            print('PASS',name,len(data)//width,'frames',entries,flush=True)
            if args.fceumm:
                # FCEUmm consumes the original neutral startup frame.
                full = inputs(dict(case,skip=0),args.inputs,False)+bytes(2*case['tail'])
                if full!=bytes(2)+pads:
                    raise ValueError('unexpected startup alignment')
                cart = folder/(name+'.nes')
                cart.write_bytes(single_member(rom,'.nes') if rom.suffix.lower()=='.zip' else rom.read_bytes())
                movie = folder/(name+'.bin')
                movie.write_bytes(full)
                memory = trace(host,cart,movie,len(full)//2,folder)
                print('REVIEW FCEUmm',name,compare(pads,data,memory[2048:],WATCH),flush=True)

        with ThreadPoolExecutor(2) as pool:
            list(pool.map(check,DIGEST))


if __name__=='__main__':
    main()
