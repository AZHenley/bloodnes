"""Pinned external ROM tests. Keep unscored ROMs and failures visible."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

ROOT=Path('.cache/roms')
SOURCE='https://raw.githubusercontent.com/christopherpow/nes-test-roms/95d8f621ae55cee0d09b91519a8989ae0e64753b/'
COIN='https://raw.githubusercontent.com/100thCoin/AccuracyCoin/725a87f04f9162a46c665d032056f3b1858281cb/AccuracyCoin.nes'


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


def run(rom):
    name=str(rom.relative_to(ROOT))
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        opts=[]
        mode='test'
        limit=1800
        if rom.name in ('5.MMC3_rev_A.nes','6-MMC3_alt.nes'):
            data=bytearray(rom.read_bytes())
            data[7]|=8
            data[8]=16
            rom=tmp/'revision-a.nes'
            rom.write_bytes(data)
            name+=' (MMC3A)'
        if rom.name=='AccuracyCoin.nes':
            mode='run'
            limit=5400
            pads=bytearray(200)
            pads[178]=8
            (tmp/'inputs').write_bytes(pads)
            opts=['.cache/accuracy.png',tmp/'inputs']
        if name.startswith(('sprite_hit','extra/sprite_overflow','extra/vbl_nmi','extra/mmc3_irq',
                            'extra/branch_timing','extra/blargg_ppu','extra/blargg_apu')):
            requests='{"op":"run","moves":[[200,0,0]]}\n{"op":"nametables"}\n'
            raw=subprocess.check_output(['bin/bloodnes','serve',rom],input=requests,text=True,timeout=15)
            line,tiles=raw.splitlines()
            if json.loads(line)['jammed']:
                return 'HALT',name,''
            text=bytes(json.loads(tiles)[:960])
            if b'PASSED' in text: return 'PASS',name,'screen'
            if b'FAILED' in text: return 'FAIL',name,'screen'
            if b'$01' in text: return 'PASS',name,'$01'
            if b'$0' in text: return 'FAIL',name,repr(text.strip()[:16])
            return 'UNSCORED',name,'no screen signature'
        if 'all_instrs' in name or 'official' in name or 'cpu_interrupts.nes' in name:
            limit=6000
        try:
            data=json.loads(subprocess.check_output(['bin/bloodnes',mode,rom,str(limit),*opts],timeout=60))
        except (subprocess.SubprocessError,ValueError) as exc:
            return 'ERROR',name,str(exc)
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
    parser.add_argument('--extended',action='store_true')
    parser.add_argument('--jobs',type=int,default=4)
    args=parser.parse_args()
    entries=Path('tests/diagnostics.sha256').read_text().splitlines()
    if not args.extended:
        entries=[s for s in entries if ' extra/' not in s]
    with ThreadPoolExecutor(args.jobs) as pool:
        files=list(pool.map(fetch,entries))
        subprocess.run(['python3','tests/trace.py',ROOT],check=True)
        cases=[p for p in files if not p.name.startswith('nestest.')]
        totals={}
        for verdict,name,info in pool.map(run,cases):
            print(verdict,name,info,flush=True)
            totals[verdict]=totals.get(verdict,0)+1
    print(totals)
    if any(k in totals for k in ('FAIL','HALT','ERROR')):
        raise SystemExit(1)
