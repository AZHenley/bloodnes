"""Compare full video and audio generation with user-selected libretro cores."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter
import zipfile

from gameplay import SCRIPTS, controls

ROOT = Path(__file__).resolve().parents[1]


def run(command, cwd, env, frames):
    start = perf_counter()
    p = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=90)
    seconds = perf_counter() - start
    if p.returncode:
        raise RuntimeError(f'{command[0]} exited {p.returncode} {p.stderr}')
    report = json.loads(p.stdout.splitlines()[-1])
    if (report['frames'] != frames or report['samples'] < 400*frames or
            report['width'] < 224 or report['height'] < 200 or report.get('polls', frames) < frames):
        raise RuntimeError(f'Incomplete benchmark {report}')
    label = next((s for s in p.stderr.splitlines() if s.startswith('core ')), 'Bloodnes')
    return frames/seconds, report, label


def benchmark(args, folder):
    programs = [([args.exe.resolve(), 'bench'], os.environ.copy())]
    for index, core in enumerate(args.core):
        core = core.resolve(strict=True)
        exe = folder / f'host{index}'
        subprocess.run(['cc','-O3','-I',args.include,ROOT/'tests/core_host.c',core,'-o',exe], check=True)
        print(core.name, sha256(core.read_bytes()).hexdigest())
        programs.append(([exe],dict(os.environ, DYLD_LIBRARY_PATH=str(core.parent),
                                    LD_LIBRARY_PATH=str(core.parent))))
    rom = folder / 'cart.nes'
    pad = folder / 'inputs.bin'
    for game, (path, script) in enumerate(zip((args.zelda,args.mega),SCRIPTS)):
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                entry = archive.infolist()[0]
                if entry.file_size > 8388608:
                    raise ValueError('Cartridge too large')
                rom.write_bytes(archive.read(entry))
        else:
            rom.write_bytes(path.read_bytes())
        controls_file = controls(script,args.frames)
        rates = [[] for _ in programs]
        previous = {}
        for trial in range(-1, args.trials):
            n = 120 if trial == -1 else args.frames
            pad.write_bytes(controls_file[:2*n])
            # Rotate starting position so every executable runs in every slot.
            for offset in range(len(programs)):
                idx = (offset+trial)%len(programs)
                cmd, env = programs[idx]
                fps, report, label = run([*cmd,rom,pad],folder,env,n)
                if trial < 0:
                    continue
                if previous.setdefault(idx,(report,label)) != (report,label):
                    raise RuntimeError(f'{label} inconsistent result {previous[idx]} vs {report}')
                rates[idx].append(fps)
        # Check the script actually affects the image on each core.
        # Core palettes differ, so compare only within one executable.
        if args.frames>=600:
            pad.write_bytes(bytes(len(controls_file)))
            for idx, (cmd, env) in enumerate(programs):
                _, idle, label = run([*cmd,rom,pad],folder,env,args.frames)
                if idle['video']==previous[idx][0]['video']:
                    raise RuntimeError(f'{label} script has no observable effect on script {game}')
        for idx, items in enumerate(rates):
            report, label = previous[idx]
            print(f'Script {game} {label} {median(items):.1f} fps '
                  f'({min(items):.1f} to {max(items):.1f})',report,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zelda', type=Path)
    parser.add_argument('mega', type=Path)
    parser.add_argument('--include', type=Path, required=True, help='directory containing libretro.h')
    parser.add_argument('--core', type=Path, action='append', required=True)
    parser.add_argument('--exe', type=Path, default=ROOT/'bin/bloodnes')
    parser.add_argument('--frames', type=int, default=1500)
    parser.add_argument('--trials', type=int, default=4)
    args = parser.parse_args()
    if args.frames < 120 or args.trials < 1:
        parser.error('at least 120 frames and one trial required')
    with TemporaryDirectory() as td:
        benchmark(args, Path(td).resolve())
