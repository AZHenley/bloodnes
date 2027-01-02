"""Measure ROM opcode pairs and stable CPU deadlines, outside timed builds."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from gameplay import SCRIPTS, controls

ROOT = Path(__file__).resolve().parents[1]


def instrument(folder):
    # Use the real frame loop, including wait detection. Avoid instrumentation
    # fields in shipping builds and leave state serialization unchanged.
    for name in ('src','host','.cache/include'):
        shutil.copytree(ROOT/name, folder/name)
    shutil.copy(ROOT/'package.blood', folder)
    shutil.copy(ROOT/'tests/dispatch.blood', folder/'src')

    def inject(name, edits):
        path = folder/'src'/name
        src = path.read_text()
        for before, after in edits:
            if src.count(before) != 1:
                raise RuntimeError(f'Check instrumentation site in {name}: {before}')
            src = src.replace(before, after)
        path.write_text(src)

    inject('bus.blood', [
        ('struct Console {', 'struct Console {\n    stats: Dispatch = Dispatch {}'),
        # The release runs most instructions in cpu_span. Step them all here.
        ('    let direct=id!=20\n', '    let direct=false\n'),
        ('        advance(mut c)\n', '        count_step(mut c)\n'),
        ('            wait_loop(mut c,pc)', '            count_wait(mut c,pc)'),
    ])
    inject('main.blood', [
        ('            let extra=if check_pcm',
         '            std.sys.Stdio.write_out(std.json.encode(c.stats))?\n'
         '            std.sys.Stdio.write_out("\\n${c.bus.cycles}\\n")?\n            let extra=if check_pcm'),
    ])
    exe = folder/'counts'
    subprocess.run(['blood','build','bloodnes.main','--release','--opt','3','--lto','full','-o',exe],
                   check=True, cwd=folder)
    return exe


def summarize(cases):
    n = sum(c['steps'] for c in cases)
    room = [sum(column) for column in zip(*(c['room'] for c in cases))]
    print(f'{n:,} dispatches, {sum(c["skipped"] for c in cases):,} CPU cycles in wait skips')
    print(f'{sum(c["stable"] for c in cases)/n:.1%} completed inside an existing deadline')
    print('Remaining cycles at dispatch', ' '.join(f'{k}+ {sum(room[k:])/n:.1%}' for k in (4,8,16,24,32)))
    for name in ('pairs','inside'):
        counts = Counter({i:sum(col) for i,col in enumerate(zip(*(c[name] for c in cases))) if any(col)})
        print(name, f'{sum(counts.values())/n:.1%}', ' '.join(
            f'{k>>8:02X}/{k&255:02X} {v/n:.2%}' for k,v in counts.most_common(6)))


def profile(folder, games, frames):
    os.environ['PATH'] = str(ROOT/'.blood/toolchain') + os.pathsep + os.environ['PATH']
    os.environ['BLOOD_TOOLCHAIN'] = '0.0.25'
    os.environ.pop('BLOOD_DB',None)
    os.environ['BLOODNES_BENCH_PCM'] = '1'
    exe = instrument(folder)
    cases = []
    for i, game in enumerate(games):
        pad = folder/'input.bin'
        pad.write_bytes(controls(SCRIPTS[i % 2], frames))
        args = ['bench',game,pad]
        stats, clocks, result = subprocess.check_output([exe,*args], text=True).splitlines()
        reference = subprocess.check_output([ROOT/'bin/bloodnes',*args], text=True)
        if json.loads(result) != json.loads(reference):
            raise RuntimeError(f'Trace mismatch on case {i+1}')
        cases.append(json.loads(stats))
        if cases[-1]['clocks'] != int(clocks):
            raise RuntimeError(f'Counted {cases[-1]["clocks"]:,} of {int(clocks):,} CPU cycles on case {i+1}')
        print(f'Case {i+1}')
        summarize(cases[-1:])
    print('All cases')
    summarize(cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('games', type=Path, nargs='+')
    parser.add_argument('--frames', type=int, default=1500)
    args = parser.parse_args()
    if not 1 <= args.frames <= 1000000:
        parser.error('expected 1 to 1000000 frames')
    if not (ROOT/'bin/bloodnes').is_file() or not (ROOT/'.cache/include').is_dir():
        parser.error('run ./dev build first')
    with TemporaryDirectory(dir=ROOT/'.cache') as directory:
        profile(Path(directory), args.games, args.frames)
