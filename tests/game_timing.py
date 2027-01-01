"""Replay the pinned games and extra local cartridges against single-dot stepping."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts
from compatibility import read_cart
from gameplay import SCRIPTS, controls
from speed_suite import games, resolve
from timing_fuzz import build


def hashes(path, count):
    return struct.unpack(f'<{count}Q', path.read_bytes())


def boundaries(actual, references, window):
    totals=Counter()
    unresolved=[]
    for i,value in enumerate(actual):
        if value==0:
            totals['solid']+=1
        elif any(value==ref[i] for ref in references):
            totals['same_frame']+=1
        elif any(value in ref[max(0,i-window):i+window+1] for ref in references):
            totals['nearby']+=1
        else:
            totals['unmatched']+=1
            unresolved.append(i+1)
    return dict(totals),unresolved


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--extra',action='append',type=Path,default=[])
    parser.add_argument('--jobs',type=int,default=6)
    parser.add_argument('--frames',type=int,default=1500)
    parser.add_argument('--include',type=Path)
    parser.add_argument('--core',type=Path,action='append',default=[])
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.core and not args.include:
        parser.error('--core needs --include with the libretro headers')
    if not 1<=args.jobs<=32 or not 1<=args.frames<=10000:
        parser.error('expected 1–32 jobs and 1–10000 frames')
    cases=[(row['game'],path,int(row['script'])) for row,path in zip(games(),resolve(args.folder))]
    cases.extend((path.stem,path,0) for path in args.extra)
    with TemporaryDirectory() as tmp:
        folder=Path(tmp).resolve()
        runner=build(folder)
        hosts=list(core_hosts(args,folder,'edge_host.c'))

        def check(case):
            name,path,script=case
            report=dict(game=name,script=script)
            with TemporaryDirectory(dir=folder) as work:
                rom=Path(work)/'game.nes'
                rom.write_bytes(read_cart(path))
                pad=rom.with_suffix('.nes.pads')
                pad.write_bytes(controls(SCRIPTS[script],args.frames))
                r=subprocess.run([runner,str(args.frames),rom],capture_output=True,text=True,
                                 timeout=30+args.frames,cwd=work)
                report['timing']=r.returncode==0
                if r.returncode:
                    print('FAIL',name,r.stderr.replace(str(rom),'').strip(),flush=True)
                    return report
                if hosts:
                    actual=hashes(rom.with_suffix('.nes.edges'),args.frames)
                    refs=[]
                    for cmd,env in hosts:
                        with TemporaryDirectory(dir=work) as sub:
                            subprocess.run([*cmd,'--native-video',rom,pad],cwd=sub,env=env,
                                           capture_output=True,check=True,timeout=120)
                            refs.append(hashes(Path(sub)/'reference.bin',args.frames))
                    report['counts'],report['unmatched']=boundaries(actual,refs,2)
                    report['cores']=[boundaries(actual,[ref],2)[0] for ref in refs]
                print('PASS timing',name,report.get('counts',''),flush=True)
                return report

        with ThreadPoolExecutor(args.jobs) as pool:
            results=list(pool.map(check,cases))
    passed=sum(x['timing'] for x in results)
    print(f'{passed}/{len(cases)} games passed {args.frames} frames each')
    if hosts:
        print('Video comparison',sum((Counter(x.get('counts',{})) for x in results),Counter()))
    if args.output:
        args.output.write_text(json.dumps(dict(frames=args.frames,cores=[p.name for p in args.core],
                                               games=results),indent=2)+'\n')
    return int(passed!=len(cases))


if __name__=='__main__':
    raise SystemExit(main())
