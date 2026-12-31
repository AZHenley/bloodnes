"""Drive the desktop race loop through two virtual SDL gamepads."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from protocol import probe
from race import measure, verify, summarize

ROOT = Path(__file__).resolve().parents[1]


def build(folder):
    shutil.copytree(ROOT/'src',folder/'src')
    shutil.copy(ROOT/'package.blood',folder)
    (folder/'.cache').mkdir()
    shutil.copytree(ROOT/'.cache/include',folder/'.cache/include')
    (folder/'host').mkdir()
    shutil.copy(ROOT/'host/desktop.c',folder/'host/player.c')
    shutil.copy(ROOT/'tests/virtual_pads.c',folder/'host/desktop.c')
    env = dict(os.environ,BLOOD_TOOLCHAIN='0.0.25',
               PATH=str(ROOT/'.blood/toolchain')+os.pathsep+os.environ['PATH'])
    subprocess.run(['blood','build','bloodnes.main','--release','--opt','3','-o','runner'],
                   cwd=folder,env=env,check=True)
    return folder/'runner'


def clean(mask):
    if mask & 48 == 48:
        mask &= ~48
    if mask & 192 == 192:
        mask &= ~192
    return mask


def play(exe, rom, controls, region):
    env = dict(os.environ,BLOODNES_TIMING='1',BLOODNES_REGION=region,SDL_VIDEODRIVER='dummy',
               SDL_AUDIO_DRIVER='dummy',SDL_RENDER_DRIVER='software',SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS='1')
    trace, result = measure('race',rom,len(controls)//2,env,exe=exe,controls=controls)
    actual = b''.join(f.pads.to_bytes(2,'little') for f in trace)
    expected = bytes(map(clean,controls))
    if len(actual)!=len(expected):
        raise ValueError('truncated controller recording')
    for i,(a,b) in enumerate(zip(actual,expected)):
        if a!=b:
            raise ValueError(f'frame {i//2+1} pad {i%2+1} got {a}, expected {b}')
    verify(rom,trace,result,env,None)
    print(f'PASS {region} desktop masks and headless replay',summarize(trace),flush=True)
    return trace, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roms',type=Path,help='also drive the Super Mario Bros. flagpole test')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        exe = build(folder)
        rom = folder/'pads.nes'
        rom.write_bytes(probe())
        stream = bytes(b for i in range(256) for b in [i,255-i])
        for region in ('ntsc','pal'):
            trace,_ = play(exe,rom,stream,region)
            # This diagnostic never enables rendering, so NTSC has no short frames.
            expected = 89342*176000//945 if region=='ntsc' else 106392*10000000000//53203425
            if any(f.period not in (expected,expected+1) for f in trace):
                raise ValueError('unexpected desktop frame period')
        if args.roms:
            from speedrun import flagpole_pads
            from endings import inputs, cartridges
            case = next(c for c in json.loads((ROOT/'tests/endings.json').read_text()) if c['movie']=='1715.zip')
            rom = cartridges(args.roms)[case['cart_sha256']]
            source = inputs(case,ROOT/'.cache/endings/inputs',False)[::2]
            masks = flagpole_pads(source,1297)
            trace,result = play(exe,rom,bytes(v for mask in masks for v in (mask,0)),'ntsc')
            if result['video']!=141872084 or not any(f.period<16639200 for f in trace):
                raise ValueError('expected World 1-2 transition with short rendering frames')


if __name__=='__main__':
    main()
