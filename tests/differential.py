# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.6.0", "pillow==13.0.0"]
# ///
"""Replay agent movies against Libretro. Rank structural disagreements for review."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Timer
import zipfile

import numpy as np
from PIL import Image

from compare import core_hosts
from explore import Bloodnes, EXE


def edges(a):
    # Equality of adjacent colors survives a one-to-one palette change.
    return np.concatenate(((a[:,1:]!=a[:,:-1]).ravel(), (a[1:]!=a[:-1]).ravel()))


def compare(a,b):
    diff=int(np.count_nonzero(a!=b))
    union=int(np.count_nonzero(a|b))
    return dict(different=diff,union=union,error=diff/union if union else None)


def best(a,candidates):
    choices=[]
    for offset,b in candidates.items():
        score=compare(a,b)
        score['offset']=offset
        choices.append(score)
    def rank(x):
        # Two solid screens are inconclusive, even if both are black.
        return (x['error'] if x['error'] is not None else 1,abs(x['offset']))
    return min(choices,key=rank)


def label(score):
    if score['error'] is None:
        return 'solid'
    return 'exact' if score['different']==0 else 'different'


def review(sample):
    return (sample['between']['error']==0 and
            all((score['error'] or 0)>0.15 for score in sample['cores']))


def reference(host,env,rom,pads,frames,root,crop=0,timeout=45):
    with TemporaryDirectory(dir=root) as work:
        p=subprocess.run([*host,'--capture',rom,pads],cwd=work,env=env,
                         capture_output=True,text=True,timeout=timeout,check=True)
        report=json.loads(p.stdout.splitlines()[-1])
        if report['frames']!=pads.stat().st_size//3 or report['polls']<report['frames']:
            raise ValueError('incomplete movie')
        result={}
        with (Path(work)/'screens.bin').open('rb') as file:
            for frame in frames:
                width=int.from_bytes(file.read(1),'little')
                if width not in (2,4):
                    raise ValueError('bad capture')
                pixels=np.fromfile(file,dtype=f'u{width}',count=256*240).reshape(240,256)
                if crop:
                    pixels=pixels[crop:-crop, crop:-crop]
                result[frame]=edges(pixels)
            if file.read(1):
                raise ValueError('extra capture')
        return result


def scan_steps(steps,first,last):
    """Split at requested frames without shifting inputs or dropping the trailing window."""
    if not 1<=first<=last or last-first>=120:
        raise ValueError('scan expects 1 to 120 consecutive frames starting at frame 1 or later')
    split=[]
    targets=set()
    elapsed=0
    boundary=first
    for step in steps:
        moves=[]
        for count,*pads in step['moves']:
            if not 1<=count<=3600:
                raise ValueError('invalid movie')
            while boundary<=last and elapsed+count>=boundary:
                take=boundary-elapsed
                moves.append([take,*pads])
                targets.add(len(split))
                split.append(dict(moves=moves))
                moves=[]
                count-=take
                elapsed=boundary
                boundary+=1
            if count:
                moves.append([count,*pads])
                elapsed+=count
        if moves:
            split.append(dict(moves=moves))
    if elapsed<last:
        raise ValueError('scan extends beyond movie')
    return split,targets


def exercise(path,record,hosts,exe,window,check_phase=False,chip=None,mat=False,every_step=False,scan=None):
    steps=record['steps']
    if any(len(m)!=(4 if mat else 3) for s in steps for m in s['moves']):
        return dict(status='ACCESSORY')
    if not steps or (every_step and len(steps)>120):
        raise ValueError('expected a nonempty movie with at most 120 steps for dense sampling')
    targets=range(len(steps)) if every_step else {0,len(steps)//2,len(steps)-1}
    if scan:
        steps,targets=scan_steps(steps,*scan)
    inputs=bytearray()
    images={}
    with Bloodnes(path,executable=exe) as nes:
        watchdog=Timer(45,nes.proc.kill)
        watchdog.start()
        try:
            for index,step in enumerate(steps):
                moves=step['moves']
                for n,a,b,*extra in moves:
                    if not 1<=n<=3600:
                        raise ValueError('invalid movie')
                    if mat:
                        if b or not 0<=extra[0]<4096:
                            raise ValueError('invalid mat input')
                        b=extra[0] & 255
                    inputs+=bytes([a,b,(extra[0]>>8)<<1 if mat else 0])*n
                state=nes.request('run',moves=moves)
                if state['jammed']:
                    return dict(status='HALT',frame=state['frame'])
                if state['frame']!=len(inputs)//3:
                    raise ValueError('incomplete run')
                if index in targets:
                    with Image.open(BytesIO(nes.image())) as pic:
                        rgb=np.asarray(pic.convert('RGBA')).view(np.uint32).reshape(240,256)
                        images[state['frame']]=edges(rgb)
        finally:
            watchdog.cancel()
    inputs+=bytes(3*window)
    frames=sorted({i for f in images for i in range(max(1,f-window),f+window+1)})
    for f in frames:
        inputs[f*3-1]|=1
    with TemporaryDirectory() as td:
        folder=Path(td).resolve()
        rom=folder/'cart.nes'
        if chip:
            from compatibility import chip_image, read_cart
            rom.write_bytes(chip_image(read_cart(path),chip['payload'],chip['mapper'],chip['labels']))
        elif zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as z:
                entry=z.infolist()[0]
                if entry.file_size>8388608:
                    raise ValueError('large cartridge')
                rom.write_bytes(z.read(entry))
        else:
            rom.write_bytes(path.read_bytes())
        pads=folder/'movie.bin'
        pads.write_bytes(inputs)
        refs=[reference(cmd,env,rom,pads,frames,folder) for cmd,env in hosts]
        samples=[]
        for f,image in images.items():
            scores=[best(image,{i-f:r[i] for i in frames if abs(i-f)<=window}) for r in refs]
            sample=dict(frame=f,cores=scores)
            if len(refs)==2:
                sample['between']=best(refs[0][f],{i-f:refs[1][i] for i in frames if abs(i-f)<=window})
            samples.append(sample)
        if check_phase and len(hosts)==2 and any(map(review,samples)):
            # Shift only the controller columns and keep the original
            # scores intact. Only disputed frames need the second run.
            shifted=bytearray(inputs)
            for i in (0,1):
                shifted[i::3]=inputs[i+3::3]+bytes(1)
            if mat:
                for i in range(2,len(shifted),3):
                    shifted[i]=(inputs[i]&1) | (inputs[i+3]&30 if i+3<len(inputs) else 0)
            pads.write_bytes(shifted)
            earlier=[reference(cmd,env,rom,pads,frames,folder) for cmd,env in hosts]
            for sample in samples:
                if review(sample):
                    f=sample['frame']
                    sample['one_frame_earlier']=[best(images[f],{i-f:r[i] for i in frames if abs(i-f)<=window})
                                                 for r in earlier]
    return dict(status='COMPARED',mapper=state['mapper'],samples=samples)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('movies',type=Path)
    parser.add_argument('--include',type=Path,required=True)
    parser.add_argument('--core',type=Path,action='append',required=True)
    parser.add_argument('--exe',type=Path,default=EXE)
    parser.add_argument('--jobs',type=int,default=6)
    parser.add_argument('--window',type=int,choices=range(6),default=2)
    special=parser.add_mutually_exclusive_group()
    special.add_argument('--power-pad',action='store_true',help='only Power Pad movies on cores with tested mat mappings')
    special.add_argument('--alternate-boards',action='store_true',help='compare the additional board in a verified catalog case')
    special.add_argument('--verify-overdumps',action='store_true',
                        help='supplemental comparison of raw Bloodnes input with exact catalog chips on the reference cores')
    parser.add_argument('--cases',type=Path,help='restrict movies to replayed cartridges in a compatibility JSON report')
    parser.add_argument('--check-input-phase',action='store_true',help='also try inputs one frame earlier on two reference cores')
    sampling=parser.add_mutually_exclusive_group()
    sampling.add_argument('--scan',type=int,nargs=2,metavar=('FIRST','LAST'),
                          help='compare every frame in an inclusive range of up to 120 frames')
    sampling.add_argument('--every-step',action='store_true',help='compare every step of a short movie (up to 120 steps)')
    parser.add_argument('--pal',action='store_true',help='request PAL timing on all cores and verify their reported region')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if len(args.core)>2 or args.jobs<1:
        parser.error('use one or two cores and positive jobs')
    if args.check_input_phase and len(args.core)!=2:
        parser.error('input phase checks require two reference cores')
    timing='pal' if args.pal else 'ntsc'
    os.environ['BLOODNES_REGION']=timing
    build=sha256(args.exe.read_bytes()).hexdigest()
    host=sha256(Path(__file__).with_name('core_host.c').read_bytes()).hexdigest()
    cores=[sha256(core.read_bytes()).hexdigest() for core in args.core]
    records=[json.loads(line) for line in args.movies.read_text().splitlines()]
    if args.scan:
        first,last=args.scan
        if not 1<=first<=last or last-first>=120:
            parser.error('select 1 to 120 frames starting at frame 1 or later')
    chips={}
    if args.power_pad:
        records=[r for r in records if all(len(m)==4 for s in r['steps'] for m in s['moves'])]
    alternates={}
    if (args.verify_overdumps or args.alternate_boards) and not args.cases:
        parser.error('a same-build --cases report is required')
    if args.cases:
        report=json.loads(args.cases.read_text())
        if args.verify_overdumps or args.alternate_boards:
            if report['build']!=build:
                parser.error('different executable in --cases report')
            if args.alternate_boards:
                alternates={r['archive']:r for r in report['cases'] if r.get('alternate_header')
                            and r['region']==timing and r['status']=='replayed'}
            else:
                chips={r['archive']:r for r in report['cases'] if r['status']=='replayed' and
                   r['region']==timing and r['match']=='overdump' and not r.get('alternate_header')}
        include={r['archive'] for r in report['cases']
                 if r['region']==timing and r['status']=='replayed' and not r.get('alternate_header')}
        if args.verify_overdumps or args.alternate_boards:
            include=set(chips) | set(alternates)
        records=[r for r in records if r['sha256'] in include]
    files={sha256(f.read_bytes()).hexdigest():f for f in args.folder.rglob('*')
           if f.is_file() and f.suffix.lower() in ('.nes','.zip')}
    if not records or any(r['sha256'] not in files for r in records):
        parser.error('missing movie or cartridge')
    if args.scan and any(sum(m[0] for s in r['steps'] for m in s['moves'])<last for r in records):
        parser.error('scan extends beyond a selected movie')
    with TemporaryDirectory() as td:
        hosts=list(core_hosts(args,Path(td).resolve()))
        if args.pal:
            for command,_ in hosts:
                command.append('--pal')
        if args.power_pad:
            for command,_ in hosts:
                command.insert(1,'--power-pad')
        def check(record):
            key=record['sha256']
            try:
                path=files[key]
                if key in alternates:
                    from compatibility import read_cart, alternate_image
                    alt=alternates[key]
                    image=alternate_image(read_cart(path),alt['payload'],alt['mapper'])
                    path=Path(td)/f"{key}.nes"
                    path.write_bytes(image)
                row=exercise(path,record,hosts,args.exe,args.window,args.check_input_phase,chips.get(key),args.power_pad,args.every_step,args.scan)
                if key in chips:
                    row['chip_payload']=chips[key]['payload']
            except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,zipfile.BadZipFile) as exc:
                row=dict(status='ERROR',reason=type(exc).__name__,code=getattr(exc,'returncode',None))
            if key in alternates:
                row['alternate_mapper']=alternates[key]['mapper']
            if args.power_pad:
                row['power_pad']=True
            if args.scan:
                row['scan']=args.scan
            actions=[s['moves'] for s in record['steps']]
            movie=sha256(json.dumps(actions,separators=(',',':')).encode()).hexdigest()
            return dict(sha256=key,region=timing,build=build,host=host,cores=cores,window=args.window,movie=movie,**row)
        counts=Counter()
        with args.output.open('x') as out,ThreadPoolExecutor(args.jobs) as pool:
            for row in pool.map(check,records):
                print(json.dumps(row,separators=(',',':')),file=out,flush=True)
                counts[row['status']]+=1
                for sample in row.get('samples',[]):
                    for i,score in enumerate(sample['cores']):
                        counts[f'core{i+1} '+label(score)]+=1
                    if 'between' in sample:
                        counts['references '+label(sample['between'])]+=1
                        if review(sample):
                            print('REVIEW',row['sha256'],sample['frame'])
                            counts['review samples']+=1
                            if sample.get('one_frame_earlier') and all(x['error']==0 for x in sample['one_frame_earlier']):
                                counts['review samples matching earlier input']+=1
        print(dict(counts))
        return int(bool(counts['ERROR'] or counts['HALT']))


if __name__=='__main__':
    raise SystemExit(main())
