"""Reproduce reviewed end scenes with local cartridges and pinned controller inputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE='https://raw.githubusercontent.com/alyosha-tas/NES_replay_files/841749f770847cbcb5d3af38c3bb72cec46f2b48/'
REVERSE=bytes(int(f'{b:08b}'[::-1],2) for b in range(256))
LIMIT=8*1024*1024


def single_member(source,ext):
    with ZipFile(source) as archive:
        entries=archive.infolist()
        if len(entries)!=1 or not entries[0].filename.lower().endswith(ext) or entries[0].file_size>LIMIT:
            raise ValueError(f'expected one {ext} member')
        return archive.read(entries[0])


def cartridges(folder):
    index={}
    for path in sorted(folder.rglob('*')):
        if path.suffix.lower() not in ('.zip','.nes') or not path.is_file():
            continue
        try:
            if path.stat().st_size>LIMIT:
                continue
            data=single_member(path,'.nes') if path.suffix.lower()=='.zip' else path.read_bytes()
            if data.startswith(b'NES\x1a'):
                index.setdefault(sha256(data[16:]).hexdigest(),path)
        except (BadZipFile,ValueError,OSError,RuntimeError):
            continue
    return index


def fm2(data,skip):
    # Only the pinned NTSC text movies with two standard pads are supported.
    header=data.split(b'\n|',1)[0].splitlines()
    if not all(key in header for key in [b'palFlag 0',b'port0 1',b'port1 1',b'fourscore 0']):
        raise ValueError('unsupported FM2 header')
    stream=bytearray()
    for row in data.splitlines():
        if not row.startswith(b'|'):
            continue
        _,command,p1,p2,extra,end=row.split(b'|')
        # A power command on the first input coincides with our cold start.
        if command!=b'0' and (stream or command not in (b'1',b'2')):
            raise ValueError('unsupported movie command')
        if extra or end or len(p1)!=8 or len(p2)!=8:
            raise ValueError('unexpected controller record')
        for buttons in (p1,p2):
            stream.append(sum((c not in (32,46))<<(7-i) for i,c in enumerate(buttons)))
    if any(stream[:2*skip]) or len(stream)<=2*skip:
        raise ValueError('startup adjustment would discard input')
    return stream[2*skip:]


def bk2(data):
    # Only pinned NES recordings with player two neutral. BK2 directions are UDLR,
    # unlike the RLDU order in text FM2. Keep pad two neutral.
    with ZipFile(io.BytesIO(data)) as archive:
        def member(name):
            if archive.getinfo(name).file_size>LIMIT:
                raise ValueError('oversized BK2 member')
            return archive.read(name).splitlines()
        header=member('Header.txt')
        rows=member('Input Log.txt')
    key=b'LogKey:#Power|Reset|#P1 Up|P1 Down|P1 Left|P1 Right|P1 Start|P1 Select|P1 B|P1 A|'
    pair=key+b'#P2 Up|P2 Down|P2 Left|P2 Right|P2 Start|P2 Select|P2 B|P2 A|'
    # The pinned Golf file omits the optional PAL flag. Reject any PAL request.
    region = [line for line in header if line.startswith(b'PAL ')]
    if (b'Platform NES' not in header or region not in ([],[b'PAL 0']) or
            len(rows)<4 or rows[0]!=b'[Input]' or rows[1] not in (key,pair) or rows[-1]!=b'[/Input]'):
        raise ValueError('unsupported BK2 format')
    stream=bytearray()
    for row in rows[2:-1]:
        if rows[1]==pair:
            if row[13:]!=b'........|':
                raise ValueError('expected neutral second player')
            row=row[:13]
        if (len(row)!=13 or row[:4]!=b'|..|' or row[-1:]!=b'|' or
                any(c not in (46,button) for c,button in zip(row[4:12],b'UDLRSsBA'))):
            raise ValueError('unsupported BK2 input')
        stream.extend((sum(bit for c,bit in zip(row[4:12],(16,32,64,128,8,4,2,1)) if c!=46),0))
    return stream


def inputs(case,folder,fetch):
    path=folder/case['movie']
    raw=path.suffix=='.r08'
    bizhawk=path.suffix=='.bk2'
    if path.exists():
        data=path.read_bytes()
    elif fetch:
        if raw:
            url=ARCHIVE+path.name
        elif bizhawk:
            url=ARCHIVE+'bk2_files/'+path.name
        else:
            url=f'https://tasvideos.org/{path.stem}M?handler=Download'
        data=subprocess.check_output(['curl','-fsSL','--max-time','45','--max-filesize',str(LIMIT),url])
    else:
        raise ValueError('missing controller movie (use --fetch)')
    payload=data if raw or bizhawk else single_member(io.BytesIO(data),'.fm2')
    if sha256(payload).hexdigest()!=case['input_sha256']:
        raise ValueError('controller checksum mismatch')
    if not path.exists():
        path.write_bytes(data)
    if raw:
        # r08 stores the A button in the most significant bit.
        return payload.translate(REVERSE)
    if bizhawk:
        return bk2(payload)
    return fm2(payload,case.get('skip',0))


def replay(case,rom,stream,screen):
    expected=case['expected']
    with TemporaryDirectory() as tmp:
        pads=Path(tmp)/'movie.bin'
        pads.write_bytes(stream)
        if 'polls' in expected:
            args=['replay',rom,pads,str(expected['frames']-case['tail']),str(case['tail']),screen]
        else:
            args=['run',rom,str(len(stream)//2+case['tail']),screen,pads]
        # Pin startup conditions per recording even if the shell overrides them.
        env=dict(os.environ,BLOODNES_POWER_RAM=case.get('power_ram','zero'),
                 BLOODNES_POWER_DOT=str(case.get('power_dot','auto')),
                 BLOODNES_POWER_ODD=str(case.get('power_odd',0)),BLOODNES_LXA='FF',
                 BLOODNES_REGION='ntsc',BLOODNES_POWER_PALETTE='measured')
        proc=subprocess.run([ROOT/'bin/bloodnes',*args],capture_output=True,timeout=300,env=env)
        if not proc.stdout:
            raise ValueError(proc.stderr.decode(errors='replace').strip() or f'exit {proc.returncode}')
        report=json.loads(proc.stdout)
        if proc.returncode or report['halt'] or not report.get('complete',True):
            raise ValueError(f"halt or timeout at frame {report['frames']}")
        differences=[f'{k} {report[k]} expected {v}' for k,v in expected.items() if report[k]!=v]
        if differences:
            raise ValueError(', '.join(differences))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms',type=Path)
    parser.add_argument('--inputs',type=Path,default=ROOT/'.cache/endings/inputs')
    parser.add_argument('--screens',type=Path,default=ROOT/'.cache/endings/screens')
    parser.add_argument('--fetch',action='store_true',help='download missing controller data only')
    parser.add_argument('--jobs',type=int,default=4)
    args=parser.parse_args()
    cases=json.loads(Path(__file__).with_suffix('.json').read_text())
    index=cartridges(args.roms)
    args.inputs.mkdir(exist_ok=True,parents=True)
    args.screens.mkdir(exist_ok=True,parents=True)

    def check(case):
        name=case['movie']
        try:
            if case['cart_sha256'] not in index:
                raise ValueError('no matching local cartridge')
            stream=inputs(case,args.inputs,args.fetch)
            replay(case,index[case['cart_sha256']],stream,args.screens/(name+'.png'))
        except (ValueError,OSError,subprocess.SubprocessError,BadZipFile) as error:
            print('FAIL',case['game'],name,error,flush=True)
            return False
        print('PASS',case['game'],name,case['expected']['frames'],'frames',flush=True)
        return True

    with ThreadPoolExecutor(args.jobs) as pool:
        passed=sum(pool.map(check,cases))
    print(f'{passed}/{len(cases)} reviewed endpoints matched')
    return int(passed!=len(cases))


if __name__=='__main__':
    raise SystemExit(main())
