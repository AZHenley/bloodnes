# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.6.0", "pillow==13.0.0"]
# ///
"""NTSC Super Mario Bros. timing regressions. Supply a directory of local ROMs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from endings import ROOT, cartridges, inputs, replay
from explore import Bloodnes, EXE

# World, level, X page and low byte, Y, engine routine, motion, game mode.
WATCH = [0x75f, 0x75c, 0x6d, 0x86, 0xce, 0xe, 0x1d, 0x770]
# One-based frame numbers after the neutral startup adjustment in endings.json.
# Each tuple gives world, level, X, Y, routine, motion, mode and picture CRC.
LANDMARKS = {
    '1715.zip': {
        1286: (1,1,3158,168,8,1,1,3079457651),
        1287: (1,1,3161,164,5,3,1,3624119387),
        3764: (1,2,2863,126,8,1,1,2072363841),
        3765: (4,1,2860,128,3,0,1,2062639712),
        7171: (4,2,1348,128,3,0,1,4116501243),
        7246: (4,2,24,176,8,0,1,4024247966),
        7721: (4,2,813,125,8,1,1,3967878413),
        7722: (8,1,810,128,3,0,1,3942250681),
        12473: (8,2,3443,166,8,1,1,2946506093),
        12474: (8,2,3449,165,5,3,1,4016246389),
        12475: (8,2,3448,165,5,2,1,2124580531),
        16162: (8,4,2419,96,8,0,1,712833449),
        16163: (8,4,2418,91,8,1,1,1963777509),
        16173: (8,4,2423,64,8,0,1,1084264417),
        16183: (8,4,2436,64,3,0,1,4098489006),
        17865: (8,4,4802,106,8,1,1,2538018510),
        17866: (8,4,4805,110,8,1,2,1406898182),
    },
    '3728.zip': {
        34290: (5,1,3172,166,8,1,1,2231643354),
        34291: (5,1,3177,165,5,3,1,1696366634),
        34292: (5,1,3176,165,5,2,1,1461578843),
        42810: (6,2,1289,44,8,3,1,4257684714),
        42811: (6,2,1434,46,8,3,1,594599191),
        67114: (8,4,4802,107,8,1,1,3250008522),
        67115: (8,4,4804,111,8,1,2,3571596987),
    },
}


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f'{label} got {actual}, expected {expected}')


def moves(pads):
    return [[len(list(group)), mask, 0] for mask, group in groupby(pads)]


def advance(nes, pads, start, end):
    # Split on both protocol limits without inserting controller samples.
    while start < end:
        rows = moves(pads[start:min(end,start+3600)])[:256]
        report = nes.request('run', moves=rows, watch=WATCH)
        start += sum(row[0] for row in rows)
        check('execution', (report['frame'],report['jammed']), (start,False))
    return report


def pose(report):
    w, level, page, x, y, routine, motion, mode = report['watched']
    return w+1, level+1, page*256+x, y, routine, motion, mode, report['image_crc']


def wall_jump(nes, pads):
    # The castle wall permits jumping for a single frame. Shift only A,
    # preserving every directional input and the two-frame button duration.
    snap = nes.export_state()
    try:
        for tap in (16162,16163,16164):
            nes.import_state(snap)
            trial = pads[:]
            trial[16162:16164] = bytes(2)
            trial[tap-1] |= 1
            trial[tap] |= 1
            expected = LANDMARKS['1715.zip'][16183] if tap==16163 else (8,4,2420,160,8,2,1,2830522755)
            check(f'wall jump {tap}', pose(advance(nes,trial,16161,16183)), expected)
    finally:
        nes.import_state(snap)
    print('PASS 8-4 wall jump at 16163, misses at 16162 and 16164')


def route(rom, case, pads):
    name = case['movie']
    with Bloodnes(rom) as nes:
        start = 0
        for end, expected in LANDMARKS[name].items():
            if name=='1715.zip' and end==16162:
                advance(nes,pads,start,16161)
                start = 16161
                wall_jump(nes,pads)
            check(f'{name} frame {end}', pose(advance(nes,pads,start,end)), expected)
            start = end
        target = case['expected']
        check(name, len(pads)+case['tail'], target['frames'])
        report = advance(nes,pads+bytes(case['tail']),start,target['frames'])
        for key, field in [('cycles','cycles'),('ram','memory_crc'),('video','image_crc')]:
            check(f'{name} {key}', report[field], target[key])
    print(f"PASS {name} {len(LANDMARKS[name])} landmarks and ending at {target['frames']}")


def jumps(rom):
    setup = [[150,0,0],[10,8,0],[250,130,0]]
    branches = [[[i-411,130,0],[12,131,0],[500-i-11,130,0]] for i in range(437,459)]
    # The first seven jumps stomp the enemy. Then eight clear it and seven die.
    positions = [95,83,88,88,85,84,107] + [176]*8 + [58]*7
    jobs = []
    with Bloodnes(rom) as nes:
        nes.request('run', moves=setup)
        snapshot = nes.export_state()
        watch = [0x86,0xce,0xe,0x7e1]
        forecasts = nes.request('predict', paths=branches, watch=watch)
        check('jump predictions', len(forecasts), len(branches))
        check('prediction mutated state', nes.export_state()==snapshot, True)
        for i, (path, x, forecast) in enumerate(zip(branches,positions,forecasts),437):
            nes.import_state(snapshot)
            result = nes.request('run', moves=path, watch=watch)
            check(f'jump {i} forecast', result, forecast)
            expected = [x,125,11,0] if i>=452 else [x,176,8,int(i<=443)]
            check(f'jump {i}', (result['frame'],result['jammed'],result['watched']), (500,False,expected))
            jobs.append((f'jump {i}', setup+path, (410,500)))
    print('PASS 22 jump timings with prediction and snapshot restore')
    return jobs


def flagpole_pads(source, tap):
    # Adapt HappyLee's 1715M approach. Replace both L+R accelerations with
    # six extra frames each and brief braking to line up the subpixel position.
    prefix = (source[:195] + bytes([130]*45+[64]*4+[130]*17) + source[255:1047]
              + bytes([130]*40+[64]*3+[130]*9) + source[1093:1281] + bytes([64,0,128]))
    pads = bytearray(prefix) + bytes(1943-len(prefix))
    pads[tap-1] = 65  # one frame of Left+A, replacing any direction on that frame
    if any(p & 192 == 192 or p & 48 == 48 for p in pads):
        raise ValueError('opposing directions in standard pad case')
    return pads


def flagpole(rom, source):
    jobs = []
    for tap, expected in [
        (1296,(1,1,3154,176,8,0,1,2404341871)),
        (1297,(1,1,3161,160,5,3,1,205112407)),
        (1298,(1,1,3156,160,8,0,1,2684609917)),
    ]:
        pads = flagpole_pads(source,tap)
        with Bloodnes(rom) as nes:
            check(f'flagpole {tap}', pose(advance(nes,pads,0,1320)), expected)
            before = advance(nes,pads,1320,1942)
            after = advance(nes,pads,1942,1943)
            check(f'level transition {tap}', (pose(before)[1],pose(after)[1]), (1,2 if tap==1297 else 1))
        jobs.append((f'flagpole {tap}', moves(pads), (1250,1360)))
    print('PASS standard pad flagpole glitch at 1297, misses at 1296 and 1298')
    return jobs


def references(args, rom, jobs):
    from differential import core_hosts, exercise
    with TemporaryDirectory() as tmp:
        hosts = list(core_hosts(args, Path(tmp).resolve()))
        def compare(job):
            name, path, scan = job
            row = exercise(rom, {'steps':[dict(moves=path)]}, hosts, EXE, 0, scan=scan)
            check(name, row['status'], 'COMPARED')
            samples = row['samples']
            check(name, [s['frame'] for s in samples], list(range(scan[0],scan[1]+1)))
            for sample in samples:
                check(f"{name} frame {sample['frame']}", [s['error'] for s in sample['cores']], [0]*len(hosts))
            return len(samples)
        with ThreadPoolExecutor(4) as pool:
            total = sum(pool.map(compare,jobs))
        print(f'PASS {total} exact edge maps per core, zero frame tolerance')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('--inputs', type=Path, default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--fetch', action='store_true', help='download missing controller files only')
    parser.add_argument('--include', type=Path)
    parser.add_argument('--ram',action='store_true',help='also compare system RAM and require the gameplay bytes to match')
    parser.add_argument('--strict-ram',action='store_true',help='require every byte of system RAM to match on every frame')
    parser.add_argument('--core', action='append', type=Path)
    args = parser.parse_args()
    if (args.ram or args.strict_ram) and not args.core:
        parser.error('RAM comparisons need a reference --core')
    if args.core and not args.include:
        parser.error('--core needs --include for libretro.h')
    os.environ.update(BLOODNES_REGION='ntsc', BLOODNES_POWER_RAM='zero',
                      BLOODNES_POWER_PALETTE='measured', BLOODNES_LXA='FF')
    cases = {c['movie']:c for c in json.loads((ROOT/'tests/endings.json').read_text())}
    index = cartridges(args.roms)
    args.inputs.mkdir(parents=True,exist_ok=True)
    recordings = {}
    score = cases['Super_Mario_Bros_Maximum_Score.r08']
    cart = score['cart_sha256']
    rom = index.get(cart)
    if not rom:
        parser.error(f'missing Super Mario Bros. cartridge {cart}')
    for name in LANDMARKS:
        case = cases[name]
        check(name, case['cart_sha256'], cart)
        raw = inputs(case,args.inputs,args.fetch)
        if any(raw[1::2]):
            raise ValueError('expected a neutral second pad')
        recordings[name] = raw[::2]
    jobs = jumps(rom) + flagpole(rom,recordings['1715.zip'])
    if args.core:
        references(args,rom,jobs)
    if args.ram or args.strict_ram:
        from ram_compare import compare_jobs
        compare_jobs(args,rom,[(name,path) for name,path,_ in jobs],set(WATCH+[0x7e1]))
    for name,pads in recordings.items():
        route(rom,cases[name],pads)
    with TemporaryDirectory() as tmp:
        replay(score,rom,inputs(score,args.inputs,args.fetch),Path(tmp)/'score.png')
    print(f"PASS maximum score ending after {score['expected']['polls']} controller polls")


if __name__=='__main__':
    main()
