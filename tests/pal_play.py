"""Verify reviewed PAL or NTSC gameplay outcomes, including multicart selection."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from threading import Timer

from compatibility import inventory
from lightgun import Bloodnes, HITS, play


def frames(moves):
    return sum(m[0] for m in moves)


def compare(nes,case,screens,number,region):
    start=nes.request('run',moves=case['setup'])
    if start['jammed'] or start['frame']!=frames(case['setup']):
        raise ValueError('game setup failed')
    snapshot=nes.export_state()
    paths=[case['action'],case['control']]
    if frames(paths[0])!=frames(paths[1]) or case['action_crc']==case['control_crc']:
        raise ValueError('expected distinct reviewed scenes at the same frame')
    predictions=nes.request('predict',paths=paths)
    if nes.export_state()!=snapshot:
        raise ValueError('prediction changed the machine')
    if len(predictions)!=2:
        raise ValueError('expected two predictions')
    for label,forecast in zip(('action','control'),predictions):
        nes.import_state(snapshot)
        actual=nes.request('run',moves=case[label])
        if screens:
            (screens/f'{number:02d}-{label}.png').write_bytes(nes.image())
        elapsed=frames(case[label])
        if actual['jammed'] or actual['frame']!=start['frame']+elapsed:
            raise ValueError('halt or incomplete branch')
        # NTSC rendering skips one dot on odd frames. Allow either
        # rendering state, plus an instruction or OAM DMA at the boundary.
        cycles=actual['cycles']-start['cycles']
        if region=='pal':
            low=high=elapsed*312*341*5/16
        else:
            high=elapsed*262*341/3
            low=high-((elapsed+1)//2)/3
        if not low-550<=cycles<=high+550:
            raise ValueError(f'unexpected {region.upper()} frame cadence')
        if actual!=forecast:
            raise ValueError('prediction differs from execution')
        if actual['image_crc']!=case[label+'_crc']:
            raise ValueError(f"{label} screen changed at frame {actual['frame']}")
        if label=='action':
            expected=nes.export_state()
    nes.import_state(snapshot)
    nes.request('run',moves=case['action'])
    if nes.export_state()!=expected:
        raise ValueError('action replay changed after control branch')


def write_movies(directory,cases,carts):
    # The libretro comparison frontend accepts standard pad inputs only.
    directory.mkdir(parents=True,exist_ok=True)
    for branch in ('action','control'):
        with (directory/f'{branch}.jsonl').open('x') as stream:
            for case in cases:
                matches=carts[case['sha1']]
                if not matches or case.get('agent') or len(case['action'][0])!=3:
                    continue
                steps=[dict(moves=case['setup']+case[branch])]
                print(json.dumps(dict(sha256=min(matches)[2],steps=steps)),file=stream)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('games',type=Path)
    parser.add_argument('--region',choices=('pal','ntsc'),default='pal')
    parser.add_argument('--jobs',type=int,default=4)
    parser.add_argument('--movies',type=Path,help='export both pad branches for differential.py')
    parser.add_argument('--screens',type=Path,help='save paired action and control PNGs for inspection')
    args=parser.parse_args()
    if not args.games.is_dir() or args.jobs<1:
        parser.error('expected a game directory and positive worker count')
    if args.screens:
        args.screens.mkdir(parents=True,exist_ok=True)
    cases=json.loads(Path(__file__).with_name(args.region+'_play.json').read_text())
    targets={case['sha1'] for case in cases}
    carts,_,_=inventory(args.games,targets)
    if args.movies:
        write_movies(args.movies,cases,carts)
    env=dict(os.environ,BLOODNES_REGION=args.region,BLOODNES_POWER_RAM='zero',
             BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF')
    def check(item):
        number,case=item
        name=case['game']
        matches=carts[case['sha1']]
        if not matches:
            print('MISSING',name)
            return False
        try:
            with Bloodnes(min(matches)[1],env=env) as nes:
                timer=Timer(45,nes.proc.kill)
                timer.start()
                try:
                    if case.get('agent')=='duck_hunt':
                        play(nes)
                        if nes.ram()[HITS]!=10:
                            raise ValueError('round incomplete')
                    else:
                        compare(nes,case,args.screens,number,args.region)
                finally:
                    timer.cancel()
        except (ValueError,RuntimeError,OSError,AssertionError,subprocess.SubprocessError) as exc:
            print('FAIL',name,exc)
            return False
        print('PASS',name,case['goal'])
        return True
    with ThreadPoolExecutor(args.jobs) as pool:
        passed=sum(pool.map(check,enumerate(cases,1)))
    print(f'{passed}/{len(cases)} {args.region.upper()} gameplay checks across {len(targets)} target cartridges')
    return int(passed!=len(cases))


if __name__=='__main__':
    raise SystemExit(main())
