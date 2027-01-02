"""Resolve the pinned 50-game speed suite locally and run the native comparison."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import geometric_mean, median
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from compatibility import read_cart
from compare import core_arguments

MANIFEST = Path(__file__).with_name('speed_games.csv')


def games():
    with MANIFEST.open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 50 or any(len({r[k] for r in rows}) != 50 for k in ('game','sha256')):
        raise ValueError('Expected 50 distinct games and cartridge hashes')
    if any(int(row['script']) != i % 2 for i,row in enumerate(rows)):
        raise ValueError('Script order differs from the alternating comparison scripts')
    return rows


def resolve(folder, rows=None):
    if rows is None:
        rows = games()
    wanted = {row['sha256'] for row in rows}
    found = {}
    for path in sorted(folder.rglob('*')):
        if path.suffix.lower() not in ('.nes','.zip') or not path.is_file():
            continue
        try:
            digest = sha256(read_cart(path)).hexdigest()
        except (OSError, BadZipFile, ValueError, RuntimeError):
            continue
        if digest in wanted:
            found.setdefault(digest,path)
    missing = [row['game'] for row in rows if row['sha256'] not in found]
    if missing:
        raise ValueError('Missing exact cartridges for ' + ', '.join(missing))
    return [found[row['sha256']] for row in rows]


def summarize(reports, output, revision, trials=4, engines=4, lemurs=False):
    rows = games()
    labels = None
    combined = {}
    for i in range(0,len(rows),2):
        pair = json.loads((reports/f'native-{i:02d}.json').read_text())
        if pair['frames'] != 1500 or not pair['native_video'] or pair['check_pcm']:
            raise ValueError('Unexpected timing settings')
        names = [p['label'] for p in pair['programs']]
        if len(set(names)) != engines or len(names) != engines or names[0]!='Bloodnes':
            raise ValueError(f'Expected Bloodnes and {engines-1} distinct cores')
        if lemurs and not names[-1].startswith('core Lemurs '):
            raise ValueError('Expected a versioned Lemurs host')
        if labels is None:
            labels = names
        if names != labels:
            raise ValueError('Core order or versions changed')
        for program in pair['programs']:
            if len(program['games']) != 2:
                raise ValueError('Missing game result')
            combined.setdefault(program['label'],[]).extend(program['games'])
    table = []
    for label, results in combined.items():
        label = ('Bloodnes '+revision).strip() if label=='Bloodnes' else label.removeprefix('core ')
        for row, game in zip(rows, results):
            fps = game['trials_fps']
            report = game['report']
            if (int(row['script']) != game['script'] or len(fps)!=trials or min(fps)<=0 or
                    game['median_fps']!=median(fps) or report['frames']!=1500 or
                    (report['width'],report['height'])!=(256,240) or report['samples']<600000):
                raise ValueError(f"Unexpected result for {label}, {row['game']}")
            table.append([label,row['game'],game['script'],1500,
                          *[f'{value:.3f}' for value in [median(fps),*fps]]])
        print(label, f"{geometric_mean(g['median_fps'] for g in results):.2f} fps over {len(results)} games")
    if lemurs:
        ours, theirs = combined[labels[0]], combined[labels[-1]]
        wins = sum(a['median_fps']>b['median_fps'] for a,b in zip(ours,theirs))
        print(f'Bloodnes faster than Lemurs in {wins}/{len(rows)} games')
    with output.open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['emulator','game','script','frames','median_fps',
                         *[f'fps_{i+1}' for i in range(trials)]])
        writer.writerows(table)


def native(args):
    paths = resolve(args.folder)
    with TemporaryDirectory() as tmp:
        reports = Path(tmp)
        engines = 1 + len(args.core) + bool(args.lemurs)
        trials = engines * args.rounds
        common = ['--native-video','--frames','1500','--trials',str(trials)]
        if args.include:
            common.extend(['--include',args.include])
        if args.lemurs:
            common.extend(['--lemurs',args.lemurs])
        for core in args.core:
            common.extend(['--core',core])
        for i in range(0,len(paths),2):
            print(f'Games {i+1} and {i+2} of {len(paths)}',flush=True)
            subprocess.run([sys.executable,Path(__file__).with_name('compare.py'),*paths[i:i+2],
                            *common,'--output',reports/f'native-{i:02d}.json'],check=True)
        summarize(reports,args.output,args.revision,trials,engines,bool(args.lemurs))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    core_arguments(p)
    p.add_argument('--rounds',default=1,type=int,help='complete rotations of every engine through every slot')
    p.add_argument('--revision',default='',help='revision of the local Bloodnes release')
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    if args.rounds<1:
        p.error('use at least one round')
    if args.core and not args.include:
        p.error('--include required with --core')
    if args.core or not args.lemurs:
        if len(args.core)!=3 or len({c.resolve() for c in args.core})!=3:
            p.error('provide three distinct --core paths, --lemurs or both')
    native(args)
