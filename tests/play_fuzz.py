"""Seeded, stateful tests of equivalence between valid gameplay operations."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from threading import Timer

from compatibility import Bloodnes, EXE, alternate_image, read_cart


def segment(rng):
    n=rng.choice([1,1,2,3,5,8])
    def pad():
        return rng.choice([0,8,1,129,rng.randrange(256)])
    a=pad()
    device=rng.randrange(8)
    if device==0:
        return [n,a,'paddle',rng.choice([0,144,160,rng.randrange(161)]),rng.randrange(2)]
    if device==1:
        return [n,a,0,rng.randrange(4096)]
    if device==2:
        return [n,a,pad(),pad(),pad()]
    if device==3:
        return [n,a,0,rng.randrange(256),rng.choice([0,239,240,rng.randrange(241)]),rng.randrange(2)]
    return [n,a,pad()]


def equivalent(a,b,what):
    if a!=b:
        if isinstance(a,bytes):
            at=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
            raise AssertionError(f'{what} at byte {at}, lengths {len(a)}, {len(b)}')
        raise AssertionError(what)


def exercise(nes,seed,rounds,result):
    rng=random.Random(seed)
    call=nes.request
    start=rng.randrange(60,301)
    call('run',moves=[[start,0,0],[2,8,0],[rng.randrange(1,61),0,0]])
    total=0
    for trial in range(rounds):
        result['trial']=trial
        if rng.randrange(16)==0:
            call('reset')
        # Pause at different CPU, PPU and APU phases within a frame.
        steps=rng.randint(1,12000)
        state=call('cpu',steps=steps)
        moves=[segment(rng) for _ in range(rng.randint(2,6))]
        expanded=[[1,*move[1:]] for move in moves for _ in range(move[0])]
        back=rng.randint(1,len(expanded))
        watch=[rng.randrange(65536) for _ in range(5)]
        slot=rng.randrange(16)
        result.update(steps=steps,moves=moves,rewind=back)
        call('save',slot=slot)
        before=nes.export_state()
        # Keep exactly the replay suffix in a circular history buffer.
        call('history',frames=back)
        if back<len(expanded):
            call('run',moves=expanded[:-back])
        middle=nes.export_state()
        end=call('run',moves=expanded[-back:],watch=watch)
        if end['jammed'] or end['frame']!=state['frame']+len(expanded):
            raise AssertionError('halt or incomplete frame run')
        final=nes.export_state()
        pcm=nes.pcm()
        call('rewind',frames=back)
        equivalent(nes.export_state(),middle,'suffix rewind')
        equivalent(call('run',moves=expanded[-back:],watch=watch),end,'suffix replay')
        equivalent(nes.export_state(),final,'suffix state')
        equivalent(nes.pcm(),pcm,'audio preview')
        call('history',frames=0)
        equivalent(call('restore',slot=slot),state,'slot restore')
        predictions=call('predict',paths=[[segment(rng)],moves,[segment(rng)],moves],watch=watch)
        equivalent(predictions[1],predictions[3],'branch order')
        equivalent(predictions[1],end,'prediction versus split inputs')
        equivalent(nes.export_state(),before,'speculation changed live state')
        equivalent(call('run',moves=moves,watch=watch),end,'input batching')
        equivalent(nes.export_state(),final,'batched state')
        # Import into a different live machine state, exercising the decoder.
        equivalent(nes.import_state(before),state,'mid-frame import')
        equivalent(nes.export_state(),before,'mid-frame round trip')
        equivalent(call('run',moves=moves,watch=watch),end,'mid-frame replay')
        equivalent(nes.export_state(),final,'mid-frame replay state')
        total+=len(expanded)
    for key in ('trial','steps','moves','rewind'):
        result.pop(key)
    result.update(status='pass',rounds=rounds,frames=total)


def check(path,row,args):
    key=row['archive']+':'+row['region']+':'+str(row['mapper'])
    seed=int.from_bytes(sha256(f'{args.seed}/{key}'.encode()).digest()[:8],'big')
    result=dict(case=key,seed=seed,status='fail')
    env=dict(os.environ,BLOODNES_REGION=row['region'])
    try:
        with TemporaryDirectory() as td:
            if row.get('alternate_header'):
                data=alternate_image(read_cart(path),row['payload'],row['mapper'])
                path=Path(td)/'alternate.nes'
                path.write_bytes(data)
            with Bloodnes(path,env=env) as nes:
                timer=Timer(30+args.rounds*3,nes.proc.kill)
                timer.start()
                try:
                    equivalent(nes.request('status')['mapper'],row['mapper'],'wrong mapper')
                    exercise(nes,seed,args.rounds,result)
                finally:
                    timer.cancel()
    except (ValueError,AssertionError,RuntimeError,OSError) as exc:
        result.update(status='fail',reason=str(exc))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--cases',type=Path,required=True,help='compatibility report selecting timing and boards')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--seed',type=int,default=1)
    parser.add_argument('--rounds',type=int,default=8)
    parser.add_argument('--case',help='repeat one archive:region:mapper with the same --seed')
    parser.add_argument('--jobs',type=int,default=6)
    args=parser.parse_args()
    rows=[r for r in json.loads(args.cases.read_text())['cases'] if r['status']=='replayed']
    if args.case:
        rows=[r for r in rows if args.case==f"{r['archive']}:{r['region']}:{r['mapper']}"]
    if not rows or min(args.jobs,args.rounds)<1:
        parser.error('need cases, jobs and rounds')
    files={sha256(p.read_bytes()).hexdigest():p for p in args.folder.rglob('*')
           if p.is_file() and p.suffix.lower() in ('.nes','.zip')}
    if any(r['archive'] not in files for r in rows):
        parser.error('missing or changed archive')
    build=sha256(EXE.read_bytes()).hexdigest()
    counts=Counter()
    with args.output.open('x') as out, ThreadPoolExecutor(args.jobs) as pool:
        for item in pool.map(lambda r:check(files[r['archive']],r,args),rows):
            print(json.dumps(dict(build=build,base_seed=args.seed,**item)),file=out,flush=True)
            counts[item['status']]+=1
            counts['frames']+=item.get('frames',0)
            counts['rounds']+=item.get('rounds',0)
            if item['status']!='pass':
                print('FAIL',item,flush=True)
    print(dict(counts))
    return int(bool(counts['fail']) or build!=sha256(EXE.read_bytes()).hexdigest())


if __name__=='__main__':
    raise SystemExit(main())
