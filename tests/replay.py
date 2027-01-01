"""Test poll-based playback without any external ROM or movie."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import zlib

from protocol import Bloodnes, expect_error, probe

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

        # Capture three strobes in frame one and two more idle frames.
        frames=Path(tmp)/'frames.bin'
        for extra,mask in [([],b'\xa5\x46'),(['--unplugged'],b'\xa5\x00')]:
            frames.write_bytes(bytes.fromhex('a5 46 19 b1 00 00'))
            pads.unlink(missing_ok=True)
            cmd=[BINARY,'latches',rom,frames,pads,*extra]
            report=json.loads(subprocess.check_output(cmd))
            assert report['frames']==3 and report['input_frame']==1 and report['polls']==3
            assert pads.read_bytes()==mask*3
            assert subprocess.run(cmd,capture_output=True).returncode==1
            assert pads.read_bytes()==mask*3
            again=json.loads(subprocess.check_output([BINARY,'replay',rom,pads,'1','2',png,*extra]))
            assert report==again and report['ram']==zlib.crc32(bytes(1)+mask*3+bytes(2041))
        pads.unlink()
        for data in (b'',b'x'):
            frames.write_bytes(data)
            assert subprocess.run(cmd,capture_output=True).returncode==1 and not pads.exists()
        # run and test refuse a truncated file and extra arguments as well.
        for command in ('run','test'):
            for data,extra,code in [(b'\xa5\x46',[],0),(b'\xa5\x46\x19',[],1),(b'\xa5\x46',['--unplugged'],1)]:
                frames.write_bytes(data)
                r=subprocess.run([BINARY,command,rom,'2',png,frames,*extra],capture_output=True)
                assert r.returncode==code,f'{command}, {len(data)} bytes, {extra}: exit {r.returncode}'
        with Bloodnes(rom) as nes:
            action=[dict(frames=1,p1='A',unplugged=True)]
            expect_error(nes,'run',moves=[[1,0,'unplugged',0]])
            for other in [dict(p2='B'),dict(p3='A'),dict(mat=[1]),dict(paddle={}),dict(zapper={})]:
                try:
                    nes.run([dict(frames=1,unplugged=True,**other)])
                except ValueError:
                    pass
                else:
                    raise AssertionError('accepted two devices on port two')
            predictions=nes.predict([action,[dict(frames=1,p1='A',p2='B')]])
            assert predictions[0]!=predictions[1] and predictions[0]==nes.run(action)
            assert nes.ram()[1:7]==bytes([1,0])*3

        # A failed read or write names the file and the reason.
        lost=Path(tmp)/'missing'
        for reason,*args in [('No such file or directory','info',lost),
                             ('No such file or directory','bench',rom,lost),
                             ('No such file or directory','run',rom,'2',lost/'end.png'),
                             ('Is a directory','info',Path(tmp))]:
            r=subprocess.run([BINARY,*args],capture_output=True,text=True)
            assert (r.returncode,r.stderr)==(1,f'{args[-1]}: {reason}\n'),(args[0],r.stderr)

        data=bytes.fromhex('a5 46 19 b1')
        result=play(data,0)
        assert result['complete'] and not result['halt'] and result['polls']==2
        assert result['input_frame']==1 and result['frames']==3
        # The third read must be neutral on both ports.
        assert result['ram']==zlib.crc32(bytes(1)+data+bytes(2043)),result
        # A device or a pipe gets the same picture as a file and stays in place.
        pipe=Path(tmp)/'pipe'
        os.mkfifo(pipe)
        reader=os.open(pipe,os.O_RDONLY|os.O_NONBLOCK)
        for args in (['replay',rom,pads,'1','2'],['run',rom,'3']):
            png.write_bytes(bytes(9999))
            report=subprocess.check_output([BINARY,*args,png])
            for out in ('/dev/null',pipe):
                r=subprocess.run([BINARY,*args,out],capture_output=True)
                assert r.stdout==report,(args[0],str(out),r.stdout,r.stderr)
            assert pipe.is_fifo() and os.read(reader,65536)==png.read_bytes()
        os.close(reader)
        timeout=play(data*2,2)
        assert not timeout['complete'] and not timeout['halt'] and timeout['polls']==3
        assert timeout['frames']==1 and 0<result['last_cycle']<timeout['last_cycle']<1000
        # The report names the frame of the last pair, not the last frame.
        late=play(data*2,2,'5')
        assert late['frames']==5 and late['input_frame']==1,late
        play(b'',1)
        play(b'x',1)
        play(data,1,'0')
        image[16]=2
        rom.write_bytes(image)
        jam=play(data,2)
        assert jam['halt'] and not jam['complete'] and jam['polls']==jam['input_frame']==0
    print('PASS latch capture, unplugged port, poll-based controller playback, neutral tail, budget, invalid inputs and halt')


if __name__=='__main__':
    main()
