"""Pinned external ROM tests. Keep unscored ROMs and failures visible."""
import argparse
import base64
import re
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

import dmc_probes

def library():
    if 'BLOODNES_ROMS' in os.environ:
        return Path(os.environ['BLOODNES_ROMS']).expanduser()
    root = Path.home() / 'Dropbox' / 'ROMs' / 'NES'
    if (root / 'Diagnostics' / 'nestest.nes').is_file():
        return root
    return Path('.cache/library')


ROOT=library()/'Diagnostics'
SOURCE='https://raw.githubusercontent.com/christopherpow/nes-test-roms/95d8f621ae55cee0d09b91519a8989ae0e64753b/'
COIN='https://raw.githubusercontent.com/100thCoin/AccuracyCoin/725a87f04f9162a46c665d032056f3b1858281cb/AccuracyCoin.nes'

# The older 6-MMC6 test checks the same IRQ behavior as its successor
# 6-MMC3_alt. The iNES headers cannot identify which counter to use.
ALT_IRQ={'extra/mmc3_irq_tests/5.MMC3_rev_A.nes','extra/mmc3_test/6-MMC6.nes',
         'mmc3_test_2/rom_singles/6-MMC3_alt.nes'}

# Accepted hardware results from dmc_dma_during_read4/source/*.s at SOURCE.
READ_CRCS={
    'extra/dmc_dma_during_read4/dma_2007_read.nes':{b'159A7A8F',b'5E3DF9C4'},
    'extra/dmc_dma_during_read4/double_2007_read.nes':{
        b'85CFD627',b'F018C287',b'440EF923',b'E52F41A5'},
}


def read_crc(text, expected):
    rows=(text[i:i+32].strip(b' \0') for i in range(0,len(text),32))
    results=[row for row in rows if re.fullmatch(rb'[0-9A-F]{8}',row)]
    if len(results)!=1:
        return 'ERROR','expected one checksum on screen'
    crc=results[0]
    return ('PASS' if crc in expected else 'FAIL'),'CRC '+crc.decode()


def fetch(entry):
    digest,name=entry.split()
    dst=ROOT/name
    path=name.removeprefix('extra/')
    if name.startswith('nestest.'):
        path='other/'+name
    if not dst.exists():
        dst.parent.mkdir(parents=True,exist_ok=True)
        url=COIN if path=='AccuracyCoin.nes' else SOURCE+path
        data=subprocess.check_output(['curl','--retry','3','-fsSL',url])
        if sha256(data).hexdigest()!=digest:
            raise ValueError(name)
        dst.write_bytes(data)
    if sha256(dst.read_bytes()).hexdigest()!=digest:
        raise ValueError(name)
    return dst


def run(rom, *, as_dumped=False):
    try:
        return evaluate(rom,as_dumped=as_dumped)
    except (subprocess.SubprocessError,OSError,ValueError,KeyError) as exc:
        return 'ERROR',str(rom.relative_to(ROOT)),str(exc)


def coin_result(tiles, slots):
    row=tiles[640:672]
    label=''.join('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ '[t] if t<=36
                  else {40:':',51:'/'}.get(t,'?') for t in row)
    match=re.search(r'TESTS PASSED: *(\d+) */ *147',label)
    if not match:
        return 'UNSCORED',label
    # This pinned revision stores 147 results and six unused bytes
    # at $0400-$0498. The upper bits include hardware variant codes.
    passed=sum((v & 3)==1 for v in slots)
    failed=[f'${0x400+i:04X}=${v:02X}' for i,v in enumerate(slots) if v & 3 == 2]
    if int(match[1])!=passed or len(slots)!=153 or passed+len(failed)!=147:
        return 'ERROR',f'inconsistent results, screen {match[1]}, RAM {passed} passed and {len(failed)} failed'
    return 'SCORE',f'{passed}/147'+(' '+', '.join(failed) if failed else '')


def evaluate(rom, *, as_dumped=False):
    name=str(rom.relative_to(ROOT))
    if rom.parent==ROOT/'extra/dmc_tests' and rom.stem in dmc_probes.NAMES:
        verdict,info=dmc_probes.probe(rom)
        return verdict,name,info
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        limit=1800
        if not as_dumped and name in ALT_IRQ:
            data=bytearray(rom.read_bytes())
            data[7]|=8
            data[8]=4<<4  # NES 2.0 mapper 4.4, NEC MMC3
            # Preserve the iNES default 8 KiB work RAM for the $6000
            # result mailbox. Zero explicitly disconnects it in NES 2.0.
            data[10]=7
            rom=tmp/'revision-a.nes'
            rom.write_bytes(data)
            name+=' (NEC MMC3)'
        if rom.name=='AccuracyCoin.nes':
            requests=[dict(op='run',moves=[[89,0,0],[1,8,0],[3510,0,0]]),
                      dict(op='run',moves=[[1800,0,0]]),dict(op='nametables'),dict(op='image'),
                      dict(op='read',address=0x400,size=153)]
            raw=subprocess.check_output(['bin/bloodnes','serve',rom],text=True,timeout=60,
                                        input=''.join(json.dumps(r)+'\n' for r in requests))
            first,last,tiles,png,slots=map(json.loads,raw.splitlines())
            Path('.cache').mkdir(exist_ok=True)
            Path('.cache/accuracy.png').write_bytes(base64.b64decode(png))
            if first['jammed'] or last['jammed']:
                return 'HALT',name,''
            verdict,info=coin_result(tiles,slots)
            return verdict,name,info
        text_only=name.startswith(('extra/cpu_dummy_reads/', 'extra/cpu_timing_test6/',
                                   'extra/dmc_dma_during_read4/', 'extra/blargg_nes_cpu_test5/'))
        if text_only or name.startswith(('sprite_hit','extra/sprite_overflow','extra/vbl_nmi','extra/mmc3_irq',
                            'extra/branch_timing','extra/blargg_ppu','extra/blargg_apu')):
            frames=3200 if text_only else 200
            requests=json.dumps(dict(op='run',moves=[[frames,0,0]]))+'\n{"op":"nametables"}\n'
            raw=subprocess.check_output(['bin/bloodnes','serve',rom],input=requests,text=True,timeout=45)
            line,tiles=raw.splitlines()
            if json.loads(line)['jammed']:
                return 'HALT',name,''
            text=bytes(json.loads(tiles)[:960]).upper()
            if b'FAILED' in text: return 'FAIL',name,'screen'
            if name in READ_CRCS:
                verdict,info=read_crc(text,READ_CRCS[name])
                return verdict,name,info
            if b'PASSED' in text: return 'PASS',name,'screen'
            if text_only:
                if name.startswith('extra/blargg_nes_cpu_test5/') and b'ALL TESTS COMPLETE' in text and b'ERRORS' not in text:
                    return 'PASS',name,'screen'
                return 'UNSCORED',name,'no explicit verdict'
            code=re.search(rb'\$[0-9A-F]{2}',text)
            if code: return ('PASS' if code[0]==b'$01' else 'FAIL'),name,code[0].decode()
            return 'UNSCORED',name,'no screen signature'
        if 'all_instrs' in name or 'official' in name or 'cpu_interrupts.nes' in name:
            limit=6000
        data=json.loads(subprocess.check_output(['bin/bloodnes','test',rom,str(limit)],timeout=60))
        code=data['result']
        if data['halt']:
            return 'HALT',name,str(data['pc'])
        if code==0:
            return 'PASS',name,''
        if code<128:
            return 'FAIL',name,str(code)
        return 'UNSCORED',name,str(code)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    suite=parser.add_mutually_exclusive_group()
    suite.add_argument('--extended',action='store_true')
    suite.add_argument('--accuracycoin',action='store_true',help='run only AccuracyCoin and require 147/147')
    parser.add_argument('--jobs',type=int,default=4)
    parser.add_argument('--as-dumped',action='store_true',
                        help='score all MMC3 tests with their original iNES headers')
    args=parser.parse_args()
    entries=Path('tests/diagnostics.sha256').read_text().splitlines()
    if args.accuracycoin:
        entry,=(s for s in entries if s.endswith(' extra/AccuracyCoin.nes'))
        verdict,name,info=run(fetch(entry))
        print(verdict,name,info)
        raise SystemExit(0 if verdict=='SCORE' and info=='147/147' else 1)
    if not args.extended:
        entries=[s for s in entries if ' extra/' not in s]
    with ThreadPoolExecutor(args.jobs) as pool:
        files=list(pool.map(fetch,entries))
        subprocess.run(['python3','tests/trace.py',ROOT],check=True)
        cases=[p for p in files if not p.name.startswith('nestest.')]
        totals={}
        coin_failed=False
        if not args.as_dumped:
            for rom in cases:
                if str(rom.relative_to(ROOT)) in ALT_IRQ:
                    print('ORIGINAL HEADER (comparison only)',*run(rom,as_dumped=True),flush=True)
        for verdict,name,info in pool.map(partial(run,as_dumped=args.as_dumped),cases):
            if name=='extra/AccuracyCoin.nes':
                coin_failed=verdict!='SCORE' or info!='147/147'
            print(verdict,name,info,flush=True)
            totals[verdict]=totals.get(verdict,0)+1
    print(totals)
    if any(k in totals for k in ('FAIL','HALT','ERROR','UNSCORED')) or coin_failed:
        raise SystemExit(1)
