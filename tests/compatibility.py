"""Audit local releases against pinned NesCartDB metadata and run deterministic probes."""
import argparse
import csv
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
import os
import zlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Timer
from urllib.request import urlopen
import xml.etree.ElementTree as ET
from zipfile import BadZipFile

from endings import LIMIT, ROOT, single_member
from explore import Bloodnes, EXE, SOLID, signature
from cart_metadata import OVERDUMPS, UNROM_WINDOWS

URL = ('https://raw.githubusercontent.com/TASEmulators/BizHawk/'
       'c6987c8e432adf1112abcd1bc7f81f3aa1793536/Assets/gamedb/NesCarts.xml')
DIGEST = '29b4a049071ca76419ff8db03084c5c0edcbf7eedd61f70720648d5003c9a11a'
SYSTEMS = {'NES-NTSC':'ntsc', 'NES-PAL-A':'pal', 'NES-PAL-B':'pal'}
# Start twice, alternate directions and A/B, then release both controllers.
MOVES = [[2,8,0],[88,0,0],[2,8,0],[88,0,0],[60,129,0],[60,66,0],[60,0,0]]


def catalog(path, fetch, scope='nes'):
    if not path.exists() and fetch:
        with urlopen(URL, timeout=30) as response:
            data=response.read(4*1024*1024)
        if sha256(data).hexdigest()!=DIGEST:
            raise ValueError('unexpected catalog download')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    data=path.read_bytes()
    if sha256(data).hexdigest()!=DIGEST:
        raise ValueError('wrong catalog checksum')
    return releases(ET.fromstring(data),scope)


def cartridges(root,scope='nes'):
    # Separate inventories. A shared chip can legitimately occur in both.
    systems={'nes':SYSTEMS,'famicom':{'Famicom':'ntsc'}}[scope]
    for game in root:
        if game.get('class')!='Licensed' or game.get('subclass') in ('Unreleased','Test Cart'):
            continue
        for cart in game.findall('cartridge'):
            timing=systems.get(cart.get('system'))
            if not timing or cart.get('dump')!='ok':
                continue
            board=cart.find('board')
            key=(cart.attrib['sha1'].upper(),timing,int(board.attrib['mapper']))
            yield key,game,cart


def releases(root,scope='nes'):
    result=defaultdict(list)
    for key,game,cart in cartridges(root,scope):
        board=cart.find('board')
        label={k:game.get(k) for k in ('name','region','catalog','subclass')}
        pad=board.find('pad')
        if pad is not None:
            label['mirror']=int(pad.attrib['h'])
        label.update(system=cart.get('system'),board=board.get('type'))
        if label not in result[key]:
            result[key].append(label)
    return result


def read_cart(path):
    if path.stat().st_size>LIMIT:
        raise ValueError('oversize')
    return single_member(path,'.nes') if path.suffix.lower()=='.zip' else path.read_bytes()


def parts(data):
    if len(data)<16 or data[:4]!=b'NES\x1a' or not data[4]:
        raise ValueError('invalid header')
    if data[7]&12==8 and data[9]:
        raise ValueError('extended size')
    start=528 if data[6]&4 else 16
    end=start+16384*data[4]
    stop=end+8192*data[5]
    if stop>len(data):
        raise ValueError('truncated')
    return data[start:end],data[end:stop]


def mirrors(data, minimum):
    yield data
    while len(data)>=2*minimum and len(data)%(2*minimum)==0:
        half=len(data)//2
        if data[:half]!=data[half:]:
            break
        data=data[:half]
        yield data


def recovered_payload(data):
    # Match the native decoder's safeguards before claiming a catalog case.
    if data[7]&12==8 or data[6]&4:
        return None
    prg,tiles=parts(data)
    source=zlib.crc32(prg+tiles)
    if data[4:8]==bytes([16,0,0x70,0]) and source in UNROM_WINDOWS:
        # Repeated upper halves must be exact copies of the final PRG bank.
        banks=[prg[i:i+16384] for i in range(0,len(prg),16384)]
        if any(fixed!=banks[-2] for fixed in banks[1::2]):
            return None
        chip=b''.join(banks[::2])
        return chip if zlib.crc32(chip)==UNROM_WINDOWS[source] else None
    entry=OVERDUMPS.get(source)
    if not entry:
        return None
    mapper,pages,count,start,length,crc=entry
    signed=data[7:10]==b'Dis' or data[7:12]==b'P11Ni'
    declared=data[6]>>4 | (0 if signed else data[7]&240)
    if (declared,data[4],data[5])!=(mapper,pages,count):
        return None
    chip=prg+tiles[start*8192:(start+length)*8192]
    return chip if zlib.crc32(chip)==crc else None


def identify(data, targets):
    prg,chr_rom=parts(data)
    digest=sha1(prg+chr_rom).hexdigest().upper()
    if digest in targets:
        return digest,'exact'
    recovered=recovered_payload(data)
    if recovered:
        normalized=sha1(recovered).hexdigest().upper()
        if normalized in targets:
            return normalized,'overdump'
    # A copier can repeat a smaller chip. Never trim arbitrary trailing
    # bytes within declared PRG/CHR, or accept an ambiguous reduction.
    possible={sha1(p+c).hexdigest().upper() for p in mirrors(prg,16384)
              for c in mirrors(chr_rom,8192)} & targets
    if len(possible)==1:
        return possible.pop(),'mirrored'
    return digest,'unmatched'


def inventory(folder, targets):
    index=defaultdict(list)
    files=Counter()
    other=[]
    for path in sorted(folder.rglob('*')):
        if not path.is_file() or path.suffix.lower() not in ('.zip','.nes'):
            continue
        try:
            data=read_cart(path)
            key,kind=identify(data,targets)
            archive=sha256(path.read_bytes()).hexdigest()
        except (OSError,RuntimeError,BadZipFile,ValueError) as error:
            files['invalid']+=1
            other.append(dict(error=type(error).__name__,file=path.name))
            continue
        files[kind]+=1
        if kind=='unmatched':
            other.append(dict(payload=key,archive=archive))
        else:
            index[key].append((kind,path,archive))
    return index,files,other


def difference(active,idle):
    if active['image_crc']!=idle['image_crc']:
        return 'video'
    if active['memory_crc']!=idle['memory_crc']:
        return 'ram'
    return None


def retry(nes):
    # Menus may ignore a short Start tap, or reset to the same title
    # screen. Branch briefly at multiple points, retaining only the idle
    # timeline until an input changes video or internal RAM.
    for frame in range(540,1800,90):
        wait=[[90,0,0]]
        paths=[wait,[[6,8,0],[72,0,0],[12,129,0]],[[45,0,0],[45,9,9]]]
        # Use a separate, released light gun as the control for a
        # trigger pull, so connecting the device alone cannot score.
        gun=[[90,0,0,128,120,0]]
        shot=[[8,0,0,128,120,1],[82,0,0,128,120,0]]
        idle,*actions=nes.request('predict',paths=paths)
        if any(x['jammed'] or x['frame']!=frame+90 for x in [idle,*actions]):
            raise ValueError('halt or incomplete input prediction')
        for i,action in enumerate(actions,1):
            effect=difference(action,idle)
            if effect:
                if nes.request('run',moves=paths[i])!=action:
                    raise ValueError('prediction mismatch')
                return dict(effect=effect,frame=frame+90,path=i)
        unpressed,triggered=nes.request('predict',paths=[gun,shot])
        if any(x['jammed'] or x['frame']!=frame+90 for x in (unpressed,triggered)):
            raise ValueError('halt or incomplete light gun prediction')
        effect=difference(triggered,unpressed)
        if effect:
            if nes.request('run',moves=shot)!=triggered:
                raise ValueError('light gun prediction mismatch')
            return dict(effect=effect,frame=frame+90,path='zapper')
        if nes.request('run',moves=wait)!=idle:
            raise ValueError('idle prediction mismatch')
    return dict(effect=None,frame=1800)


def soak_moves(block,hz):
    # Five seconds per block. Release between Start presses and avoid
    # opposing directions. Vary the timing against periodic game loops.
    moves=[]
    for i in range(5):
        tap=8 if i==0 and block in (0,2,5,9) else 0
        direction=(128,128,16,128,64,32,128)[(5*block+i)%7]
        button=(1,2,3)[(block+i)%3]
        moves.extend([[4,tap,0],[hz//2,direction|button,0],[hz-hz//2-4,direction,0]])
    return moves


def soak_replay(nes,run,timing):
    hz=50 if timing=='pal' else 60
    samples=[]
    for block in range(12):
        if block==10:
            checkpoint=nes.export_state()
        samples.append(run(soak_moves(block,hz),540+(block+1)*5*hz))
    end=nes.export_state()
    nes.import_state(checkpoint)
    for block in (10,11):
        if run(soak_moves(block,hz),540+(block+1)*5*hz)!=samples[block]:
            raise ValueError('late replay diverged')
    if nes.export_state()!=end:
        raise ValueError('late snapshot diverged')
    return dict(samples=samples,frames=60*hz,
                static_video=len({r['image_crc'] for r in samples[-6:]})==1,
                static_ram=len({r['memory_crc'] for r in samples[-6:]})==1)


def exercise(path, timing, mapper, soak=False):
    env=dict(os.environ,BLOODNES_REGION=timing)
    with Bloodnes(path,env=env) as nes:
        timer=Timer(45,nes.proc.kill)
        timer.start()
        try:
            def run(moves, expected):
                r=nes.request('run',moves=moves)
                if r['jammed'] or r['frame']!=expected or r['mapper']!=mapper:
                    raise ValueError('halt or incomplete run')
                return signature(r)
            start=run([[180,0,0]],180)
            snapshot=nes.export_state()
            idle=run([[360,0,0]],540)
            nes.import_state(snapshot)
            active=run(MOVES,540)
            end=nes.export_state()
            nes.import_state(snapshot)
            if run(MOVES,540)!=active or nes.export_state()!=end:
                raise ValueError('nondeterministic replay')
            ticks=active['cycles']-start['cycles']
            expected=360*(33247.5 if timing=='pal' else 29780.5)
            # NTSC may spend the entire interval in forced blank.
            if not -32<=ticks-expected<=(32 if timing=='pal' else 92):
                raise ValueError('frame cadence')
            effect=difference(active,idle)
            extra={}
            if soak:
                extra['soak']=soak_replay(nes,run,timing)
                if not effect:
                    nes.import_state(end)
            response=dict(effect=effect,frame=540) if effect else retry(nes)
            return dict(**extra,status='replayed',start=start,idle=idle,active=active,response=response,
                        solid_samples=all(x['image_crc'] in SOLID for x in (start,idle,active)))
        finally:
            timer.cancel()


def evidence(paths,build):
    refs={}
    hosts=set()
    for path in paths:
        for line in path.read_text().splitlines():
            row=json.loads(line)
            if 'scan' in row:
                raise ValueError('frame scans cannot replace catalog comparison samples')
            hosts.add(row.get('host'))
            if len(hosts)>1:
                raise ValueError('inconsistent reference frontends')
            if row.get('build')!=build or len(row.get('cores',[]))!=2 or len(set(row['cores']))!=2:
                raise ValueError('reference data requires the same build and two independent cores')
            if row.get('status')=='COMPARED':
                samples=row.get('samples',[])
                if not samples or any(len(s.get('cores',[]))!=2 or 'between' not in s for s in samples):
                    raise ValueError('incomplete two-core comparison')
            key=row['sha256'],row.get('region')
            if key[1] not in ('ntsc','pal'):
                raise ValueError('reference timing missing')
            if row.get('chip_payload'):
                key=(*key,row['chip_payload'])
            if row.get('alternate_mapper') is not None:
                key=(*key,row['alternate_mapper'])
            if key in refs:
                # The generic two-pad runner marks mat inputs as unscored.
                # Pair that marker only with the very same Power Pad movie.
                old=refs[key]
                if not row.get('movie') or row['movie']!=old.get('movie'):
                    raise ValueError('duplicate reference result')
                if row['status']=='ACCESSORY' and old.get('power_pad'):
                    continue
                if old['status']!='ACCESSORY' or not row.get('power_pad'):
                    raise ValueError('duplicate reference result')
            refs[key]=row
    return refs


def chip_image(data,digest,mapper,labels):
    # Only an exact, catalog-verified pair of complete chips qualifies.
    payload=recovered_payload(data)
    if not payload or sha1(payload).hexdigest().upper()!=digest:
        raise ValueError('unverified cartridge chips')
    header=bytearray(16)
    header[:5]=data[:5]
    if data[5]==0:
        header[4]=len(payload)//16384
    header[5]=(len(payload)-header[4]*16384)//8192
    header[6]=((mapper & 15)<<4) | labels[0].get('mirror',data[6]&1)
    header[7]=mapper & 240
    return header+payload


def alternate_image(data,digest,mapper):
    # The same Gauntlet payload shipped on TR1ROM and DRROM, both
    # four-screen boards. Modify only the in-memory container.
    prg,tiles=parts(data)
    if mapper not in (4,206) or digest!='3BD76AF54A9A2760E5AF975BEEA877057F08E871' or sha1(prg+tiles).hexdigest().upper()!=digest:
        raise ValueError('unsupported alternate board')
    header=bytes([len(prg)//16384,len(tiles)//8192,(mapper&15)<<4|8,mapper&240])
    return b'NES\x1a'+header+bytes(8)+prg+tiles


def ordered_entries(entries, preferred=None):
    # New archives can contain the same chips but have different bot movies.
    # Preserve the compared archive among equal-quality matches. Continue
    # checking board geometry and reference settings independently.
    return sorted(entries,key=lambda e:(e[0],e[2]!=preferred,e[1],e[2]))


def probe(key,labels,entries,refs,alternate,soak=False,preferred=None):
    digest,timing,mapper=key
    row=dict(payload=digest,region=timing,mapper=mapper,labels=labels,status='missing')
    if not entries:
        return row
    try:
        with TemporaryDirectory() as td:
            for kind,path,archive in ordered_entries(entries,preferred):
                info=json.loads(subprocess.check_output([EXE,'info',path],timeout=10,
                                env=dict(os.environ,BLOODNES_REGION='auto')))
                if info['mapper']==mapper:
                    break
            row.update(archive=archive,match=kind,header_region=info['region'],
                       detected_mapper=info['mapper'],mirror=info['mirror'])
            mirrors={label['mirror'] for label in labels if 'mirror' in label}
            if mirrors and info['mapper']==mapper and info['mirror'] not in mirrors:
                row.update(status='wiring_mismatch')
                return row
            if info['mapper']!=mapper:
                if not alternate:
                    row.update(status='board_mismatch')
                    return row
                data=alternate_image(read_cart(path),digest,mapper)
                path=Path(td)/'alternate.nes'
                path.write_bytes(data)
                row['alternate_header']=True
            ref_key=(archive,timing,mapper) if row.get('alternate_header') else (archive,timing)
            if ref_key in refs:
                ref=refs[ref_key]
                row['comparison']=ref['status']
                row['reference_profile']={k:ref.get(k) for k in ('movie','cores','window')}
                if 'host' in ref:
                    row['reference_profile']['host']=ref['host']
                if ref['status']=='COMPARED':
                    if ref['mapper']!=mapper:
                        raise ValueError('reference board changed')
                    row['sample_count']=len(ref['samples'])
                    row['exact_frames']=[s['frame'] for s in ref['samples']
                        if any(c['error']==0 for c in s['cores'])]
                    row['review_frames']=[s['frame'] for s in ref['samples']
                        if s['between']['error']==0 and all((c['error'] or 0)>.15 for c in s['cores'])]
                    row['earlier_matches']=[s['frame'] for s in ref['samples']
                        if s.get('one_frame_earlier') and all(c['error']==0 for c in s['one_frame_earlier'])]
                    if (archive,timing,digest) in refs:
                        chip=refs[archive,timing,digest]
                        if (kind!='overdump' or chip['status']!='COMPARED' or chip['mapper']!=mapper
                                or any(chip.get(k)!=v for k,v in row['reference_profile'].items())
                                or not chip.get('movie')):
                            raise ValueError('unmatched reference chip experiment')
                        row['chip_matches']=[s['frame'] for s in chip['samples']
                            if all(c['error']==0 for c in s['cores'])]
            result=exercise(path,timing,mapper,soak)
            if kind=='overdump':
                # Check the untouched file against an independent, temporary
                # cartridge containing exactly the catalog chips. Require
                # the same wiring, mapped sizes and replay signatures.
                canonical=Path(td)/'chips.nes'
                canonical.write_bytes(chip_image(read_cart(path),digest,mapper,labels))
                chip_info=json.loads(subprocess.check_output([EXE,'info',canonical],timeout=10,
                                     env=dict(os.environ,BLOODNES_REGION='auto')))
                if info!=chip_info or result!=exercise(canonical,timing,mapper,soak):
                    raise ValueError('overdump differs from catalog chip replay')
            row.update(result)
    except (OSError,RuntimeError,ValueError,KeyError,subprocess.SubprocessError,BadZipFile) as error:
        row.update(status='error',reason=str(error)[:180])
    return row


def summarize(rows):
    replayed=[r for r in rows if r['status']=='replayed']
    def usa(cases):
        return len({x['name'] for r in cases for x in r['labels'] if x['region']=='USA'})
    return dict(cases=len(rows),payloads=len({r['payload'] for r in rows}),
                statuses=Counter(r['status'] for r in rows),
                replayed_payloads=len({r['payload'] for r in replayed}),
                replayed_by_region=Counter(r['region'] for r in replayed),
                replayed_by_match=Counter(r['match'] for r in replayed),
                region_overrides=sum(r['header_region']!=r['region'] for r in replayed),
                alternate_headers=sum(bool(r.get('alternate_header')) for r in replayed),
                usa_labels=usa(rows),replayed_usa_labels=usa(replayed),
                mapper_ids=sorted({r['mapper'] for r in rows}),
                replayed_mapper_ids=sorted({r['mapper'] for r in replayed}),
                comparisons=Counter(r['comparison'] for r in rows if 'comparison' in r),
                comparison_samples=sum(r.get('sample_count',0) for r in rows),
                exact_samples=sum(len(r.get('exact_frames',[])) for r in rows),
                cases_with_exact=sum(bool(r.get('exact_frames')) for r in rows),
                earlier_matches=sum(len(r.get('earlier_matches',[])) for r in rows),
                chip_matches=sum(len(r.get('chip_matches',[])) for r in rows),
                soak_frames=sum(r['soak']['frames'] for r in replayed if 'soak' in r),
                static_video=sum(r['soak']['static_video'] for r in replayed if 'soak' in r),
                static_both=sum(r['soak']['static_video'] and r['soak']['static_ram']
                                for r in replayed if 'soak' in r),
                review_cases=sum(bool(r.get('review_frames')) for r in rows),
                all_samples_solid=sum(r['solid_samples'] for r in replayed),
                extended_probes=sum(r['response']['frame']>540 for r in replayed),
                response=Counter(r['response']['effect'] or 'none' for r in replayed))


def changed(previous,row):
    if previous['status']!='replayed':
        return False
    if row['status']!='replayed' or any(row.get(k)!=previous[k]
            for k in ('start','active','idle','response','soak') if k in previous):
        return True
    if previous.get('comparison')!='COMPARED':
        return False
    return (row.get('comparison')!='COMPARED' or
            any(row.get('reference_profile',{}).get(k)!=v for k,v in previous.get('reference_profile',{}).items()) or
            bool(set(previous.get('exact_frames',[]))-set(row.get('exact_frames',[]))) or
            row.get('sample_count',0)<previous.get('sample_count',0) or
            bool(set(row['review_frames'])-set(previous['review_frames'])))


def checklist(path,rows):
    # One line per hardware case. Retain all market labels on the line.
    with path.open('x',newline='',encoding='utf-8') as file:
        writer=csv.writer(file)
        writer.writerow(['status','timing','mapper','boards','titles','markets','sha1',
                         'match','response','comparison','samples','exact_frames','review_frames',
                         'earlier_matches','chip_matches','soak_frames','static_video','static_ram'])
        for r in rows:
            def labels(key):
                return ' | '.join(sorted({x[key] for x in r['labels'] if x.get(key)}))
            writer.writerow([r['status'],r['region'],r['mapper'],labels('board'),labels('name'),
                             labels('region'),r['payload'],r.get('match'),r.get('response',{}).get('effect'),
                             r.get('comparison'),r.get('sample_count'),
                             *(' '.join(map(str,r.get(k,[]))) for k in ('exact_frames','review_frames','earlier_matches','chip_matches')),
                             *(r.get('soak',{}).get(k) for k in ('frames','static_video','static_ram'))])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--catalog',type=Path,default=ROOT/'.cache/licensed/nes.xml')
    parser.add_argument('--scope',choices=['nes','famicom'],default='nes')
    parser.add_argument('--fetch',action='store_true',help='fetch only pinned cartridge metadata')
    parser.add_argument('--references',type=Path,action='append',default=[],help='same-build two-core differential JSONL')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--csv',type=Path,help='also write a sortable case checklist')
    parser.add_argument('--jobs',type=int,default=6)
    parser.add_argument('--soak',action='store_true',help='extend play by a nominal minute and replay the last ten seconds')
    parser.add_argument('--require-comparisons',action='store_true',
                        help='require two-core evidence for every locally replayed case')
    parser.add_argument('--require-all',action='store_true',help='require replay coverage of every catalog case')
    parser.add_argument('--compare',type=Path,help='fail on lost replays, changed signatures or new review flags')
    args=parser.parse_args()
    if not args.folder.is_dir() or args.jobs<1:
        parser.error('supply an existing directory and a positive worker count')
    if args.output.exists() or (args.csv and (args.csv.exists() or args.output.resolve()==args.csv.resolve())):
        parser.error('output exists, choose a new report path')
    if os.getenv('BLOODNES_REGION','auto')!='auto':
        parser.error('unset BLOODNES_REGION so the catalog controls timing')
    cases=catalog(args.catalog,args.fetch,args.scope)
    targets={k[0] for k in cases}
    index,files,other=inventory(args.folder,targets)
    build=sha256(EXE.read_bytes()).hexdigest()
    refs=evidence(args.references,build)
    preferred={}
    if args.compare:
        old=json.loads(args.compare.read_text())
        if old['catalog']!=DIGEST or old.get('scope','nes')!=args.scope or (old['references'] and not refs):
            parser.error('comparison requires the same catalog and reference coverage')
        preferred={(r['payload'],r['region'],r['mapper']):r['archive']
                   for r in old['cases'] if r.get('archive') and r['status']=='replayed'}
    def check(key):
        digest,timing,mapper=key
        other_board={4:206,206:4}.get(mapper)
        alternate=(digest,timing,other_board) in cases
        return probe(key,cases[key],index[digest],refs,alternate,args.soak,preferred.get(key))
    with ThreadPoolExecutor(args.jobs) as pool:
        rows=list(pool.map(check,sorted(cases)))
    summary=summarize(rows)
    print('Local files',dict(files))
    print(json.dumps(summary,indent=2))
    failed=not summary['replayed_payloads'] or files['invalid']>0
    for row in rows:
        if row['status'] not in ('replayed','missing') or row.get('comparison') in ('HALT','ERROR'):
            failed=True
            print('FAIL',row['labels'][0]['name'],row['region'],row.get('reason',row['status']))
        if row.get('soak',{}).get('static_video'):
            print('STATIC',row['labels'][0]['name'],row['region'],'video and RAM' if row['soak']['static_ram'] else 'video')
        if row.get('exact_frames')==[]:
            print('NO EXACT SAMPLE',row['labels'][0]['name'],row['region'])
        if row.get('review_frames'):
            print('REVIEW',row['labels'][0]['name'],row['review_frames'])
    if args.compare:
        current={(r['payload'],r['region'],r['mapper']):r for r in rows}
        for previous in old['cases']:
            key=previous['payload'],previous['region'],previous['mapper']
            row=current[key]
            if changed(previous,row):
                print('CHANGED',previous['labels'][0]['name'],*key)
                failed=True
    if sha256(EXE.read_bytes()).hexdigest()!=build:
        parser.error('executable changed during benchmark')
    report=dict(catalog=DIGEST,scope=args.scope,build=build,files=files,summary=summary,cases=rows,other=other,
                references=[sha256(path.read_bytes()).hexdigest() for path in args.references])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x') as output:
        json.dump(report,output,indent=2)
    if args.csv:
        args.csv.parent.mkdir(parents=True,exist_ok=True)
        checklist(args.csv,rows)
    if args.require_comparisons:
        missing=sum(r['status']=='replayed' and r.get('comparison')!='COMPARED' for r in rows)
        if missing:
            print('INCOMPLETE',missing,'replayed cases have no two-core comparison')
            failed=True
    if args.require_all and summary['statuses']['missing']:
        print('INCOMPLETE',summary['statuses']['missing'],'catalog cases have no matching local payload')
        failed=True
    return int(failed)


if __name__=='__main__':
    raise SystemExit(main())
