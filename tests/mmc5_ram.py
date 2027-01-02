"""Check every displayed bank in the local mmc5ramsize diagnostics."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from agent import Bloodnes

# Each cell shows the lowest register value that reached the same byte.
# FF indicates an undriven bus. Legacy headers use a 64 KiB superset.
LAYOUTS = {
    'ines1': range(8),
    'ines2_0': [255]*8,
    'ines2_1': [0]*4 + [255]*4,
    'ines2_2': [0,1,0,1] + [255]*4,
    'ines2_2u1': [0]*4 + [4]*4,
    'ines2_4': [0,1,2,3] + [255]*4,
    'ines2_8': range(8),
    'ines2_16': range(16),
}


def report(nes):
    data = nes.request('nametables')
    assert bytes(data[132:150]) == b'MMC5 RAM SIZE TEST'
    for row in range(10,26):
        for column in range(4,28,3):
            i = row*32 + column
            high, low = data[i:i+2]
            assert 0xa0 <= high <= 0xaf and 0xa0 <= low <= 0xaf
            yield (high & 15)*16 + (low & 15)


def check(root):
    count = 0
    for power in ('s','u'):
        for name, pages in LAYOUTS.items():
            if power == 'u' and name == 'ines2_2u1':
                continue
            path = root/f'mmc5ramsize_{power}_{name}.nes'
            with Bloodnes(path) as nes:
                nes.run([dict(frames=100)])
                cells = list(report(nes))
                assert len(cells) == 128
                for i, actual in enumerate(cells):
                    expected = pages[i % len(pages)]
                    if actual != expected:
                        raise AssertionError(f'{path.name} bank {i}: {actual} != {expected}')
                count += 1
    print(f'PASS {count} MMC5 reports, {128*count} bank selections')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, nargs='?',
                        default=Path.home()/'Dropbox/ROMs/NES/Hardware/mmc5ramsize')
    check(parser.parse_args().root)
