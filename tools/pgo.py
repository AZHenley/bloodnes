"""Train a local Bloodnes release on one or more cartridges and verify it before installation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from gameplay import SCRIPTS, controls


def profdata_tool():
    if os.getenv('LLVM_PROFDATA'):
        return os.environ['LLVM_PROFDATA']
    if sys.platform == 'darwin' and shutil.which('xcrun'):
        return subprocess.check_output(['xcrun','--find','llvm-profdata'], text=True).strip()
    return shutil.which('llvm-profdata')


def build(path, flags=()):
    subprocess.run(['blood','build','bloodnes.main','--release','--opt','3','--lto','full',
                    *flags,'-o',path], cwd=ROOT, check=True)


def run(executable, rom, inputs, profile=None):
    env = os.environ.copy()
    env['BLOODNES_BENCH_PCM'] = '0' if profile else '1'
    if profile:
        env['LLVM_PROFILE_FILE'] = str(profile)
    output = subprocess.check_output([executable,'bench',rom,inputs], env=env, text=True)
    report = json.loads(output)
    if report['frames']*2 != inputs.stat().st_size or (not profile and 'pcm_hash' not in report):
        raise SystemExit('Incomplete training run')
    return report


def train(folder, games, frames, tool):
    normal, instrumented, tuned = (folder/name for name in ('release','instrumented','tuned'))
    raw = folder/'raw'
    raw.mkdir()
    merged = folder/'train.profdata'
    pads = []
    for i, script in enumerate(SCRIPTS):
        path = folder/f'{i}.inputs'
        path.write_bytes(controls(script, frames))
        pads.append(path)
    jobs = [(game, pads[i % len(pads)]) for i, game in enumerate(games)]
    build(normal)
    build(instrumented, ['--pgo',f'generate={raw}'])
    for i, (rom, inputs) in enumerate(jobs):
        run(instrumented, rom, inputs, raw/f'{i}-%p.profraw')
    if not any(raw.glob('*.profraw')):
        raise SystemExit('Blood emitted no training data')
    subprocess.run([tool,'merge','-o',merged,raw], check=True)
    build(tuned, ['--pgo',f'use={merged}'])
    for i, (rom, inputs) in enumerate(jobs):
        if run(normal,rom,inputs) != run(tuned,rom,inputs):
            raise SystemExit(f'Training case {i+1} changed video, audio or frame counts')
    target = ROOT/'bin/bloodnes'
    target.parent.mkdir(exist_ok=True)
    tuned.replace(target)
    print(f'Installed bin/bloodnes after {len(jobs)} matching video and PCM reports')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('games', nargs='+', type=Path, help='Local NES or ZIP files in training order')
    parser.add_argument('--frames', type=int, default=1500)
    args = parser.parse_args()
    if not 1 <= args.frames <= 1000000:
        parser.error('expected 1 to 1000000 frames')
    for game in args.games:
        if not game.is_file():
            parser.error(f'no such cartridge: {game}')
    tool = profdata_tool()
    if not tool:
        parser.error('install llvm-profdata or set LLVM_PROFDATA to its path')
    with tempfile.TemporaryDirectory(dir=ROOT/'.cache', prefix='pgo-') as name:
        train(Path(name), args.games, args.frames, tool)


if __name__ == '__main__':
    main()
