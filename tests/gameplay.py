"""Input-only smoke tests. Run with user-owned cartridges in the given order."""
from pathlib import Path
import json,subprocess,sys,tempfile

SCRIPTS = [
    [(200,202,8),(380,382,8),(480,482,1),(500,502,1),(525,528,4),
     (548,551,4),(571,574,4),(610,613,8),(770,773,8),(1050,1160,16),
     (1161,1300,64),(1310,1480,16)],
    [(150,153,8),(290,293,128),(330,333,8),(670,1550,128),
     (720,1300,2),(790,810,1),(890,925,1),(1040,1080,1),(1160,1200,1)],
]


def controls(script, frames):
    data=bytearray(frames*2)
    for first,last,bits in script:
        for i in range(first-1,min(last,frames)):
            data[i*2] |= bits
    return data


if __name__=='__main__':
    if len(sys.argv) != 4:
        sys.exit('usage: python3 tests/gameplay.py Zelda.zip MegaMan.zip OUTPUT_DIR')
    folder=Path(sys.argv[3])
    folder.mkdir(parents=True,exist_ok=True)
    for index,rom in enumerate(sys.argv[1:3]):
        pad=folder/f'{index}.inputs'
        pad.write_bytes(controls(SCRIPTS[index],1500))
        for n in [420,1170,1500]:
            png=folder/f'{index}-{n}.png'
            cmd=['bin/bloodnes','run',rom,str(n),png,pad]
            result=json.loads(subprocess.check_output(cmd))
            assert not result['halt'] and result['frames']==n
            print(index,result,flush=True)
