"""Compare legacy mapper 4 detection with explicit NES 2.0 HKROM headers."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zlib

from endings import single_member
from protocol import Bloodnes


def observe(path):
    with Bloodnes(path) as nes:
        start=nes.request('run',moves=[[1800,0,0]])
        assert not start['jammed'],f"halt at frame {start['frame']}"
        end=nes.request('run',moves=[[2,8,0],[1800,0,0]])
        assert not end['jammed'] and end['frame']==3602
        return start,end,nes.export_state()[14:-4]  # skip header identity and its checksum


def check(path):
    data=single_member(path,'.nes') if path.suffix.lower()=='.zip' else path.read_bytes()
    crc=zlib.crc32(data[16:])
    if crc not in (0x889129cb,0xd054ffb0) or data[4:7]!=bytes([16,32,66]):
        raise ValueError('expected a US HKROM cartridge')
    with TemporaryDirectory() as tmp:
        rom=Path(tmp)/'test.nes'
        # Change only metadata. The NES 2.0 control declares MMC6 and 1 KiB NVRAM.
        legacy=data[:7]+bytes(9)+data[16:]
        explicit=data[:7]+bytes([8,16,0,64])+bytes(5)+data[16:]
        rom.write_bytes(explicit)
        control=observe(rom)
        rom.write_bytes(legacy)
        assert observe(rom)==control,'legacy board detection disagrees with submapper 1'
        # Explicit submapper zero must retain the ordinary MMC3 behavior.
        rom.write_bytes(data[:7]+bytes([8])+bytes(8)+data[16:])
        with Bloodnes(rom) as nes:
            ordinary=nes.request('run',moves=[[1800,0,0]])
            assert ordinary!=control[0]
    print(f'PASS HKROM {crc:08X} matched explicit MMC6 through 3,602 frames')


if __name__=='__main__':
    if len(sys.argv)<2:
        raise SystemExit('usage: python3 tests/hkrom.py GAME.nes [GAME.zip ...]')
    for name in sys.argv[1:]:
        check(Path(name))
