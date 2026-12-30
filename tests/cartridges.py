"""Read-only local cartridge smoke test. Never writes saves or prints filenames."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def exercise(path):
    key=sha256(path.read_bytes()).hexdigest()
    query=[dict(op='run',moves=[[args.frames,0,0]])]
    if args.start:
        query.append(dict(op='run',moves=[[2,8,0],[args.frames,0,0]]))
    try:
        proc=subprocess.run([args.exe,'serve',path],text=True,capture_output=True,
                            input=''.join(json.dumps(q)+'\n' for q in query),timeout=30)
        if proc.returncode:
            status='REJECT' if proc.stderr.strip().startswith(('invalid header','invalid or unsupported ZIP')) else 'ERROR'
            return key,dict(status=status,exit=proc.returncode)
        snapshots=[json.loads(s) for s in proc.stdout.splitlines()]
        last=snapshots[-1]
        halted=last['jammed']
        if len(snapshots)!=len(query) or (not halted and last['frame']!=args.frames*len(query)+2*int(args.start)):
            return key,dict(status='ERROR')
        return key,dict(status='HALT' if halted else 'RAN',mapper=last['mapper'],
                        frames=last['frame'],video=[s['image_crc'] for s in snapshots],
                        memory=last['memory_crc'],pc=last['pc'])
    except (subprocess.TimeoutExpired,ValueError,IndexError,KeyError):
        return key,dict(status='ERROR')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--frames',type=int,default=180)
    parser.add_argument('--start',action='store_true',help='press Start for two frames and run a second interval')
    parser.add_argument('--exe',type=Path,default=Path('bin/bloodnes'))
    parser.add_argument('--jobs',type=int,default=6)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--compare',type=Path)
    parser.add_argument('--exact',action='store_true',help='fail if any recorded results differ')
    args=parser.parse_args()
    if not 1<=args.frames<=3598: parser.error('frames must be 1 to 3598')
    files=sorted(f for f in args.folder.rglob('*') if f.suffix.lower() in {'.nes','.zip'} and f.is_file())
    if not files: parser.error('no cartridges found')
    options=dict(frames=args.frames,start=args.start)
    old=json.loads(args.compare.read_text()) if args.compare else {}
    if args.exact and not old: parser.error('--exact requires --compare')
    if old and old['options']!=options: parser.error('input sequence differs from baseline')
    with ThreadPoolExecutor(args.jobs) as pool:
        results=dict(pool.map(exercise,files))
    print(len(files),'files,',len(results),'unique',dict(Counter(r['status'] for r in results.values())))
    print('RAN means completed the frame budget only. Halts by mapper',
          dict(Counter(r['mapper'] for r in results.values() if r['status']=='HALT')))
    bad=any(r['status']=='ERROR' for r in results.values())
    if old:
        before=old['results']
        changes=Counter()
        for key in before.keys()|results.keys():
            a=before.get(key,{}).get('status','ABSENT')
            b=results.get(key,{}).get('status','ABSENT')
            if a!=b:
                changes[a+' -> '+b]+=1
                if a=='RAN' or b=='ABSENT': bad=True
        print('Changes',dict(changes))
        if args.exact:
            diff=sum(before.get(k)!=results.get(k) for k in before.keys()|results.keys())
            print(diff,'different reports')
            bad |= diff!=0
    if args.output: args.output.write_text(json.dumps(dict(options=options,results=results),indent=2)+'\n')
    raise SystemExit(int(bad))
