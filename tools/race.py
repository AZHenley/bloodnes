"""Measure desktop timing and replay a race with the exact sampled controller masks."""
import argparse
from dataclasses import dataclass
import json
from math import ceil
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from agent import EXE


@dataclass(frozen=True)
class Frame:
    sampled: int
    submit: int
    done: int
    deadline: int
    period: int
    pads: int
    fast: int
    presented: int


def measure(mode, rom, frames, env, *, exe=EXE, controls=None):
    # A bounded session leaves battery RAM untouched. Escape can end it early.
    process = subprocess.run([exe,mode,rom,str(frames)], env=env, input=controls, capture_output=True)
    trace = []
    for line in process.stderr.decode(errors="replace").splitlines():
        if not line.startswith('bloodnes-timing '):
            print(line, file=sys.stderr)
            continue
        f = Frame(*map(int,line.split()[1:]))
        if not (f.deadline <= f.sampled <= f.submit <= f.done and 0 <= f.pads <= 65535):
            raise ValueError(f'invalid timing record {f}')
        if f.fast or not f.presented:
            raise ValueError(f'fast-forward or failed presentation on frame {len(trace)+1}')
        trace.append(f)
    process.check_returncode()
    if not trace or len(trace)>frames:
        raise ValueError('missing or excess desktop frames')
    return trace, json.loads(process.stdout) if mode=='race' else None


def quantiles(values):
    values = sorted(values)
    return {name:round(values[ceil(q*len(values))-1]/1e6,4)
            for name,q in [('median',0.5),('p95',0.95),('p99',0.99),('max',1)]}


def summarize(trace):
    return dict(frames=len(trace),
                sample_to_submit_ms=quantiles(f.submit-f.sampled for f in trace),
                sample_to_present_return_ms=quantiles(f.done-f.sampled for f in trace),
                sample_lateness_ms=quantiles(f.sampled-f.deadline for f in trace),
                missed_deadlines=sum(f.done>f.deadline+f.period for f in trace),
                clock_resets=sum(a.deadline+a.period!=b.deadline for a,b in zip(trace,trace[1:])))


def verify(rom, trace, expected, env, output):
    if expected['frames']!=len(trace) or expected['halt']:
        raise ValueError(f'incomplete desktop run {expected}')
    with TemporaryDirectory() as tmp:
        pads = Path(tmp)/'race.bin'
        data = b''.join(f.pads.to_bytes(2,'little') for f in trace)
        pads.write_bytes(data)
        result = json.loads(subprocess.check_output(
            [EXE,'run',rom,str(len(trace)),Path(tmp)/'final.png',pads],env=env))
        if result!=expected:
            raise ValueError(f'headless replay {result} differs from desktop {expected}')
    if output:
        with output.open('xb') as file:
            file.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path)
    parser.add_argument('--output',type=Path,help='write a new two-pad binary movie after successful replay')
    parser.add_argument('--frames',type=int,help='finish automatically after this many frames')
    parser.add_argument('--dummy',action='store_true',help='benchmark both modes with SDL dummy drivers')
    args = parser.parse_args()
    # The attempt is written after the race and its replay. Try the file now,
    # while there is nothing to lose.
    if args.output:
        try:
            args.output.open('xb').close()
            args.output.unlink()
        except OSError as error:
            parser.error(f'choose a new output file: {error}')
    frames = args.frames if args.frames is not None else (180 if args.dummy else 10000000)
    if not 1<=frames<=10000000:
        parser.error('expected 1 to 10000000 frames')
    env = dict(os.environ,BLOODNES_TIMING='1')
    if args.dummy:
        env.update(SDL_VIDEO_DRIVER='dummy',SDL_AUDIO_DRIVER='dummy',SDL_RENDER_DRIVER='software')
    for mode in (['play','race'] if args.dummy else ['race']):
        trace, result = measure(mode,args.rom,frames,env)
        if args.dummy and len(trace)!=frames:
            raise ValueError('incomplete benchmark')
        if mode=='race':
            verify(args.rom,trace,result,env,args.output)
        print(json.dumps(dict(mode=mode,dummy=args.dummy,**summarize(trace),replay=result)),flush=True)


if __name__=='__main__':
    main()
