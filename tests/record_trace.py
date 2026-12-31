"""Compare every frame of published controller paths with a local reference core."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs, single_member
from explore import Bloodnes
from ram_compare import core_hosts, trace, sample
import record_smb2
import record_zelda

# Level, mode, room, Link X/Y, pieces, rescue, health and inventory.
ZELDA = [0x10,0x12,0xeb,0x67,0x84,0x671,0x672,0x66f,0x670,0x66b,0x66c]


def compare(data, actual, memory, watch):
    count = len(data)//2
    width = len(watch)
    if len(actual)!=count*width or len(memory)!=count*2048:
        raise ValueError('trace length mismatch')
    rows = bytearray(len(actual))
    for i,a in enumerate(watch):
        rows[i::width] = memory[a::2048]
    def mismatch(i):
        pos = width*i
        return rows[pos:pos+width]!=actual[pos:pos+width]
    different = [i for i in range(count) if mismatch(i)]
    # Preserve power-on differences in the count. Also isolate differences
    # after initialization, without shifting either trace in time.
    after = next((i for i in different if i>=120),None)
    details = {}
    if after is not None:
        for j,a in enumerate(watch):
            i = after*width+j
            if actual[i]!=rows[i]:
                details[f'${a:04X}'] = [actual[i],rows[i]]
    return dict(frames=count,identical=count-len(different),
                first_difference=different[0]+1 if different else None,
                first_after_120=after+1 if after is not None else None,
                bytes_at_first_after_120=details,
                opposite_frames=sum(any((x&48)==48 or (x&192)==192 for x in pair)
                                    for pair in zip(data[::2],data[1::2])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--include',type=Path,required=True)
    parser.add_argument('--core',type=Path,action='append',required=True)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--jobs',type=int,default=3)
    parser.add_argument('--strict',action='store_true')
    args = parser.parse_args()
    args.inputs.mkdir(parents=True,exist_ok=True)
    index = cartridges(args.roms)
    os.environ.update(BLOODNES_POWER_RAM='zero',BLOODNES_REGION='ntsc',
                      BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF',
                      BLOODNES_TAS_OPPOSITES='1')
    cases = []
    for movie,(checksum,_) in record_zelda.ROUTES.items():
        data = inputs(dict(movie=movie,input_sha256=checksum),args.inputs,args.fetch)
        cases.append((movie,index[record_zelda.CART],data,ZELDA))
    for number in record_smb2.MOVIES:
        data = record_smb2.movie(number,args.inputs,args.fetch)
        cases.append((f'{number}.zip',index[record_smb2.PRG1],data,record_smb2.WATCH))

    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        hosts = list(core_hosts(args,folder,'ram_host.c'))

        def check(case):
            name,rom,data,watch = case
            path = folder/(name+'.bin')
            path.write_bytes(data)
            cart = folder/(name+'.nes')
            cart.write_bytes(single_member(rom,'.nes') if rom.suffix.lower()=='.zip' else rom.read_bytes())
            with Bloodnes(rom) as nes:
                actual = sample(nes,data,watch)
            matched = True
            for core,host in zip(args.core,hosts):
                memory = trace(host,cart,path,len(data)//2,folder)
                result = compare(data,actual,memory,watch)
                print(json.dumps(dict(movie=name,core=core.name,**result)),flush=True)
                matched &= result['identical']==result['frames']
                del memory
            return matched

        with ThreadPoolExecutor(args.jobs) as pool:
            results = list(pool.map(check,cases))
    return int(args.strict and not all(results))


if __name__=='__main__':
    raise SystemExit(main())
