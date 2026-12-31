"""Compare per-frame and per-latch Super Mario Bros. 3 input from the front-loader archive."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import groupby
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs

RAW = dict(movie='Super_Mario_Bros_3_Warps.r08',
           input_sha256='69719eeb9f381cd0e1bf66c29a556ec62a97a10824a633aede5c23366295f4f6')
# Local regression values. Neither fingerprint is the hardware recording.
TRACES = {
    'two pads': (145774,'b0d98e748d7d9f53a00e2ec8853e543493786849d7a955919732354c995fa062'),
    'unplugged': (145101,'5948c2bf4482095389b04aa7fac2dcef732d1073e143511acf973be973012729'),
}


def analyze(data, raw):
    def pairs(stream):
        return list(zip(stream[::2],stream[1::2]))
    left, right = pairs(data), pairs(raw)
    first = next((i for i,(a,b) in enumerate(zip(left,right),1) if a!=b),None)
    if first is None and len(left)!=len(right):
        first = min(len(left),len(right))+1
    return dict(first_difference=first,recorded_polls=len(left),archive_polls=len(right),
                same_button_order=[k for k,_ in groupby(left)]==[k for k,_ in groupby(right)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch',action='store_true',help='fetch missing controller files')
    parser.add_argument('--require-archive',action='store_true',help='fail unless the unmodified R08 reaches the reviewed endpoint')
    args = parser.parse_args()
    case = next(c for c in json.loads((ROOT/'tests/endings.json').read_text()) if c['game']=='Super Mario Bros. 3')
    rom = cartridges(args.roms).get(case['cart_sha256'])
    if not rom:
        parser.error('missing local Super Mario Bros. 3 cartridge')
    args.inputs.mkdir(exist_ok=True,parents=True)
    frames = inputs(case,args.inputs,args.fetch)
    raw = inputs(RAW,args.inputs,args.fetch)
    env = dict(os.environ,BLOODNES_POWER_RAM=case['power_ram'],BLOODNES_REGION='ntsc',
               BLOODNES_LXA='FF',BLOODNES_POWER_PALETTE='measured')
    expected = case['expected']
    def check(mode):
        flags = ['--unplugged'] if mode=='unplugged' else []
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path,polls,screen = [folder/name for name in ('frames.bin','polls.bin','last.png')]
            path.write_bytes(frames)
            def run(op,*params):
                return json.loads(subprocess.check_output([ROOT/'bin/bloodnes',op,rom,*params,*flags],
                                                          env=env,timeout=180))
            capture = run('latches',path,polls)
            data = polls.read_bytes()
            if (capture['polls'],sha256(data).hexdigest())!=TRACES[mode]:
                raise ValueError(f'{mode} latch trace changed')
            def replay():
                return run('replay',polls,str(len(frames)//2),str(case['tail']),screen)
            def reached(result):
                return (result['complete'] and not result['halt'] and
                        all(result[k]==expected[k] for k in ('frames','video','ram')))
            result = replay()
            if not reached(result) or any(result[k]!=capture[k] for k in ('polls','input_frame','last_cycle')):
                raise ValueError(f'{mode} recorded playback diverged')
            polls.write_bytes(raw)
            archive = replay()
            return dict(mode=mode,**analyze(data,raw),recorded_ending=True,
                        archive_ending=reached(archive),archive_final_input=archive['input_frame'])
    with ThreadPoolExecutor(2) as pool:
        reports = list(pool.map(check,TRACES))
    for report in reports:
        print(json.dumps(report))
    synced = any(report['archive_ending'] for report in reports)
    if not synced:
        print('REVIEW archived R08 did not reproduce the fixed-frame ending in either configuration')
    return int(args.require_archive and not synced)


if __name__=='__main__':
    raise SystemExit(main())
