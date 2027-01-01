"""Run the ten best-seller playthroughs and outstanding record diagnostics."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs, replay

# Each tuple contains the game, pinned endings from endings.json, and
# additional game-specific tests. An empty endings list can still have a
# reviewed outcome if the game-specific test checks it directly.
GAMES = {
    'smb1': ('Super Mario Bros.', ['1715.zip','3728.zip','Super_Mario_Bros_Maximum_Score.r08'], ['record_smb1']),
    'duck': ('Duck Hunt', [], ['record_duck']),
    'smb3': ('Super Mario Bros. 3', ['lordtom,maru,tompav2-smb3-warps.fm2.bk2'], ['record_smb3','smb3_polls']),
    'tetris': ('Tetris', ['1502.zip'], ['record_tetris']),
    'smb2': ('Super Mario Bros. 2', [], ['record_smb2']),
    'zelda': ('The Legend of Zelda', ['1685.zip'], ['record_zelda']),
    'drmario': ('Dr. Mario', [], ['record_drmario']),
    'zelda2': ('Zelda II', ['3254.zip'], ['record_zelda2']),
    'excitebike': ('Excitebike', [], ['record_excitebike']),
    'golf': ('Golf', ['Golf.r08'], ['record_golf']),
}
# A diagnostic can run correctly even when the published run desynchronizes.
# Require a reviewed endpoint before promoting any of these games.
NO_ENDPOINT = {'smb2','drmario'}
PARTIAL = {'smb3','zelda','golf','excitebike'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('roms',type=Path)
    p.add_argument('--game',action='append',choices=GAMES)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--fetch',action='store_true',help='fetch missing pinned controller data')
    p.add_argument('--repeat-duck',action='store_true',help='compare a second linear replay after every round')
    p.add_argument('--require-all',action='store_true',help='also fail on known unresolved recording paths')
    args = p.parse_args()
    if args.jobs<1:
        p.error('expected positive job count')
    games = list(dict.fromkeys(args.game or GAMES))
    folder = ROOT/'.cache/endings/inputs'
    folder.mkdir(exist_ok=True,parents=True)
    cases = {c['movie']:c for c in json.loads((ROOT/'tests/endings.json').read_text())}
    index = cartridges(args.roms)

    def check(game):
        name, movies, tests = GAMES[game]
        try:
            with TemporaryDirectory() as tmp:
                for movie in movies:
                    case = cases[movie]
                    rom = index.get(case['cart_sha256'])
                    if not rom:
                        raise ValueError('missing local cartridge')
                    data = inputs(case,folder,args.fetch)
                    replay(case,rom,data,Path(tmp)/'end.png')
                    print('MATCH',name,movie,case['expected']['frames'],flush=True)
            for test in tests:
                cmd = [sys.executable,ROOT/'tests'/(test+'.py'),args.roms]
                if test=='record_duck':
                    if args.repeat_duck:
                        cmd.append('--repeat')
                else:
                    cmd.extend(['--inputs',folder])
                    if args.fetch:
                        cmd.append('--fetch')
                subprocess.run(cmd,check=True)
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            print('FAIL',name,exc,flush=True)
            return 'FAIL'
        if game in NO_ENDPOINT:
            return 'REVIEW no verified ending'
        return 'MATCH with other paths unresolved' if game in PARTIAL else 'MATCH'

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(check,games))
    for game,result in zip(games,results):
        print(GAMES[game][0],result)
    print(sum(r.startswith('MATCH') for r in results),'of',len(games),'games reproduced a reviewed outcome')
    if 'FAIL' in results:
        return 1
    return 2 if args.require_all and any(r!='MATCH' for r in results) else 0


if __name__=='__main__':
    raise SystemExit(main())
