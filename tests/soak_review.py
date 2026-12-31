"""Verify separate comparisons of flagged cases without rescoring the short run."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from compatibility import evidence
from soak_movies import movies


def followup(case,ref,dense,cores):
    movie,=movies([case],case['region'])
    actions=[step['moves'] for step in movie['steps']]
    digest=sha256(json.dumps(actions,separators=(',',':')).encode()).hexdigest()
    profile=case['reference_profile']
    if (ref['status']!='COMPARED' or ref['mapper']!=case['mapper'] or ref.get('movie')!=digest
            or ref['cores']!=list(cores) or any(ref.get(k)!=profile[k] for k in ('host','window'))):
        raise ValueError('different controller path, mapper or reference settings')
    frames=[step['end']['frame'] for step in movie['steps']]
    if not dense:
        frames=frames[::6]
    if [s['frame'] for s in ref['samples']]!=frames:
        raise ValueError('incomplete follow-up samples')
    exact=[]
    both=[]
    review=[]
    for sample in ref['samples']:
        errors=[core['error'] for core in sample['cores']]
        if 0 in errors:
            exact.append(sample['frame'])
        if errors==[0,0]:
            both.append(sample['frame'])
        if sample['between']['error']==0 and all((v or 0)>.15 for v in errors):
            review.append(sample['frame'])
    return dict(name=case['labels'][0]['name'],region=case['region'],mapper=case['mapper'],
                payload=case['payload'],primary_exact=case['exact_frames'],frames=frames,
                exact=exact,both=both,review=review)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('--review',type=Path,action='append',default=[])
    parser.add_argument('--static',type=Path,action='append',default=[])
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    report=json.loads(args.report.read_text())
    cases=[r for r in report['cases'] if r['status']=='replayed']
    if not cases or any('soak' not in c or 'exact_frames' not in c for c in cases):
        parser.error('requires a --soak report with two-core scores for all available cases')
    result=dict(build=report['build'],catalog=report['catalog'],covered=len(cases),
                primary=sum(bool(c['exact_frames']) for c in cases),review=[],static=[])
    # The soak always uses pads, including on games whose primary movie
    # used specialist cores for the mat. Keep one pad pair per region.
    standard={}
    for region in {c['region'] for c in cases}:
        pairs=Counter(tuple(c['reference_profile']['cores']) for c in cases if c['region']==region)
        standard[region]=pairs.most_common(1)[0][0]
    result['cores']=standard
    additional=0
    for group in ('review','static'):
        dense=group=='review'
        refs=evidence(getattr(args,group),report['build'])
        for c in cases:
            needed=(c['review_frames'] or not c['exact_frames']) if dense else c['soak']['static_video']
            if not needed:
                continue
            key=(c['archive'],c['region'])
            if c.get('alternate_header') or key not in refs:
                parser.error(f"missing {group} comparison for {c['labels'][0]['name']} {c['region']}")
            row=followup(c,refs.pop(key),dense,standard[c['region']])
            result[group].append(row)
            additional+=int(dense and not row['primary_exact'] and bool(row['exact']))
        if refs:
            parser.error(f'unexpected {group} evidence')
    result['with_followup']=result['primary']+additional
    with args.output.open('x') as file:
        json.dump(result,file,indent=2)
    print('At least one exact sample',result['primary'],'primary,',result['with_followup'],
          'including follow-up, out of',len(cases),'replayed cases')
    print('Static cases with both later samples matching both references',
          sum(r['both'][-2:]==r['frames'][-2:] for r in result['static']),'of',len(result['static']))


if __name__=='__main__':
    main()
