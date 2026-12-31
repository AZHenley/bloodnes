"""Export active controller paths from a catalog soak for independent replay."""
import argparse
import json
from pathlib import Path

from compatibility import MOVES, soak_moves


def movies(cases, region, static_only=False, review_only=False):
    hz=50 if region=='pal' else 60
    for case in cases:
        if case['region']!=region or case['status']!='replayed' or case.get('alternate_header'):
            continue
        soak=case['soak']
        if static_only and not soak['static_video']:
            continue
        if review_only and not case.get('review_frames') and case.get('exact_frames')!=[]:
            continue
        steps=[dict(moves=[[180,0,0]]+MOVES,end=case['active'])]
        for i in range(12):
            steps.append(dict(moves=soak_moves(i,hz),end=soak['samples'][i]))
        yield dict(sha256=case['archive'],steps=steps)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('--region',choices=['ntsc','pal'],required=True)
    selection=parser.add_mutually_exclusive_group()
    selection.add_argument('--static-only',action='store_true')
    selection.add_argument('--review-only',action='store_true',help='only primary review flags or cases without exact matches')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    cases=json.loads(args.report.read_text())['cases']
    if any(r['status']=='replayed' and 'soak' not in r for r in cases):
        parser.error('a compatibility report recorded with --soak is required')
    records=list(movies(cases,args.region,args.static_only,args.review_only))
    if not records:
        parser.error('no matching cases')
    with args.output.open('x') as file:
        for record in records:
            print(json.dumps(record,separators=(',',':')),file=file)
    print(len(records),'movies written')


if __name__=='__main__':
    main()
