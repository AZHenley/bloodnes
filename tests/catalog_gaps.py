"""List missing NES configurations and any exact *component* matches in unmatched files."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha1, sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from compatibility import DIGEST, ROOT, SYSTEMS, catalog, parts, read_cart


def components(root,missing):
    chips=defaultdict(set)
    for game in root:
        if game.get('class')!='Licensed' or game.get('subclass') in ('Unreleased','Test Cart'):
            continue
        for cart in game.findall('cartridge'):
            if cart.get('dump')!='ok':
                continue
            board=cart.find('board')
            key=cart.attrib['sha1'].upper(),SYSTEMS.get(cart.get('system')),int(board.attrib['mapper'])
            if key not in missing:
                continue
            for kind in ('prg','chr'):
                for chip in board.findall(kind):
                    if chip.get('sha1'):
                        size=int(chip.attrib['size'].removesuffix('k'))*1024
                        chips[kind,size,chip.get('sha1').upper()].add(key)
    return chips


def partial_matches(chips,folder,archives):
    # No reconstruction. Each hit refers to a complete declared region
    # from a single file, and only the corresponding chip type can match.
    matches=defaultdict(set)
    seen=set()
    for path in folder.rglob('*'):
        if not path.is_file() or path.suffix.lower() not in ('.nes','.zip'):
            continue
        archive=sha256(path.read_bytes()).hexdigest()
        if archive not in archives or archive in seen:
            continue
        seen.add(archive)
        for kind,data in zip(('prg','chr'),parts(read_cart(path))):
            chip=(kind,len(data),sha1(data).hexdigest().upper())
            for key in chips.get(chip,()):
                matches[key].add((kind,archive))
    if seen!=archives:
        raise ValueError('unmatched file set has changed, regenerate the catalog report')
    return matches


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--catalog',type=Path,default=ROOT/'.cache/licensed/nes.xml')
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--csv',type=Path,required=True)
    args=parser.parse_args()
    report=json.loads(args.report.read_text())
    cases=catalog(args.catalog,False)
    status={(r['payload'],r['region'],r['mapper']):r['status'] for r in report['cases']}
    if (report['catalog']!=DIGEST or set(cases)!=set(status) or
            set(status.values())-{'replayed','missing'}):
        parser.error('requires an NES catalog audit with no failed probes')
    missing={k for k in cases if status[k]=='missing'}
    covered_us={l['name'] for k in cases if status[k]=='replayed'
                for l in cases[k] if l['region']=='USA'}
    archives={r['archive'] for r in report['other'] if 'archive' in r}
    chips=components(ET.parse(args.catalog).getroot(),missing)
    hits=partial_matches(chips,args.folder,archives)
    rows=[]
    absent=set()
    for key in sorted(missing):
        digest,region,mapper=key
        labels=cases[key]
        new={l['name'] for l in labels if l['region']=='USA'}-covered_us
        absent.update(new)
        def names(field):
            return ' | '.join(sorted({l[field] for l in labels if l.get(field)}))
        def files(kind):
            return ' | '.join(sorted(a for t,a in hits.get(key,()) if t==kind))
        rows.append([' | '.join(sorted(new)),names('name'),names('region'),region,mapper,
                     names('board'),digest,files('prg'),files('chr')])
    with args.csv.open('x',encoding='utf8',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['uncovered_us_label','titles','markets','timing','mapper','boards',
                         'missing_payload_sha1','prg_only_archive_sha256','chr_only_archive_sha256'])
        writer.writerows(sorted(rows,key=lambda row:(not row[0],row[1],row[3],row[6])))
    print('Missing by timing',dict(Counter(k[1] for k in missing)),
          'unique payloads',len({k[0] for k in missing}),'US labels',len(absent))
    print('Partial chip matches',len(hits),'missing cases,',
          len({a for group in hits.values() for _,a in group}),'unmatched files')
    print('No cartridge credit for individual chips.')


if __name__=='__main__':
    main()
