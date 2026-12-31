"""Test poll-based playback without any external ROM or movie."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import zlib

from protocol import probe

BINARY=Path(__file__).resolve().parents[1]/'bin/bloodnes'


def main():
    with TemporaryDirectory() as tmp:
        rom,pads,png=(Path(tmp)/s for s in ['poll.nes','pads.bin','end.png'])
        # Read both controllers three times in one frame, then spin.
        image=bytearray(probe())
        code=bytearray()
        for addr in (1,3,5):
            code+=bytes.fromhex('a9 01 8d 16 40 a9 00 8d 16 40 a2 08 '
                                f'ad 16 40 4a 66 {addr:02x} ad 17 40 4a 66 {addr+1:02x} ca d0 f1')
        code+=bytes([0x4c,len(code),0x80])
        image[16:16+len(code)]=code
        rom.write_bytes(image)

        def play(data,expected,limit='1'):
            pads.write_bytes(data)
            png.unlink(missing_ok=True)
            r=subprocess.run([BINARY,'replay',rom,pads,limit,'2',png],capture_output=True)
            assert r.returncode==expected,(r.returncode,r.stdout,r.stderr)
            if expected!=1:
                assert png.read_bytes().startswith(b'\x89PNG')
                return json.loads(r.stdout)
            assert not png.exists()

        data=bytes.fromhex('a5 46 19 b1')
        result=play(data,0)
        assert result['complete'] and not result['halt'] and result['polls']==2
        assert result['input_frame']==1 and result['frames']==3
        # The third read must be neutral on both ports.
        assert result['ram']==zlib.crc32(bytes(1)+data+bytes(2043)),result
        timeout=play(data*2,2)
        assert not timeout['complete'] and not timeout['halt'] and timeout['polls']==3
        assert timeout['frames']==1 and 0<result['last_cycle']<timeout['last_cycle']<1000
        play(b'',1)
        play(b'x',1)
        play(data,1,'0')
        image[16]=2
        rom.write_bytes(image)
        jam=play(data,2)
        assert jam['halt'] and not jam['complete'] and jam['polls']==0
    print('PASS poll-based controller playback, neutral tail, budget, invalid inputs and halt')


if __name__=='__main__':
    main()
