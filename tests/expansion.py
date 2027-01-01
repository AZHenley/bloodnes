"""Measure Brad Smith's local nes-audio-tests diagnostics through the agent."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from agent import Bloodnes

# Test sequences from bbbradsmith/nes-audio-tests at 99ef107f.
PROBES = {
    'db_5b': '3469cecd0340c375583de68c6835376f363af9a5c8cbd3c9dc3122cc15d4c38f',
    'db_n163': '45ba1ee1bc1038e9329514e85e564e012b10a12c8704a33c416a63d95e988efd',
    'db_vrc6a': 'b3df3f9b8bf5c76a33dde96d57158e09ee96452235cccf62f1c3b4ed6fc95952',
    'db_vrc6b': 'dc65c718e8b065c5e3bfda5dcf2ea2c912f0731d5ca60793e673582e6e8dfe6e',
}


def frequency(samples):
    edges = [i for i in range(1,len(samples)) if samples[i-1] <= 0 < samples[i]]
    assert len(edges) > 100, 'missing tone'
    return 48000 * (len(edges)-1) / (edges[-1]-edges[0])


def measure(nes, advance):
    nes.run([dict(frames=advance)])
    state = nes.export_state()
    pcm = nes.pcm(25)
    assert nes.export_state() == state and nes.pcm(25) == pcm
    nes.run([dict(frames=1)])
    nes.import_state(state)
    assert nes.pcm(25) == pcm
    # Let the DC blocker settle after switching from silent stepping.
    return pcm[3000:]


def check(path):
    assert sha256(path.read_bytes()).hexdigest() == PROBES[path.stem], path
    with Bloodnes(path) as nes:
        for bad in (0,31,-1,'2'):
            try:
                nes.pcm(bad)
            except ValueError:
                continue
            raise AssertionError('accepted invalid preview length')
        native = measure(nes,360)
        quiet = measure(nes,120)
        cart = measure(nes,60)
        assert not any(quiet)
        expected = 1789773/(254*16)
        namco = path.stem == 'db_n163'
        # N163 plays a 16-sample square at pitch register 3867.
        target = 1789773*3867/(15*65536*16) if namco else expected
        assert abs(frequency(native)-expected) < 0.1
        assert abs(frequency(cart)-target) < 0.1
        ratio = (max(cart)-min(cart))/(max(native)-min(native))
        # The N163 unspecified resistor defaults to a 12 dB boost. The 5B
        # probe uses volume 12, 1.3 dB below the APU on hardware.
        decibels = {'db_n163': 12, 'db_5b': -1.3}.get(path.stem,0)
        assert abs(ratio/10**(decibels/20)-1) < 0.05, ratio
        print(f'PASS {path.stem} APU {frequency(native):.2f} Hz, cartridge '
              f'{frequency(cart):.2f} Hz, peak-to-peak ratio {ratio:.3f}')
        return cart


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path, nargs='?',
                        default=Path.home()/'Dropbox/ROMs/NES/Audio-Hardware')
    root = parser.parse_args().root
    pcm = {name: check(root/(name+'.nes')) for name in PROBES}
    assert pcm['db_vrc6a'] == pcm['db_vrc6b'], 'swapped address lines changed samples'
