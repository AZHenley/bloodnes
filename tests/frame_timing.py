# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.6.0"]
# ///
"""Compare NTSC frame cadence with the pinned test-mode 1 MHz Sigrok capture."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from dac import SWEEPS, read_blocks
from protocol import Bloodnes, probe

# 945/44 MHz master clock, divided by 12 for the CPU.
CPU_HZ=945e6/44/12


def period(blocks):
    # The test ROM writes one DAC combination per NMI. Detect the large
    # step when triangle phase wraps every 16 updates, without assuming a
    # sample count per frame. Small steps may be obscured by ADC noise.
    edges=np.flatnonzero(np.diff(blocks)>0.105)+1
    if len(edges)<2000:
        raise ValueError("Too few transitions for the expected sweep")
    edges=edges[np.r_[True,np.diff(edges)>20]]
    gaps=np.diff(edges)
    typical=np.median(gaps)
    strides=np.rint(gaps/typical).astype(int)
    if len(edges)<2000 or np.any((strides<1)|(strides>2)):
        raise ValueError('Missing or ambiguous triangle rollovers')
    frames=np.r_[0,np.cumsum(strides)]*16
    if frames[-1]!=32736:
        raise ValueError('Capture does not cover the expected sweep')
    samples=edges*128
    slope,offset=np.polyfit(frames,samples,1)
    residual=np.max(abs(samples-(frames*slope+offset)))
    if residual>256:
        raise ValueError('Transition drift exceeds two acquisition blocks')
    print(f'{len(edges)} rollovers across {frames[-1]} frames, peak fit residual {residual:.1f} us')
    return slope


def measure(path,render,count):
    # Enable background rendering or leave it off. A three-cycle loop
    # bounds endpoint uncertainty. Start after six frames to avoid the
    # partial initial frame.
    data=bytearray(probe())
    data[16:24]=bytes([0xa9,8 if render else 0,0x8d,1,0x20,0x4c,5,0x80])
    path.write_bytes(data)
    with Bloodnes(path) as nes:
        start=nes.run([dict(frames=6)])
        stop=start
        remaining=count
        while remaining:
            span=min(remaining,3600)
            stop=nes.run([dict(frames=span)])
            remaining-=span
    cycles=stop['cycles']-start['cycles']
    dots=count*341*262-(count//2 if render else 0)
    if stop['jammed'] or stop['frame']!=count+6 or abs(3*cycles-dots)>8:
        raise ValueError(f'Frame timing mismatch, {cycles} CPU clocks for {dots} dots')
    return 1e6*cycles/count/CPU_HZ


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tnd',type=Path,help='second .sr file used by tests/dac.py')
    args=parser.parse_args()
    measured=period(read_blocks(args.tnd,SWEEPS[1][-1]))
    with TemporaryDirectory() as folder:
        path=Path(folder)/'clock.nes'
        rendered=measure(path,True,32736)
        blank=measure(path,False,32736)
    ppm=1e6*(rendered/measured-1)
    print(f'Capture {measured:.5f} us/frame, rendering {rendered:.5f}, blank {blank:.5f}, delta {ppm:+.2f} ppm')
    # A coarse drift guard for this capture, independent of the dot tests.
    return 0 if abs(ppm)<100 else 1


if __name__=='__main__':
    raise SystemExit(main())
