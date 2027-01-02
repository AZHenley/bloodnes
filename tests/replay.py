"""Test poll-based playback without any external ROM or movie."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import zlib

from protocol import Bloodnes, expect_error, probe

BINARY=Path(__file__).resolve().parents[1]/'bin/bloodnes'


def status():
    """Check the text and the reset requests that test reads from $6000."""
    with TemporaryDirectory() as tmp:
        rom=Path(tmp)/'status.nes'

        def test(code,frames,block=b''):
            image=bytearray(probe())
            image[16:16+len(code)]=code
            image[16+4096:16+4096+len(block)]=block
            rom.write_bytes(image)
            r=subprocess.run([BINARY,'test',rom,frames],capture_output=True,text=True)
            return json.loads(r.stdout)['result'],r.stderr

        # Copy three pages from $9000 to $6000. The verdict ends a long text.
        copy=bytes.fromhex('a2 00 bd 00 90 9d 00 60 bd 00 91 9d 00 61 bd 00 92 9d 00 62 e8 d0 eb f0 fe')
        text='-'*600+' Failed #2'
        result,shown=test(copy,'3',b'\x02\xde\xb0\x61'+text.encode())
        assert result==2 and shown==text+'\n',f'{len(shown)-1} of {len(text)} characters'
        # Wait some frames, then ask for reset until the last boot, counted in $10.
        # The old request stays in place while the program waits after a reset.
        for boots,wait in [(2,20),(3,1),(2,70),(2,85)]:
            code=bytes.fromhex(f'a2 {wait:02x} 2c 02 20 10 fb ca d0 f8 a9 de 8d 01 60 a9 b0 8d 02 60 a9 61 8d 03 60 '
                               f'a9 80 8d 00 60 e6 10 a5 10 c9 {boots:02x} b0 07 a9 81 8d 00 60 30 fe '
                               'a9 00 8d 00 60 f0 fe')
            result,_=test(code,'350')
            assert result==0,f'result {result} after {boots-1} reset requests'
    print('PASS long status text and repeated reset requests')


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
    status()
