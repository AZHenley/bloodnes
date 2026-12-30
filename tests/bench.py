"""Compare deterministic release builds using the same scripted input."""
import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
import tempfile
from time import perf_counter
from gameplay import SCRIPTS, controls


def measure(exe,rom,frames,png,pad):
    start=perf_counter()
    output=subprocess.check_output([exe,'run',rom,str(frames),png,pad])
    duration=perf_counter()-start
    report=json.loads(output)
    if report['halt'] or report['frames']!=frames:
        raise RuntimeError(report)
    return frames/duration,report


def bench(args):
    builds=[args.exe]
    if args.reference: builds.insert(0,args.reference)
    with tempfile.TemporaryDirectory() as folder:
        pad=Path(folder)/'pads'
        png=Path(folder)/'frame.png'
        for index,(rom,script) in enumerate(zip((args.zelda,args.mega),SCRIPTS)):
            pad.write_bytes(controls(script,args.frames))
            samples={exe:[] for exe in builds}
            previous={}
            for exe in builds:
                measure(exe,rom,60,png,pad)
            for i in range(args.trials):
                for exe in (builds if i%2==0 else builds[::-1]):
                    fps,report=measure(exe,rom,args.frames,png,pad)
                    if previous.setdefault(exe,report)!=report:
                        raise RuntimeError(f'Non-deterministic output for {exe}')
                    samples[exe].append(fps)
            for exe in builds:
                values=samples[exe]
                print(f'Script {index}, {exe.name}, median {median(values):.1f} fps '
                      f'({min(values):.1f} to {max(values):.1f})',previous[exe],flush=True)
            if args.reference:
                ratio=median(samples[args.exe])/median(samples[args.reference])
                print(f'{ratio:.3f}x throughput, same final report: {previous[args.exe]==previous[args.reference]}',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zelda',type=Path)
    parser.add_argument('mega',type=Path)
    parser.add_argument('--exe',type=Path,default=Path('bin/bloodnes'))
    parser.add_argument('--reference',type=Path)
    parser.add_argument('--frames',type=int,default=1500)
    parser.add_argument('--trials',type=int,default=5)
    args=parser.parse_args()
    if args.trials<1 or args.reference==args.exe: parser.error('use positive trials and distinct executables')
    bench(args)
