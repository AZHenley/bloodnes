"""A minimal input diagnostic assembled directly from 6502 instructions."""
import base64
from pathlib import Path
import io
import os
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from agent import Bloodnes


BOARDS = (0,1,2,3,4,5,7,9,10,11,13,16,18,19,21,22,23,24,25,26,28,31,32,33,34,37,47,48,64,65,66,67,68,69,70,71,72,73,75,76,77,78,79,80,82,85,86,87,88,89,92,93,94,95,96,97,101,105,113,118,119,140,152,153,154,159,180,184,185,206,207,210,232)


def probe(mapper=0):
    # Loop until vblank. Latch both pads, store the eight bits of each port
    # in $01 and $02, then increment $00. No CHR or copyrighted assets.
    page=bytearray(8192)
    code=bytes.fromhex('2c 02 20 10 fb a9 01 8d 16 40 a9 00 8d 16 40 a2 08 '
                       'ad 16 40 4a 66 01 ad 17 40 4a 66 02 ca d0 f1 e6 00 4c 00 80')
    page[:len(code)]=code
    page[-6:]=b'\x00\x80'*3
    if mapper == 105:
        return b'NES\x1a'+bytes([16,0,144,96])+bytes(8)+page*32
    if mapper in (37,47):
        return b'NES\x1a'+bytes([16,32,(mapper&15)<<4,32])+bytes(8)+page*32+bytes(262144)
    return b'NES\x1a'+bytes([2,int(mapper in (77,119)),(mapper&15)<<4,mapper&240])+bytes(8)+page*4+bytes(8192 if mapper in (77,119) else 0)


def streamed_zip(cart,comment=b''):
    # zipfile leaves the local sizes at zero when its output cannot seek.
    parts=[]
    class Pipe(io.RawIOBase):
        def write(self,data):
            parts.append(bytes(data))
            return len(data)
    with zipfile.ZipFile(Pipe(),'w',zipfile.ZIP_DEFLATED) as archive:
        for name,data in [('Game/',b''),('Game/readme.txt',b'Press Start'),
                          ('__MACOSX/Game/._Game.nes',bytes(120)),('Game/Game.NES',cart)]:
            archive.writestr(name,data)
        archive.comment=comment
    return b''.join(parts)


def four_score(rom):
    # Sample 32 bits on each port, one byte at a time, then spin.
    image=bytearray(probe())
    code=bytearray.fromhex('a9 01 8d 16 40 a9 00 8d 16 40')
    for byte in range(4):
        code+=bytes.fromhex(f'a2 08 ad 16 40 4a 66 {byte:02x} ad 17 40 4a 66 {byte+4:02x} ca d0 f1')
    code+=bytes([0x4c,len(code),0x80])
    image[16:16+len(code)]=code
    rom.write_bytes(image)
    with Bloodnes(rom) as nes:
        for invalid in ([1,0,0,256,1],[1,0,0,0,256]):
            expect_error(nes,'run',moves=[invalid])
        steps=[dict(frames=1,p1='A',p2='Start',p3='Left+B',p4='Right+Select')]
        future=nes.predict([steps])[0]
        assert nes.run(steps)==future
        assert nes.ram()[:8]==bytes([1,66,8,255,8,132,4,255])


def preview(rom):
    # Play 440 Hz on pulse 1 while the last poll read a button on pad one or
    # the Zapper trigger. The input loop is the one above.
    image=bytearray(probe())
    loop=image[16:16+34]
    code=bytes.fromhex('a9 01 8d 15 40 a9 fd 8d 02 40 a9 00 8d 03 40')
    code+=loop+bytes.fromhex('ad 17 40 29 10 05 01 f0 02 a9 0f 09 b0 8d 00 40 4c 0f 80')
    image[16:16+len(code)]=code
    rom.write_bytes(image)
    with Bloodnes(rom) as nes:
        def tone():
            # The output filter settles during the first two frames.
            before=nes.export_state()
            samples=nes.pcm(5)[1600:]
            assert nes.export_state()==before
            return max(samples)-min(samples)>1000

        call=nes.request
        idle,held=dict(frames=3),dict(frames=3,p1='A')
        nes.run([idle])
        assert not tone()
        call('save',slot=0)
        state=base64.b64encode(nes.export_state()).decode()
        for step in (held,dict(frames=3,zapper=dict(x=0,y=240,trigger=True))):
            nes.run([idle,step])
            assert tone(),('the preview released',step)
            nes.run([step,idle])
            assert not tone(),('the preview still held',step)
        # Only a played step counts, and other commands leave it alone.
        end,_=nes.sample([held,idle],[1],until=[1,1])
        assert end['stopped'] and tone()
        nes.predict([[idle]])
        call('cpu',steps=1,moves=[[1,0,0]])
        assert tone()
        # A different machine state starts with nothing pressed.
        call('history',frames=1)
        for op,arguments in [('reset',{}),('restore',dict(slot=0)),('rewind',dict(frames=1)),('import',dict(state=state))]:
            nes.run([held])
            assert tone()
            call(op,**arguments)
            assert not tone(),op


def expect_error(nes,op,**arguments):
    before=nes.request('status')
    try:
        nes.request(op,**arguments)
    except ValueError as error:
        assert before==nes.request('status')
        return str(error)
    raise AssertionError((op,arguments))


def checks(rom):
    with Bloodnes(rom) as nes:
        call=nes.request
        original=nes.export_state()
        expect_error(nes,'sample',moves=[[2,0,0]])
        expect_error(nes,'sample',moves=[[2,0,0],[0,0,0]],watch=[10])
        assert original==nes.export_state()
        watch=[0,1,2,0x8000]
        reference=bytearray()
        for mask in [1,1,0,0,0]:
            end=call('run',moves=[[1,mask,0]],watch=watch)
            reference.extend(end['watched'])
        final=nes.export_state()
        nes.import_state(original)
        result,data=nes.sample([dict(frames=2,p1='A'),dict(frames=3)],watch)
        assert end==result and data==reference and final==nes.export_state()
        nes.import_state(original)
        result,data=nes.sample([dict(frames=10,p1='A')],watch,until=[0,256])
        assert result['stopped'] and len(data)==len(watch)*result['frame']<40
        assert data[-4:]==bytes(result['watched'])
        nes.import_state(original)
        assert call('cpu',steps=1,pc=32768)['cycles']==7
        assert call('cpu',steps=1)['cycles']==11
        nes.run([dict(frames=3)])
        assert nes.ram()[0]==2
        saved=call('save',slot=3)
        assert call('history')==dict(capacity=0,available=0)
        expect_error(nes,'rewind',frames=1)
        expect_error(nes,'history',frames=601)
        call('history',frames=3)
        call('run',moves=[[1,3,0]])
        origin=nes.export_state()
        call('run',moves=[[1,5,0],[2,8,1]])
        future=nes.export_state()
        call('predict',paths=[[[10,2,1]]])
        for args in ({},{'steps':0},{'steps':1000001},{'steps':1,'limit':None},
                     {'steps':1,'limit':0},{'steps':1,'limit':1025}):
            expect_error(nes,'dmc_trace',**args)
        assert call('dmc_trace',steps=1000)['events'][0]['cycles']==call('status')['cycles']
        assert future==nes.export_state()
        assert call('history')['available']==3
        expect_error(nes,'rewind',frames=4)
        call('rewind',frames=3)
        assert origin==nes.export_state()
        call('run',moves=[[1,5,0],[2,8,1]])
        assert future==nes.export_state()
        call('rewind',frames=2)
        call('run',moves=[[1,64,0]])
        assert call('history')['available']==2
        call('rewind',frames=2)
        assert origin==nes.export_state()
        call('run',moves=[[1,4,0]])
        call('cpu',steps=1)
        assert call('history')['available']==0
        call('run',moves=[[1,5,0]])
        call('restore',slot=3)
        assert call('history')['available']==0
        expect_error(nes,'run',moves=[[9,1,2],[0,0,0]])
        expect_error(nes,'predict',paths=[[[3,1,0]],[[1,256,1]]])
        expect_error(nes,'run',moves=[[3601,0,0]])
        # One-frame steps reach the step limit long before the frame budget.
        assert call('predict',paths=[[[1,0,0]]*256])[0]['frame']==call('status')['frame']+256
        for op,arguments in [('run',dict(moves=[[1,0,0]]*257)),('predict',dict(paths=[[[1,0,0]]*257]))]:
            message=expect_error(nes,op,**arguments)
            assert '256 steps' in message,message
        for invalid in ([1,0,1,0],[1,0,0,4096],[1,0,1,0,0,1],[1,0,0,256,0,1],[1,0,0,0,241,1],
                        [1,0,0,0,0,2],[1,0,0,0,0,0,0],
                        [1,0,'paddle',161,0],[1,0,'paddle',80,2],[1,0,'paddle',0]):
            expect_error(nes,'run',moves=[invalid])
        expect_error(nes,'cpu',steps=999999999)
        expect_error(nes,'restore',slot=2)
        expect_error(nes,'read',address=65535,size=2)
        expect_error(nes,'run',moves=[[1,0,0]],until=[1,-1])
        assert nes.image()[:8]==b'\x89PNG\r\n\x1a\n'
        baseline=nes.ram()
        for base in range(0,256,64):
            paths=[[[1,v,255-v]] for v in range(base,base+64)]
            result=call('predict',paths=paths,watch=[1,2])
            assert [r['watched'] for r in result]==[p[0][1:] for p in paths]
        assert nes.ram()==baseline and call('status')==saved
        choices=[[dict(frames=20,p1='A+Right',p2='B')],[dict(frames=1),dict(frames=4,p1='A')]]
        args=dict(watch=[0,1,2],until=[1,129])
        candidates=nes.predict(choices,**args)
        assert candidates[0]['stopped'] and candidates[0]['watched']==[3,129,2]
        assert not candidates[1]['stopped']
        assert candidates==nes.predict(choices[::-1],**args)[::-1]
        for path,want in zip(choices,candidates):
            assert call('restore',slot=3)==saved
            assert nes.run(path,**args)==want
        for moves in ([], [[2,0,0]], [[1,0,0],[1,1,1]], [[1,256,0]]):
            expect_error(nes,'cpu',steps=100,moves=moves)
        held = call('cpu',steps=50000,until=[0,256],moves=[[1,129,66]],watch=[1,2])
        assert held['stopped'] and held['watched']==[129,66]
        released = call('cpu',steps=50000,until=[0,256],watch=[1,2])
        assert released['stopped'] and released['watched']==[0,0]


def exited(rom):
    # The emulator can be gone before a request is written. Its end of file
    # shows that without collecting the process.
    for asks in (True,False):
        nes=Bloodnes(rom)
        try:
            with nes:
                nes.proc.kill()
                assert nes.proc.stdout.read()==''
                if asks:
                    nes.request('status')
        except RuntimeError as error:
            assert str(error)==('No reply from Bloodnes' if asks else 'Bloodnes exited with code -9')
        else:
            raise AssertionError('missed the exit')
        assert nes.proc.returncode==-9 and nes.proc.stdout.closed


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        rom=Path(td)/'probe.nes'
        four_score(rom)
        preview(rom)
        rom.write_bytes(probe())
        checks(rom)
        exited(rom)
        # Power-on RAM is recorded in the snapshot and survives a soft reset.
        for mode,pattern in [('zero',bytes(8)),('ones',bytes([255])*8),('striped',bytes(4)+bytes([255])*4)]:
            with Bloodnes(rom,env=dict(os.environ,BLOODNES_POWER_RAM=mode)) as nes:
                assert nes.ram()==pattern*256
                state=nes.export_state()
                nes.request('reset')
                assert nes.ram()==pattern*256
            with Bloodnes(rom,env=dict(os.environ,BLOODNES_POWER_RAM='zero')) as nes:
                nes.import_state(state)
                assert nes.ram()==pattern*256
        # An early PPUADDR pair reaches $2108 only if the PPU is already running.
        data=bytearray(probe())
        code=bytes.fromhex('a9 21 8d 06 20 a9 08 8d 06 20 a9 5a 8d 07 20 4c 0f 80')
        data[16:16+len(code)]=code
        rom.write_bytes(data)
        for mode in ('ready','reset'):
            with Bloodnes(rom,env=dict(os.environ,BLOODNES_POWER_PPU=mode)) as nes:
                nes.request('cpu',steps=20)
                assert (nes.request('nametables')[0x108]==0x5a)==(mode=='ready')
        # Write two distinct DAC values, then halt. A trace cannot affect the live CPU.
        data=bytearray(probe())
        code=bytes.fromhex('a9 25 8d 11 40 a9 42 8d 11 40 02')
        data[16:16+len(code)]=code
        rom.write_bytes(data)
        with Bloodnes(rom) as nes:
            before=nes.export_state()
            trace=nes.request('dmc_trace',steps=10,limit=3)
            assert trace['jammed'] and not trace['truncated'] and trace['steps']==5
            assert [(e['cycles'],e['dac']) for e in trace['events']]==[(7,0),(13,37),(19,66)]
            short=nes.request('dmc_trace',steps=10,limit=2)
            assert short['truncated'] and not short['jammed'] and short['events']==trace['events'][:2]
            assert before==nes.export_state()
        # A ZIP with other files around the cartridge starts the same machine.
        rom.write_bytes(probe())
        with Bloodnes(rom) as nes:
            loose=nes.export_state()
        rom.write_bytes(streamed_zip(probe()))
        with Bloodnes(rom) as nes:
            assert loose==nes.export_state()
        # The signature in a valid comment is not the archive footer.
        for comment in (b'PK\x05\x06'+bytes(18),b'PK\x05\x06'+bytes(32)):
            rom.write_bytes(streamed_zip(probe(),comment))
            with Bloodnes(rom) as nes:
                assert loose==nes.export_state()
        for mapper in BOARDS:
            rom.write_bytes(probe(mapper))
            with Bloodnes(rom) as nes:
                path=[dict(frames=5,p1='Start+A')]
                forecast=nes.predict([path],watch=[0,1])[0]
                assert forecast==nes.run(path,watch=[0,1])
                assert forecast['watched']==[4,9]
        assert list(Path(td).iterdir())==[rom]
    print(f'PASS native agent tests: all 256 pad masks, checkpoints, predictions, breakpoints and {len(BOARDS)} boards')
