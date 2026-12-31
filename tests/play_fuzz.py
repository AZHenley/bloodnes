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


def physical_pad(value):
    if value & 48 == 48:
        value &= ~48
    if value & 192 == 192:
        value &= ~192
    return value


def segment(rng,dpad=False):
    n=rng.choice([1,1,2,3,5,8])
    def pad():
        v=rng.choice([0,8,1,129,rng.randrange(256)])
        return physical_pad(v) if dpad else v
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


def minimize(sequence,fails):
    # Delta debugging. Keep CPU advances and reset edges as indivisible
    # actions so a reduction need not assume a fixed number of cycles/frame.
    parts=2
    while len(sequence)>1:
        width=(len(sequence)+parts-1)//parts
        for start in range(0,len(sequence),width):
            candidate=sequence[:start]+sequence[start+width:]
            if candidate and fails(candidate):
                sequence=candidate
                parts=max(2,parts-1)
                break
        else:
            if parts>=len(sequence):
                break
            parts=min(len(sequence),parts*2)
    return sequence


def reduce_halt(nes,commands,initial):
    # Always verify on the original machine. No emulated memory edits.
    def fails(candidate):
        nes.import_state(initial)
        for command in candidate:
            if nes.request(**command)['jammed']:
                return True
        return False
    nes.request('history',frames=0)
    if not fails(commands):
        return None
    commands=minimize(commands,fails)
    fine=[dict(op='run',moves=[m]) if m else c for c in commands for m in c.get('moves',[None])]
    fine=minimize(fine,fails)
    for i,c in enumerate(fine):
        if c['op']!='run':
            continue
        move=c['moves'][0]
        pad2=move[2] if isinstance(move[2],int) else 0
        def try_move(m):
            candidate=fine[:i]+[dict(op='run',moves=[m])]+fine[i+1:]
            if fails(candidate):
                fine[i]=candidate[i]
        if len(move)>3:
            try_move([move[0],move[1],pad2])
        for j in range(1,len(fine[i]['moves'][0])):
            value=fine[i]['moves'][0][j]
            if isinstance(value,int):
                for bit in reversed(range(value.bit_length())):
                    test=fine[i]['moves'][0].copy()
                    if test[j] & (1<<bit):
                        test[j]^=1<<bit
                        try_move(test)
    return minimize(fine,fails)


def exercise(nes,seed,rounds,result,dpad=False,reduce=False):
    rng=random.Random(seed)
    call=nes.request
    initial=nes.export_state() if reduce else None
    start=rng.randrange(60,301)
    history=[dict(op='run',moves=[[start,0,0],[2,8,0],[rng.randrange(1,61),0,0]])]
    call(**history[0])
    total=0
    for trial in range(rounds):
        result['trial']=trial
        if rng.randrange(16)==0:
            history.append(dict(op='reset'))
            call('reset')
        # Pause at different CPU, PPU and APU phases within a frame.
        steps=rng.randint(1,12000)
        state=call('cpu',steps=steps)
        moves=[segment(rng,dpad) for _ in range(rng.randint(2,6))]
        expanded=[[1,*move[1:]] for move in moves for _ in range(move[0])]
        back=rng.randint(1,len(expanded))
        watch=[rng.randrange(65536) for _ in range(5)]
        slot=rng.randrange(16)
        result.update(steps=steps,moves=moves,rewind=back)
        if reduce:
            history.extend([dict(op='cpu',steps=steps),dict(op='run',moves=moves)])
        call('save',slot=slot)
        before=nes.export_state()
        # Keep exactly the replay suffix in a circular history buffer.
        call('history',frames=back)
        if back<len(expanded):
            call('run',moves=expanded[:-back])
        middle=nes.export_state()
        end=call('run',moves=expanded[-back:],watch=watch)
        if state['jammed'] or end['jammed']:
            if reduce:
                result['reproducer']=reduce_halt(nes,history,initial)
            raise AssertionError('CPU halt')
        if end['frame']!=state['frame']+len(expanded):
            raise AssertionError('incomplete frame run')
        final=nes.export_state()
        pcm=nes.pcm()
        call('rewind',frames=back)
        equivalent(nes.export_state(),middle,'suffix rewind')
        equivalent(call('run',moves=expanded[-back:],watch=watch),end,'suffix replay')
        equivalent(nes.export_state(),final,'suffix state')
        equivalent(nes.pcm(),pcm,'audio preview')
        call('history',frames=0)
        equivalent(call('restore',slot=slot),state,'slot restore')
        predictions=call('predict',paths=[[segment(rng,dpad)],moves,[segment(rng,dpad)],moves],watch=watch)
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
                timer=Timer((180 if args.reduce else 30)+args.rounds*3,nes.proc.kill)
                timer.start()
                try:
                    equivalent(nes.request('status')['mapper'],row['mapper'],'wrong mapper')
                    exercise(nes,seed,args.rounds,result,args.dpad,args.reduce)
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
    parser.add_argument('--dpad',action='store_true',help='cancel opposite directions like desktop input')
    parser.add_argument('--reduce',action='store_true',help='shrink a CPU halt to replayable agent commands')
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
            print(json.dumps(dict(build=build,base_seed=args.seed,dpad=args.dpad,**item)),file=out,flush=True)
            counts[item['status']]+=1
            counts['frames']+=item.get('frames',0)
            counts['rounds']+=item.get('rounds',0)
            if item['status']!='pass':
                print('FAIL',item,flush=True)
    print(dict(counts))
    return int(bool(counts['fail']) or build!=sha256(EXE.read_bytes()).hexdigest())


if __name__=='__main__':
    raise SystemExit(main())
