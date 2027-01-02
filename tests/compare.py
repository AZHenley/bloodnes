"""Compare full video and audio generation across Bloodnes builds and native emulators."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import geometric_mean, median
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


def core_arguments(parser):
    parser.add_argument('--include',type=Path,help='directory containing libretro.h')
    parser.add_argument('--core',type=Path,action='append',default=[])
    parser.add_argument('--lemurs',type=Path,help='local executable from tests/build_lemurs.py')


def core_names(args):
    return [p.name for p in args.core] + (['Lemurs'] if args.lemurs else [])


def core_hosts(args, folder, source='core_host.c'):
    for index, core in enumerate(args.core):
        core = core.resolve(strict=True)
        exe = folder / f'host{index}'
        subprocess.run(['cc','-O3','-I',args.include,ROOT/'tests'/source,core,'-o',exe], check=True)
        print(core.name, sha256(core.read_bytes()).hexdigest())
        yield [exe],dict(os.environ,DYLD_LIBRARY_PATH=str(core.parent),
                         LD_LIBRARY_PATH=str(core.parent))
    if getattr(args,'lemurs',None):
        host = args.lemurs.resolve(strict=True)
        print(host.name, sha256(host.read_bytes()).hexdigest())
        yield [host], os.environ.copy()


def benchmark(args, folder):
    env = dict(os.environ,BLOODNES_BENCH_PCM='1' if args.check_pcm else '0')
    programs = [([args.exe.resolve(), 'bench'], env)]
    if args.reference:
        programs.append(([args.reference.resolve(strict=True), 'bench'], env))
    for extra in args.variant:
        programs.append(([extra.resolve(strict=True), 'bench'], env))
    native = len(programs)
    for cmd,core_env in core_hosts(args,folder):
        if args.native_video:
            cmd.append('--native-video')
        programs.append((cmd,core_env))
    if args.jsnes:
        programs.append((['node',ROOT/'tests/jsnes.mjs',args.jsnes.resolve(strict=True)],env))
    rom = folder / 'cart.nes'
    pad = folder / 'inputs.bin'
    pairs=[(args.zelda,args.mega),*args.pair]
    summaries=[dict(games=[]) for _ in programs]
    for game,path in enumerate(path for pair in pairs for path in pair):
        script=SCRIPTS[game%2]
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
                # Reverse the rotation on alternate complete rounds.
                pos = (offset+trial)%len(programs)
                idx = len(programs)-1-pos if trial>=0 and trial//len(programs)%2 else pos
                cmd, env = programs[idx]
                fps, report, label = run([*cmd,rom,pad],folder,env,n)
                if args.native_video and (report['width'],report['height'])!=(256,240):
                    raise RuntimeError(f'{label} did not produce 256x240 video')
                if args.check_pcm and idx<native and 'pcm_hash' not in report:
                    raise RuntimeError(f'{cmd[0]} does not report a PCM hash')
                if trial < 0:
                    continue
                if previous.setdefault(idx,(report,label)) != (report,label):
                    raise RuntimeError(f'{label} inconsistent result {previous[idx]} vs {report}')
                rates[idx].append(fps)
        for idx in range(1,native):
            if previous[0][0] != previous[idx][0]:
                raise RuntimeError(f'Bloodnes build {idx} differs for script {game}: '
                                   f'{previous[0][0]} vs {previous[idx][0]}')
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
            if args.reference and idx==1:
                label = 'Bloodnes reference'
            elif 1 < idx < native:
                label = f'Bloodnes variant {idx-1}'
            summaries[idx]['label']=label
            summaries[idx]['games'].append(dict(script=game%2,median_fps=median(items),
                                                trials_fps=items,report=report))
            print(f'Script {game} {label} {median(items):.1f} fps '
                  f'({min(items):.1f} to {max(items):.1f})',report,flush=True)
        if args.reference:
            ratio = median(rates[0])/median(rates[1])
            print(f'Script {game} Bloodnes {ratio:.3f}x reference throughput, reports matched',flush=True)
    for summary in summaries:
        fps=geometric_mean(game['median_fps'] for game in summary['games'])
        summary['geometric_mean_fps']=fps
        print(f"{summary['label']} geometric mean {fps:.1f} fps over {2*len(pairs)} games")
    if args.output:
        # Preserve invocation order and omit local cartridge paths.
        data=dict(frames=args.frames,native_video=args.native_video,check_pcm=args.check_pcm,
                  programs=summaries)
        args.output.write_text(json.dumps(data,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zelda', type=Path)
    parser.add_argument('mega', type=Path)
    parser.add_argument('--pair',nargs=2,type=Path,action='append',default=[],
                        help='two more cartridges to exercise with scripts 0 and 1, repeatable')
    parser.add_argument('--output',type=Path,help='save all trials and geometric means in JSON')
    parser.add_argument('--reference', type=Path, help='previous Bloodnes build with the bench command')
    parser.add_argument('--variant', type=Path, action='append', default=[],
                        help='another Bloodnes build to rotate alongside --exe and --reference, repeatable')
    parser.add_argument('--check-pcm', action='store_true', help='compare every sample via rolling hash across Bloodnes builds')
    parser.add_argument('--native-video', action='store_true', help='disable NTSC filtering and cropping on supported cores and require 256x240')
    core_arguments(parser)
    parser.add_argument('--jsnes',type=Path,help='unpacked jsnes npm package directory, requires Node.js')
    parser.add_argument('--exe', type=Path, default=ROOT/'bin/bloodnes')
    parser.add_argument('--frames', type=int, default=1500)
    parser.add_argument('--trials', type=int, default=4)
    args = parser.parse_args()
    if args.variant and not args.reference:
        parser.error('--variant requires --reference')
    if args.check_pcm and (not args.reference or args.core or args.lemurs or args.jsnes):
        parser.error('--check-pcm requires --reference and no external cores')
    if not args.core and not args.reference and not args.jsnes and not args.lemurs:
        parser.error('provide --reference, --core, --lemurs or --jsnes')
    if args.core and not args.include:
        parser.error('--core requires --include')
    binaries = [args.exe, *args.variant]
    if args.reference:
        binaries.append(args.reference)
    if len({p.resolve() for p in binaries}) != len(binaries):
        parser.error('use distinct binaries for --reference, --exe and --variant')
    if args.frames < 120 or args.trials < 1:
        parser.error('at least 120 frames and one trial required')
    with TemporaryDirectory() as td:
        benchmark(args, Path(td).resolve())
