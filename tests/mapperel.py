"""Check Holy Mapperel's board identification, memory tests and state replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

from diagnostics import library
from protocol import Bloodnes


def expected(header):
    mapper=(header[6]>>4) | (header[7]&240)
    prg=header[4]*16
    ram=sum((64<<shift)//1024 for shift in (header[10]&15,header[10]>>4) if shift)
    chr_size=header[5]*8 or (64<<(header[11]&15))//1024
    # No bank pins on NROM. Only the first 8 KiB is CPU/PPU accessible.
    if mapper==0:
        chr_size=min(chr_size,8)
    kind='ROM' if header[5] else 'RAM'
    return [f'{mapper:03}', f'{prg}K PRG ROM',
            f'{ram}K PRG RAM OK' if ram else 'PRG RAM MISSING',
            f'{chr_size}K CHR {kind} OK', 'DETAILED TEST RESULT: 0000']


def decode(tiles):
    # The diagnostic uses tile indices 1 through 26 for letters. AxROM
    # displays the report in the second physical nametable.
    reports=[]
    for base in range(0,len(tiles),1024):
        rows=[]
        for pos in range(base+128,base+288,32):
            row=bytes(x+64 if 1<=x<=26 else x for x in tiles[pos:pos+32])
            rows.append(row.strip(b'\x00 ').decode('ascii','replace'))
        if any(rows):
            rows[0]=rows[0].partition(' ')[0]
            reports.append(rows)
    return reports


def check(path,digest,exe):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f'Unexpected input {path.name}')
    want=expected(data[:16])
    with Bloodnes(path,executable=exe) as nes:
        nes.run([dict(frames=20)])
        state=nes.export_state()
        steps=[dict(frames=430)]
        result=nes.run(steps)
        if result['jammed'] or result['frame']!=450:
            return 'halt or incomplete run'
        reports=decode(nes.request('nametables'))
        if reports!=[want]:
            return f'expected {want}, got {reports}'
        final=nes.export_state()
        nes.import_state(state)
        if nes.run(steps)!=result or nes.export_state()!=final:
            return 'replay diverged'
    return None


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir',type=Path,default=library()/'HolyMapperel')
    parser.add_argument('--exe',type=Path,default=Path('bin/bloodnes'))
    parser.add_argument('--jobs',type=int,default=6)
    args=parser.parse_args()
    probes=[line.split() for line in Path(__file__).with_suffix('.sha256').read_text().splitlines()]
    if len({name for _,name in probes})!=35 or len(probes)!=35:
        parser.error('expected 35 distinct probes')
    failed=0
    with ThreadPoolExecutor(args.jobs) as pool:
        tasks=[(name,pool.submit(check,args.dir/name,digest,args.exe)) for digest,name in probes]
        for name,task in tasks:
            try:
                error=task.result()
            except (OSError,RuntimeError,ValueError) as exc:
                error=str(exc)
            if error:
                failed+=1
                print('FAIL',name,error)
    print(f'{len(probes)-failed}/{len(probes)} board reports and state replays matched')
    return int(failed!=0)


if __name__=='__main__':
    raise SystemExit(main())
