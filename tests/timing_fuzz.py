"""Compare optimized frames to individual CPU instructions, APU clocks and PPU dots.

Example: python3 tests/timing_fuzz.py --seed 0 --cases 256 --frames 5
Each seed makes a mixed program and one built around interrupts. Reproduce
a reported seed with --seed N --cases 1 and the same region and frame
budget and mapper option. Generated cartridges live only in the temporary build directory.
Both sides share instruction semantics and device logic, so agreement checks
timing optimizations. Hardware accuracy needs separate measurements.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from random import Random
import shutil
import subprocess
from tempfile import TemporaryDirectory

import protocol

ROOT=Path(__file__).resolve().parents[1]
BOARDS=(0,1,2,4,4,5,19,24,0,4,3,7,118,119,9,10)
EXPANSION={4:[0xc000,0xc001,0xe000,0xe001,0xa000],
           5:[0x5203,0x5204,0x5205,0x5206,0x5105],
           19:[0x4800,0x5000,0x5800,0xf800],
           32:[0x8000,0x9000,0xa000,*range(0xb000,0xb008)],
           69:[0xc000,0xe000],
           75:[0x8000,0x9000,0xa000,0xc000,0xe000,0xf000],
           24:[0x9000,0x9001,0x9002,0x9003,0xa000,0xa001,0xa002,0xb000,0xb001,0xb002]}
CHR_RAM={2,7,13,28,71,105,180,232}
# Oeka Kids latches a CHR bank from nametable addresses. Ordinary clocks skip
# those of sprite fetches, so that latch differs from the per-dot reference.
ALL_BOARDS=tuple(x for x in protocol.BOARDS if x!=96)


def scanline(v): return (0xc000,v&7),(0xc001,0),(0xe001,0)
def nibbles(high,control): return lambda v:((0xf000,v&15),(high,v>>4),(control,3|v&4))
def fcg(v): return (0x800a,0),(0x800b,v),(0x800c,0),(0x800a,1)
def bits(address,value): return ((address,128),*((address,value>>i&1) for i in range(5)))


# Writes that start each cartridge's counter and that acknowledge it.
# The NES-EVENT timer stops on bit 4 of $A000 and restarts without it.
COUNTERS={**dict.fromkeys((4,37,47,64,118,119),(scanline,((0xe000,0),(0xe001,0)))),
          5:(lambda v:((0x5203,v),(0x5204,128)),()),
          **dict.fromkeys((16,153,159),(fcg,((0x800a,0),))),
          18:(lambda v:((0xe000,v&15),(0xe001,v>>4),(0xe002,0),(0xe003,0),(0xf000,0),(0xf001,1|v&14)),
              ((0xf001,0),)),
          19:(lambda v:((0x5000,v),(0x5800,255)),((0x5800,0),)),
          21:(nibbles(0xf002,0xf004),((0xf006,0),)),
          23:(nibbles(0xf001,0xf002),((0xf003,0),)),
          25:(nibbles(0xf002,0xf001),((0xf003,0),)),
          24:(lambda v:((0xf000,v),(0xf001,3|v&4)),((0xf002,0),)),
          26:(lambda v:((0xf000,v),(0xf002,3|v&4)),((0xf001,0),)),
          48:(lambda v:((0xc000,255-(v&7)),(0xc001,0),(0xc002,0)),((0xc003,0),(0xc002,0))),
          65:(lambda v:((0x9005,0),(0x9006,v),(0x9004,0),(0x9003,128)),((0x9003,0),)),
          67:(lambda v:((0xd800,0),(0xc800,0),(0xc800,v),(0xd800,16)),((0x8000,0),)),
          69:(lambda v:((0x8000,14),(0xa000,v),(0x8000,15),(0xa000,0),(0x8000,13),(0xa000,129)),
              ((0x8000,13),(0xa000,0))),
          73:(lambda v:((0x8000,v&15),(0x9000,v>>4),(0xa000,15),(0xb000,15),(0xc000,3|v&4)),((0xd000,0),)),
          82:(lambda v:((0x7efd,v&7),(0x7efe,0),(0x7efe,3)),((0x7eff,0),)),
          85:(lambda v:((0xe010,v),(0xf000,3|v&4)),((0xf010,0),)),
          105:(lambda v:bits(0xa000,v&15),bits(0xa000,16)+bits(0xa000,0))}


def program(seed,pal=False,mapper=None):
    rng=Random(seed)
    board=BOARDS[seed%len(BOARDS)] if mapper is None else mapper
    page=bytearray(rng.randbytes(8192))
    code=bytearray()

    def absolute(op,addr):
        code.extend((op,addr&255,addr>>8))

    def write(addr,value):
        code.extend((0xa9,value))
        absolute(0x8d,addr)

    # NMI and IRQ acknowledge the APU and change the byte polled in the wait.
    # The last 8 KiB window remains fixed. Never overwrite the vectors.
    handler=bytearray.fromhex('48 e6 40 ad 15 40 a9 00 8d 10 40')
    if board==4:
        handler.extend(bytes.fromhex('8d 00 e0'))
    if board==5:
        handler.extend(bytes.fromhex('ad 04 52'))
    if board==19:
        handler.extend(bytes.fromhex('8d 00 58'))
    handler.extend(bytes.fromhex('68 40'))
    page[256:256+len(handler)]=handler
    page[-6:]=bytes.fromhex('00 e1 00 e2 00 e1')
    code.extend(bytes.fromhex('78 d8 a2 ff 9a'))
    # Populate primary OAM from random ROM, then enable rendering.
    write(0x4014,0xe0)
    write(0x2000,0x80|rng.randrange(64))
    write(0x2001,rng.randrange(256)|24)
    write(0x4010,0x40|rng.randrange(16))
    write(0x4012,rng.randrange(256))
    write(0x4013,rng.randrange(16))
    write(0x4015,31)
    if rng.randrange(2):
        code.append(0x58)  # CLI
    loop=0xe200+len(code)
    extra=EXPANSION.get(board,[])
    for _ in range(rng.randrange(20,160)):
        mode=rng.randrange(20)
        value=rng.randrange(256)
        if mode<4:
            write(0x4000+rng.randrange(20),value)
        elif mode==4:
            write(rng.choice((0x4015,0x4017,0x4016)),value)
        elif mode in (5,6):
            absolute(0xad,rng.choice((0x4015,0x4016,0x4017,0x2002,0x2004,0x2007)))
            code.extend((0x85,value))
        elif mode==7:
            write(0x4014,rng.choice((0,1,2,3,0x80)))
        elif mode==8 and board==69:
            write(0xc000,rng.randrange(16))
            write(0xe000,value)
        elif mode==8 and extra:
            write(rng.choice(extra),value)
        elif mode==9:
            code.extend((0xa2,value,0xca,0xd0,0xfd))
        elif mode==10:
            write(0x2000,(value&63)|128)
        elif mode==11:
            write(0x2001,value)
        elif mode==12:
            # Exercise the delayed mask latch on two consecutive writes.
            absolute(0xee,0x2001)
        elif mode==13:
            absolute(0xee,rng.choice((0x2004,0x2007,0x4015,0x4016,0x4017)))
        elif mode==14:
            code.extend((0xa2,1))
            absolute(0x9d,rng.choice((0x20ff,0x2006,0x3f06,0x4014)))
        elif mode==15:
            # Taken and untaken branches into the same instruction.
            code.extend((0x24,value,0x10,0,0xea))
        elif mode==16:
            write(0x2006,rng.randrange(64))
            write(0x2006,value)
            absolute(0xad,0x2007)
        else:
            write(rng.choice((0x2003,0x2004,0x2005,0x2006,0x2007)),value)
    wait=rng.randrange(6)
    if wait<4:
        # Interrupt-driven idle loops using LDA/LDX/LDY/BIT and BEQ.
        write(0x0040,0)
        code.extend((0xa9,255,(0xa5,0xa6,0xa4,0x24)[wait],0x40,0xf0,0xfc))
    elif wait==4:
        absolute(0x4c,0xe200+len(code))
    absolute(0x4c,loop)
    page[512:512+len(code)]=code
    if board in (32,75):
        # Code and vectors stay at $E000. DMA reads from distinct switchable
        # pages can expose stale mappings after the cold restore.
        banks=32 if board==32 and seed%2==0 else 16
        sub=int(board==32 and banks==16)
        header=bytes([banks//2,banks,(board&15)<<4,(board&240)|8,sub<<4,0,0,0,int(pal),0,0,0])
        return b'NES\x1a'+header+rng.randbytes(8192*(banks-1))+page+rng.randbytes(8192*banks)
    chr_banks=0 if board in CHR_RAM else 1
    header=bytes([2,chr_banks,(board&15)<<4,board&240,0,int(pal)])+bytes(6)
    return b'NES\x1a'+header+page*4+rng.randbytes(8192*chr_banks)


def interrupts(seed,pal=False,mapper=None):
    """Move IRQ lines next to taken branches, status reads and sample fetches."""
    rng=Random(seed)
    board=ALL_BOARDS[seed%len(ALL_BOARDS)] if mapper is None else mapper
    arm,release=COUNTERS.get(board,(lambda v:(),()))
    code=bytearray()

    def write(*pairs):
        for addr,value in pairs:
            code.extend((0xa9,value,0x8d,addr&255,addr>>8))

    # IRQ: PHA, INC $40, BIT $4015, BVS +1. Half the handlers put the branch
    # target on the next page, where the CPU polls a second time.
    handler=bytearray.fromhex('48 e6 40 2c 15 40 70 01 ea')
    at=0x1ff-8 if rng.randrange(2) else 0x120
    write(*release)
    if board==5: code.extend((0xad,0x04,0x52))
    write((0x4015,rng.choice((0x1f,0x1f,0x0f))))
    handler+=code+b'\x68\x40'
    code.clear()

    code.extend(bytes.fromhex('78 d8 a2 ff 9a'))
    write((0x4010,rng.choice((0x0f,0x4f,0x4f,0x8f))),(0x4012,rng.randrange(256)),(0x4013,0),(0x4017,0),
          (0x2001,rng.choice((0,0x1e))),(0x2000,0x80|rng.randrange(64)),*arm(rng.randrange(256)))
    code.append(0x58)
    loop=0xe300+len(code)
    # Every fourth program does little but read the status register.
    modes=16 if rng.randrange(4) else 5
    for _ in range(rng.randrange(10,60)):
        mode=rng.randrange(modes)
        value=rng.randrange(256)
        if mode<2:
            # BIT $4015 after 0, 2, 3 or 4 clocks. One branch is taken.
            code.extend(rng.choice((b'',b'\xea',b'\xa5\x40',b'\xea\xea')))
            code.extend(bytes.fromhex('2c 15 40 50 00 70 00'))
        elif mode<4:
            # EOR $4015 every four clocks gives a sample fetch a read to
            # stall and keeps each flag in the stored result.
            code.extend(b'\x4d\x15\x40'*rng.randrange(4,24)+b'\x85\x41')
        elif mode<6:
            # CLC, LDA $2007, BCC +0. The read moves A12 from low to high.
            write((0x2006,0x0f),(0x2006,0xff))
            code.extend(bytes.fromhex('18 ad 07 20 90 00'))
        elif mode==6:
            write(*arm(value))
        elif mode<9:
            code.extend((0xa2,value,0xca,0xd0,0xfd))
        elif mode==9:
            write((0x0040,0))
            code.extend((0xa5,0x40,0xf0,0xfc))
        elif mode==10:
            write((0x2001,rng.choice((0,0x08,0x1e))))
        elif mode==11:
            write((0x2000,0x80|value&63))
        elif mode==12:
            write((rng.choice((0x4010,0x4017)),rng.choice((0x0f,0x8f,0x4f,0x00))))
        elif mode==13:
            write((0x4014,rng.choice((0,2,0x80,0xe0))))
        elif mode==14:
            code.append(rng.choice((0x58,0x58,0x78)))
        elif board in (1,105):
            write(*bits(rng.choice((0x8000,0xc000,0xe000)),value))
        else:
            # Mapper 31 switches 4 KiB. Equal parity of address and value
            # keeps both halves of an 8 KiB bank in place.
            page=rng.choice((0x41,0x50,0x51,0x60,0x7e,0x7f,*range(0x80,0x100,8)))
            write((page<<8|rng.choice((value&7,value|248)),value))
    code.extend((0x4c,loop&255,loop>>8))

    # Every 8 KiB bank holds the program and vectors, so any board can
    # switch it. The other bytes differ and expose a stale mapping.
    image=bytearray()
    for _ in range(8):
        bank=bytearray(rng.randbytes(8192))
        bank[0x100:0x103]=b'\xe6\x40\x40'  # NMI: INC $40, RTI
        bank[at:at+len(handler)]=handler
        bank[0x300:0x300+len(code)]=code
        bank[-6:]=bytes((0,0xe1,0,0xe3,at&255,0xe0|at>>8))
        image+=bank
    chr_banks=0 if board in CHR_RAM else rng.choice((1,4))
    # iNES 1.0 leaves byte 11 unused. Here it asks for rare events to line up.
    header=bytes([4,chr_banks,(board&15)<<4,board&240,0,int(pal),0,1])+bytes(4)
    return b'NES\x1a'+header+image+rng.randbytes(8192*chr_banks)


def build(folder):
    src=folder/'src'
    src.mkdir()
    for path in (ROOT/'src').glob('*.blood'):
        if path.name not in ('main.blood','desktop.blood'):
            shutil.copy(path,src)
    shutil.copy(Path(__file__).with_suffix('.blood'),src)
    (folder/'package.blood').write_text('Package { name: "differential", src: "src" }\n')

    # The stepped side never calls plan_audio(). Force all ordinary
    # clocks down the individual-dot path there. Keep port and mask
    # propagation in the shared implementation for register accesses.
    bus=src/'bus.blood'
    text=bus.read_text()
    marker='    let delayed=b.video.pending_mask!=0 || b.video.port!=0\n'
    if text.count(marker)!=1:
        raise RuntimeError('review resume_devices instrumentation')
    # Reuse the production loop at an extra random instruction boundary.
    # Only the test copy has a deadline. Normal frame() stays untouched.
    loop=text[text.index('fn frame(mut c: Console) {'):].split('\n}',1)[0]+'\n}\n'
    stop='while at==c.bus.video.frames {'
    if loop.count(stop)!=1:
        raise RuntimeError('review frame instrumentation')
    text+=loop.replace('fn frame(mut c: Console)', 'fn prefix(mut c: Console, target: u64)').replace(
        stop,'while at==c.bus.video.frames && c.bus.cycles<target {')
    bus.write_text(text.replace(marker,marker+'''    if b.audio_due==0 && !delayed {
        dot(mut b.video,mut b.board)
        sample_interrupts(mut b)
        dot(mut b.video,mut b.board)
        dot(mut b.video,mut b.board)
        finish(mut b)
        return
    }
'''))
    env=dict(os.environ, BLOOD_TOOLCHAIN='0.0.25',
             PATH=str(ROOT/'.blood/toolchain')+os.pathsep+os.environ['PATH'])
    env.pop('BLOOD_DB',None)
    subprocess.run(['blood','build','bloodnes.main','--release','-o','runner'],
                   cwd=folder,env=env,check=True)
    return folder/'runner'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=lambda x:int(x,0),default=0,
                        help='first program seed, use --cases 1 to reproduce a mismatch')
    parser.add_argument('--mapper',type=int,choices=ALL_BOARDS,
                        help='force one board without changing the default seed schedule')
    parser.add_argument('--cases',type=int,default=256)
    parser.add_argument('--frames',type=int,default=5)
    parser.add_argument('--pal',action='store_true',help='use PAL timing and the 2A07 DMA schedule')
    parser.add_argument('--jobs',type=int,default=4)
    args=parser.parse_args()
    if not 0<=args.seed<2**64 or not 1<=args.cases<=1000000 or not 1<=args.frames<=600 or not 1<=args.jobs<=32:
        parser.error('use an unsigned 64-bit seed, 1–1000000 cases, 1–600 frames and 1–32 jobs')
    with TemporaryDirectory() as tmp:
        folder=Path(tmp).resolve()
        runner=build(folder)

        def batch(start):
            files=[]
            for seed in range(start,min(start+16,args.seed+args.cases)):
                for make in (program,interrupts):
                    path=folder/f'{make.__name__}-{seed}.nes'
                    path.write_bytes(make(seed,args.pal,args.mapper))
                    files.append(path)
            result=subprocess.run([runner,str(args.frames),*files],cwd=folder,
                                  capture_output=True,text=True,timeout=30+args.frames)
            for path in files:
                path.unlink()
            if result.returncode:
                print(f'Failed seeds {start}–{seed} exit {result.returncode}')
                print(result.stderr,end='')
                return False
            return True

        with ThreadPoolExecutor(args.jobs) as pool:
            passed=all(pool.map(batch,range(args.seed,args.seed+args.cases,16)))
        if not passed:
            return 1
        timing='PAL' if args.pal else 'NTSC'
        programs=2*args.cases
        print(f'PASS {programs} {timing} programs, {args.frames*programs} frames, '
              f'{(args.frames//2)*programs} extra state checks and {programs} cold restores')
        return 0


if __name__=='__main__':
    raise SystemExit(main())
