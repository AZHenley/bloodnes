"""Check exact checkpoint migration across processes, without writing any saves."""
import argparse
from functools import partial
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import zlib

from protocol import BOARDS, Bloodnes, probe, expect_error
from agent import EXE


def exercise(rom, reference=None):
    with Bloodnes(rom) as a, Bloodnes(rom, executable=reference or EXE) as b:
        inputs = [[120,0,0],[2,8,0],[120,0,0]]
        report = a.request('run', moves=inputs)
        if reference:
            assert b.request('run', moves=inputs) == report
            assert b.export_state() == a.export_state()
        initial = a.request('cpu', steps=173)
        snap = a.export_state()
        if reference:
            assert b.request('cpu', steps=173) == initial
            assert b.export_state() == snap
        assert b.import_state(snap) == initial
        assert b.export_state() == snap
        moves = [[13,65,129],[21,2,3],[9,0,0]]
        assert a.request('run', moves=moves) == b.request('run', moves=moves)
        assert a.export_state() == b.export_state()
        return initial['mapper']


def checked(body):
    return body + zlib.crc32(body).to_bytes(4, 'little')


def rejection(rom):
    rom.write_bytes(probe())
    with Bloodnes(rom) as nes:
        expect_error(nes, 'import', state='abcd#')
        expect_error(nes, 'import', state='A'*330000)
        snap = nes.export_state()
        assert snap.startswith(b'BNS2')
        # Earlier schemas ended before the mat shift register or OAM cursor.
        for version, n in [('25dd52e9',4), ('6323733f',44), ('ab4a174d',42), ('13a87339',40), ('5dc4142b',5)]:
            old = checked(snap[:4] + bytes.fromhex(version) + snap[8:-(4+n)])
            nes.import_state(old)
            assert nes.export_state() == snap
        assert probe()[16:80] not in snap
        nes.request('run', moves=[[4,5,6]])
        before = nes.export_state()
        # Invalid lengths, checksum, CPU, schema, boolean. Some corruptions
        # have a fresh checksum so the decoder must reject the contents.
        for data in [b'', snap[:-1], snap[:-4]+bytes(4), checked(snap[:-5]),
                     checked(snap[:-4]+b'x'), checked(snap[:12]+b'Q'+snap[13:-4]),
                     checked(snap[:4]+bytes(4)+snap[8:-4]),
                     checked(snap[:13]+b'\x03'+snap[14:-4]),
                     checked(snap[:21]+b'\x02'+snap[22:-4])]:
            try:
                nes.import_state(data)
            except ValueError:
                assert before == nes.export_state()
            else:
                raise AssertionError('Accepted an invalid state')
    other = bytearray(probe())
    other[300] ^= 1
    rom.write_bytes(other)
    with Bloodnes(rom) as nes:
        try:
            nes.import_state(snap)
        except ValueError:
            assert nes.request('status')['frame'] == 0
        else:
            raise AssertionError('Loaded a snapshot for a different cartridge')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, nargs='?')
    parser.add_argument('--jobs', type=int, default=6)
    parser.add_argument('--reference', type=Path, help='also compare power-on runs with a second build using the same state schema')
    args = parser.parse_args()
    check = partial(exercise, reference=args.reference.resolve() if args.reference else None)
    with tempfile.TemporaryDirectory() as directory:
        rom = Path(directory) / 'fixture.nes'
        rejection(rom)
        for mapper in BOARDS:
            rom.write_bytes(probe(mapper))
            assert check(rom) == mapper
        assert list(Path(directory).iterdir()) == [rom]
    print(f'PASS invalid state rejection, {len(BOARDS)} mapper fixtures and cross-process replay')
    if args.folder:
        files = [p for p in args.folder.rglob('*') if p.suffix.lower() in ('.nes','.zip')]
        assert files
        with ThreadPoolExecutor(args.jobs) as pool:
            boards = set(pool.map(check, files))
        print(f'PASS exact migration and replay on {len(files)} cartridges across {len(boards)} mappers')
