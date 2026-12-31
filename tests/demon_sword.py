# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.6.0", "pillow==13.0.0"]
# ///
"""Trace the US Demon Sword vblank status read under three CPU/PPU alignments."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from compatibility import MOVES, soak_moves
from endings import cartridges
from explore import Bloodnes, EXE
from player_fixture import build

CART = 'c408dd19ca49e55173ff2c491868f437d8100671f7b9646ee20e3204e0ba216f'


def dot_probe(folder):
    main = folder/'src/main.blood'
    text = main.read_text()
    marker = '        if !configure_cpu(mut machine)'
    if text.count(marker)!=1:
        raise ValueError('inspect power-on path before inserting the dot probe')
    main.write_text(text.replace(marker,'''        let phase=std.num.parse_u64(std.os.env("PROBE_DOT") ?? "0") ?? 0
        machine.bus.video.dot+=phase.to_u16()
        machine.bus.video.ticks+=phase
'''+marker))


def trace(rom, exe):
    with Bloodnes(rom,executable=exe) as nes:
        nes.request('run',moves=[[180,0,0],[2,8,0],[9,0,0]])
        end = nes.request('predict',paths=[[[1,0,0]]])[0]
        state = nes.request('cpu',steps=10000,pc=0xdc85)
        if not state['stopped'] or state['frame']!=191:
            raise ValueError('missed status loop')
        # Two instructions take seven CPU cycles per full iteration.
        dots = (240-state['line'])*341+300-state['dot']
        nes.request('cpu',steps=2*(dots//21))
        for _ in range(12):
            state = nes.request('cpu',steps=1)
            if state['line']==241 and state['pc']==0xdc88:
                last = state['dot'],state['a'] & 128
                break
        else:
            raise ValueError('missed final status read')
        if state['frame']==191:
            state = nes.request('cpu',steps=1)
        if state!=end:
            raise ValueError('instruction stepping diverged from predicted frame')
        return last


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--include',type=Path)
    parser.add_argument('--core',type=Path,action='append')
    args = parser.parse_args()
    if args.core and not args.include:
        parser.error('--core requires --include')
    rom = cartridges(args.roms).get(CART)
    if not rom:
        parser.error('missing US Demon Sword cartridge')
    os.environ.update(BLOODNES_REGION='ntsc',BLOODNES_POWER_RAM='zero',
                      BLOODNES_POWER_PALETTE='measured',BLOODNES_LXA='FF')
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        exe = build(folder,dot_probe)
        if args.core:
            from differential import core_hosts, exercise
            hosts = list(core_hosts(args,folder))
            steps = [dict(moves=[[180,0,0]]+MOVES)]
            steps += [dict(moves=soak_moves(i,60)) for i in range(12)]
        for phase,expected in enumerate([(1,0),(8,128),(9,128)]):
            os.environ['PROBE_DOT'] = str(phase)
            actual = trace(rom,exe)
            if actual!=expected or (phase==0 and actual!=trace(rom,EXE)):
                raise ValueError(f'phase {phase} got {actual}, expected {expected}')
            print(f'Extra dots {phase}, read ends at 241/{actual[0]}, vblank {bool(actual[1])}')
            if args.core:
                result = exercise(rom,dict(steps=steps),hosts,exe,2,every_step=True)
                if result['status']!='COMPARED' or len(result['samples'])!=13:
                    raise ValueError('incomplete comparison')
                for sample in result['samples']:
                    print(sample['frame'],*[x['error'] for x in sample['cores']])


if __name__=='__main__':
    main()
