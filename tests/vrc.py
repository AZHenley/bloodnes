"""Score the nine public board probes from perilsensitive/nes_test_roms."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts
from diagnostics import library
from protocol import Bloodnes

# The diagnostic identifies PCB wiring, then independently probes the chip
# features. Require both IRQ timings, even when the ASIC ID alone is correct.
# Fields are chip pins 3, 4, 21, ASIC, one-screen, PRG swap, both IRQs, PCB.
PINS={
    '21s1':(4,2), '21s2':(128,64), '22':(1,2),
    '23s1':(2,1), '23s2':(8,4), '23s3':(2,1),
    '25s1':(1,2), '25s2':(4,8), '25s3':(1,2),
}
DIGESTS={name:digest for digest,name in
         (r.split() for r in Path(__file__).with_name('vrctest.sha256').read_text().splitlines())}
SLOTS=list(range(0x80,0x89))


def expected(tag):
    vrc2=tag in ('22','23s3','25s3')
    return bytes([*PINS[tag],4 if tag=='22' else 1,8 if vrc2 else 9]+
                 [0 if vrc2 else 1]*4+[10+list(PINS).index(tag)])


EXPECTED={DIGESTS[f'vrctest{tag}.nes']:expected(tag) for tag in PINS}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir',type=Path,default=library()/'Hardware/vrctest')
    parser.add_argument('--core',type=Path,action='append',default=[])
    parser.add_argument('--include',type=Path)
    args=parser.parse_args()
    if args.core and not args.include:
        parser.error('--include required with --core')
    frames=120
    with TemporaryDirectory() as td:
        folder=Path(td).resolve()
        pads=folder/'idle.bin'
        pads.write_bytes(bytes(2*frames))
        hosts=list(core_hosts(args,folder))
        names=['Bloodnes']+[p.name for p in args.core]
        passed=[0]*len(names)
        for tag in PINS:
            rom=folder/f'vrctest{tag}.nes'
            data=(args.dir/rom.name).read_bytes()
            if sha256(data).hexdigest()!=DIGESTS[rom.name]:
                raise ValueError(f'Unexpected input {rom.name}')
            rom.write_bytes(data)
            with Bloodnes(rom) as nes:
                result=nes.run([dict(frames=frames)],watch=SLOTS)
                values=[bytes(result['watched']) if not result['jammed'] and result['frame']==frames else b'']
            for cmd,env in hosts:
                p=subprocess.run([*cmd,rom,pads,'--vrctest'],cwd=folder,env=env,text=True,
                                 capture_output=True,timeout=30,check=True)
                report=json.loads(p.stdout.splitlines()[-1])
                values.append(bytes.fromhex(report['results']) if report['frames']==frames else b'')
            for i,actual in enumerate(values):
                if actual==expected(tag):
                    passed[i]+=1
                else:
                    print(names[i],tag,actual.hex() or 'unavailable','expected',expected(tag).hex())
        for name,count in zip(names,passed):
            print(name,f'{count}/{len(PINS)} exact board reports')
        return int(passed[0]!=len(PINS))


if __name__=='__main__':
    raise SystemExit(main())
