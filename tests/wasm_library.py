"""Run identical input through the native and WebAssembly builds on every local cartridge."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import ROOT
from compatibility import MOVES

NATIVE = ROOT/'bin/bloodnes'
WASM = ROOT/'tests/wasm.mjs'


def check(path, pads):
    with TemporaryDirectory() as td:
        reports = []
        for exe in (NATIVE, WASM):
            image = Path(td)/'frame.png'
            proc = subprocess.run([exe,'run',path,str(len(pads.read_bytes())//2),image,pads],
                                  capture_output=True,timeout=90)
            if proc.returncode:
                message = proc.stderr.decode(errors='replace')
                rejected = any(s in message for s in ('invalid header, unsupported mapper or truncated data',
                    'invalid or unsupported ZIP','Error: Unsupported or invalid cartridge'))
                reports.append('rejected' if rejected else message[:300])
            else:
                reply = json.loads(proc.stdout)
                report = {k:reply[k] for k in ('frames','cycles','pc','halt','video','ram','result')}
                reports.append((report, image.read_bytes()))
                image.unlink()
    if reports == ['rejected','rejected']:
        return 'both rejected'
    if not isinstance(reports[0],tuple) or reports[0]!=reports[1]:
        print('DIFF',path.name,[r[0] if isinstance(r,tuple) else r for r in reports],flush=True)
        return 'different'
    return 'matched halt' if reports[0][0]['halt'] else 'matched'


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--jobs',type=int,default=8)
    args=p.parse_args()
    files=sorted(path for path in args.root.rglob('*') if path.is_file() and path.suffix.lower() in ('.nes','.zip'))
    if not files:
        p.error('no cartridge files found')
    with TemporaryDirectory() as td, ThreadPoolExecutor(args.jobs) as pool:
        pads=Path(td)/'pads.bin'
        pads.write_bytes(b''.join(bytes([a,b])*n for n,a,b in MOVES))
        tally=Counter()
        for path,status in zip(files,pool.map(lambda path:check(path,pads),files)):
            tally[status]+=1
            if status!='matched':
                print(status,path.relative_to(args.root),flush=True)
            if sum(tally.values())%100==0:
                print(sum(tally.values()),'of',len(files),flush=True)
        print(len(files),dict(tally))
    raise SystemExit(int(bool(tally['different'])))
