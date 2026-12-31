"""Check Holy Mapperel's board identification, memory tests and state replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import core_hosts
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
    return mapper,prg,ram,chr_size,bool(header[5])


def screen(mapper,prg,ram,chr_size,chr_rom):
    kind='ROM' if chr_rom else 'RAM'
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


def check_ram(raw,want):
    # Upstream link map for the pinned build, cur_mapper to driver_chr_result.
    # The work RAM bank index and status are undefined if RAM is absent.
    if len(raw)!=12:
        return 'missing report'
    mapper,_,prg,rom,chr_bank,chr_error,_,has_ram,bank,ram_error,prg_code,chr_code=raw
    actual=(mapper,(prg+1)*4,(bank+1)*8 if has_ram else 0,(chr_bank+1)*8,bool(rom))
    if actual!=want or chr_error or (has_ram and ram_error) or prg_code or chr_code:
        return f'expected {want}, got {actual}, raw {raw.hex()}'
    return None


def check(path,digest,exe,host=None):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f'Unexpected input {path.name}')
    want=expected(data[:16])
    if host is not None:
        cmd,env,pads=host
        with TemporaryDirectory() as td:
            rom=Path(td).resolve()/path.name
            rom.write_bytes(data)
            proc=subprocess.run([*cmd,rom,pads,'--mapperel'],cwd=td,env=env,
                                text=True,capture_output=True,timeout=30)
            if proc.returncode:
                return f'host exited {proc.returncode}'
            report=json.loads(proc.stdout.splitlines()[-1])
            if report['frames']!=450:
                return 'incomplete run'
            return check_ram(bytes.fromhex(report['results']),want)
    with Bloodnes(path,executable=exe) as nes:
        nes.run([dict(frames=20)])
        state=nes.export_state()
        steps=[dict(frames=430)]
        result=nes.run(steps)
        if result['jammed'] or result['frame']!=450:
            return 'halt or incomplete run'
        error=check_ram(nes.ram()[0x15:0x21],want)
        if error:
            return error
        want=screen(*want)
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
    parser.add_argument('--core',type=Path,action='append',default=[])
    parser.add_argument('--include',type=Path)
    args=parser.parse_args()
    if args.core and not args.include:
        parser.error('--include required with --core')
    probes=[line.split() for line in Path(__file__).with_suffix('.sha256').read_text().splitlines()]
    if len({name for _,name in probes})!=35 or len(probes)!=35:
        parser.error('expected 35 distinct probes')
    with TemporaryDirectory() as td, ThreadPoolExecutor(args.jobs) as pool:
        folder=Path(td).resolve()
        pads=folder/'idle.bin'
        pads.write_bytes(bytes(450*2))
        hosts=[None]+[(cmd,env,pads) for cmd,env in core_hosts(args,folder)]
        names=['Bloodnes']+[p.name for p in args.core]
        local_failed=False
        for label,host in zip(names,hosts):
            failed=0
            tasks=[(name,pool.submit(check,args.dir/name,digest,args.exe,host)) for digest,name in probes]
            for name,task in tasks:
                try:
                    error=task.result()
                except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:
                    error=f'{type(exc).__name__} {exc}'
                if error:
                    failed+=1
                    print('FAIL',label,name,error)
            if host is None:
                local_failed=bool(failed)
            scope='board reports' if host else 'board reports, screens and state replays'
            print(label,f'{len(probes)-failed}/{len(probes)} {scope} matched')
    return int(local_failed)


if __name__=='__main__':
    raise SystemExit(main())
