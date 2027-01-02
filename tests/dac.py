# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.6.0"]
# ///
"""Compare static mixer levels to the 2022 1 MHz RP2A03 test-mode capture."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
# Source and extraction instructions in RESUME.md. Offsets in 128-sample
# blocks were found from the first rollover of each 16-level staircase.
SWEEPS=[
    ('pulse',256,2444,'e530a46aec119ba6ec3a1f80badab6eb1a6f1e7a919661001f50d2bc7c89153d'),
    ('triangle/noise/DMC',32768,1100,'f0fa5b3624a8cf0167ca5bf2ddc2f17b072454e6a04d25422627be5bf5cd2a29'),
]


def levels():
    with TemporaryDirectory() as td:
        work=Path(td)
        (work/'src').mkdir()
        for path in (ROOT/'src').glob('*.blood'):
            if path.name not in ('main.blood','desktop.blood') and not path.name.endswith('_tests.blood'):
                shutil.copy(path,work/'src')
        shutil.copy(ROOT/'tests/dac_levels.blood',work/'src')
        (work/'package.blood').write_text('Package { name: "levels", src: "src" }\n')
        local=ROOT/'.blood/toolchain/blood'
        subprocess.run([local if local.exists() else 'blood','build','bloodnes.main','--release','-o','probe'],
                       cwd=work,check=True,
                       env={k:v for k,v in os.environ.items() if k!='BLOOD_DB'} | {'BLOOD_TOOLCHAIN':'0.0.25'})
        subprocess.run([work/'probe'],cwd=work,check=True)
        return np.fromfile(work/'levels.bin',dtype='<i2').astype(float)


def read_blocks(path,digest):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'Unexpected capture {path}')
    with zipfile.ZipFile(path) as z:
        # Each member contains a multiple of 128 float32 samples.
        # Reduce each independently to avoid loading 2 GiB at once.
        names=sorted((n for n in z.namelist() if n.startswith('analog-1-1-')),
                     key=lambda n:int(n.split('-')[-1]))
        return np.concatenate([np.frombuffer(z.read(n),dtype='<f4').reshape(-1,128).mean(axis=1)
                               for n in names])


def voltages(blocks,start,count):
    # About 16,640 samples per frame. The final plateau drifts by
    # nine blocks. Discard 24 and 26 blocks on each side of the step.
    return blocks[start:start+count*130].reshape(count,130)[:,24:104].mean(axis=1,dtype=float)


def normalized(x):
    if not np.isfinite(x).all() or np.ptp(x)==0:
        raise ValueError('Missing or invalid signal')
    return (x-x.min())/np.ptp(x)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pulse',type=Path)
    parser.add_argument('tnd',type=Path)
    args=parser.parse_args()
    output=levels()
    if len(output)!=sum(row[1] for row in SWEEPS):
        raise ValueError('Incomplete mixer sweep')
    ok=True
    for path,(name,count,start,digest) in zip([args.pulse,args.tnd],SWEEPS):
        measured=voltages(read_blocks(path,digest),start,count)
        delta=normalized(output[:count])-normalized(measured)
        output=output[count:]
        rms=np.sqrt(np.mean(delta**2))
        worst=np.max(abs(delta))
        print(f'{name} {count} levels, normalized RMS error {rms:.4%}, peak {worst:.4%}')
        # Regression limits for these two recordings only.
        ok &= rms<0.008 and worst<0.02
    return 0 if ok else 1


if __name__=='__main__':
    raise SystemExit(main())
