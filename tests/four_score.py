"""Check Four Score detection and button placement with a local Allpads r8."""
from hashlib import sha256
from pathlib import Path
import sys

from protocol import Bloodnes

if __name__=='__main__':
    rom=Path(sys.argv[1])
    if sha256(rom.read_bytes()).hexdigest()!='7f1bfeb011cb647ba094a3f08a443d8b0db90aa9402f8279e90df40a20390c75':
        sys.exit('Expected allpads-r8/allpads.nes')
    with Bloodnes(rom) as nes:
        detected=nes.run([dict(frames=300,p3='')])
        assert detected['image_crc']==1412938750
        empty=nes.run([dict(frames=10,p1='A',p3=''),dict(frames=30,p3='')])
        assert empty['image_crc']==534162912
        snap=nes.export_state()
        paths=[[dict(frames=10,p3='A',p4='Left+B')],
               [dict(frames=10,p1='A',p2='Left+B',p3='')]]
        extra,first=nes.predict(paths)
        assert extra['image_crc']==1704123553 and first['image_crc']==3610351549
        assert nes.run(paths[0])==extra
        nes.import_state(snap)
        assert nes.run(paths[1])==first
    print('PASS Allpads r8 detection, independent Four Score inputs and replay')
