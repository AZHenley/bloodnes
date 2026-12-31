"""Score split AccuracyCoin tests and smoke-test other catalogued diagnostics.

The pinned Diagnostics directory has a separate runner (diagnostics.py).
Compare two runs with --compare PATH to fail on lost passes or new errors.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
from diagnostics import library
import controller_probes
import vrc


def check(row,frames):
    rom = args.root / row['path']
    if not rom.resolve().is_relative_to(args.root.resolve()):
        raise ValueError('catalog path escapes root')
    if hashlib.sha256(rom.read_bytes()).hexdigest() != row['sha256']:
        raise ValueError('checksum mismatch')
    probe=controller_probes.PROBES.get(row['sha256'])
    if probe:
        return controller_probes.probe(rom,probe,frames)
    address = row['result_address']
    expected=vrc.EXPECTED.get(row['sha256'])
    # The TetaNES copies of the ten blargg PAL APU tests have old
    # regionless iNES headers and report results on-screen.
    if row['path'].startswith('TetaNES/apu/pal_'):
        commands=[dict(op='run',moves=[[frames,0,0]]),dict(op='nametables')]
        reply=subprocess.check_output(['bin/bloodnes','serve',rom],text=True,timeout=30,
            input=''.join(json.dumps(c)+'\n' for c in commands),env=dict(os.environ,BLOODNES_REGION='pal'))
        state,tiles=map(json.loads,reply.splitlines())
        if state['jammed']:
            return 'HALT',state['pc']
        picture=bytes(tiles[:960]).upper()
        if b'FAILED' in picture:
            return 'FAIL','PAL APU'
        return ('PASS' if b'PASSED' in picture else 'PENDING'),'PAL APU'
    if address or expected:
        query = dict(op='run', moves=[[frames,0,0]], watch=vrc.SLOTS if expected else [int(address)])
        command = ['bin/bloodnes','serve',rom]
        stdin = json.dumps(query)+'\n'
    else:
        command = ['bin/bloodnes','test',rom,str(frames)]
        stdin = None
    proc = subprocess.run(command,input=stdin,capture_output=True,text=True,timeout=30)
    if proc.returncode:
        if proc.stderr.strip()=='invalid header, unsupported mapper or truncated data':
            return 'REJECT',row['mapper']
        raise RuntimeError((proc.returncode,proc.stderr[:120]))
    data = json.loads(proc.stdout)
    if data.get('jammed',data.get('halt')):
        return 'HALT',data['pc']
    if expected:
        actual=bytes(data['watched'])
        return ('PASS' if actual==expected else 'FAIL'),actual.hex()
    if address:
        code = data['watched'][0]
        return ['PENDING','PASS','FAIL','PENDING'][code&3],code
    if data['result'] < 128:
        return ('PASS' if data['result']==0 else 'FAIL'),data['result']
    if data['result'] in (128,129):
        return 'PENDING',data['result']
    return 'RAN',data['video']


def evaluate(row):
    try:
        result,value = check(row,args.frames)
        if result=='PENDING' and args.retry_frames>args.frames:
            result,value = check(row,args.retry_frames)
    except (OSError,ValueError,KeyError,RuntimeError,subprocess.SubprocessError) as exc:
        result,value = 'ERROR',str(exc)
    return row['path'],dict(status=result,value=value,sha256=row['sha256'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=library())
    parser.add_argument('--jobs',type=int,default=6)
    parser.add_argument('--frames',type=int,default=300)
    parser.add_argument('--retry-frames',type=int,default=0,
                        help='rerun only unfinished scored tests from power-on with this larger frame budget')
    parser.add_argument('--singles',action='store_true')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--compare',type=Path)
    args=parser.parse_args()
    if not 1<=args.frames<=3600 or not 0<=args.retry_frames<=3600:
        parser.error('frame budgets must be 1 to 3600 (0 disables retries)')
    old=json.loads(args.compare.read_text()) if args.compare else {}
    with (args.root/'CATALOG.tsv').open() as stream:
        rows=[r for r in csv.DictReader(stream,delimiter='\t')
              if not r['path'].startswith('Diagnostics/') and (r['result_address'] or not args.singles)]
    if not rows or len(set(r['sha256'] for r in rows))!=len(rows):
        parser.error('empty or duplicate catalog entries')
    with ThreadPoolExecutor(args.jobs) as pool:
        results=dict(pool.map(evaluate,rows))
    bad=False
    for name in sorted(results.keys()|old.keys()):
        entry=results.get(name,{})
        status=entry.get('status','MISSING')
        previous=old.get(name,{})
        before=previous.get('status')
        if before and previous['sha256']!=entry.get('sha256'):
            bad=True
            print('CHANGED INPUT',name)
        if not old or status!=before:
            print(before+' ->' if before else '',status,name,entry.get('value',''))
        scored=entry.get('value')=='PAL APU' or entry.get('sha256') in controller_probes.PROBES
        if ((scored and status!='PASS') or status in ('ERROR','HALT') or
                (before=='PASS' and status!='PASS') or (before=='RAN' and status=='REJECT')):
            bad=True
    if args.output:
        args.output.write_text(json.dumps(results,indent=2,sort_keys=True)+'\n')
    for split in (True,False):
        counts=Counter(results[r['path']]['status'] for r in rows if bool(r['result_address'])==split)
        if counts: print('AccuracyCoin singles' if split else 'Other diagnostics',dict(counts))
    raise SystemExit(int(bad))
