"""Classify unmatched local archives with pinned metadata. Never award compatibility credit."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha1, sha256
from pathlib import Path
import re
from urllib.request import urlopen

from compatibility import ROOT, catalog, identify, parts, read_cart

REVISION='ebd053693daaf0b355afad39ef9a0d4d0c892f2f'
SOURCES={
    'no-intro':'acfd36bc7805cd453a50ebcf92c9b19c8090fc2180bcbc0f414c11df26fce25e',
    'tosec':'1f53f19df851d5b63bd4216b599eeb8a641d4431359e4d348c292181997b6ddd',
}
ENTRY=re.compile(r'^\s*rom \( name "(.*?)" size (\d+) .*?sha1 ([a-fA-F0-9]{40})\b')
FIELDS=['archive_sha256','payload_sha1','image_sha1','category','no_intro','tosec']


def metadata(directory,name,fetch):
    path=directory/(name+'.dat')
    if not path.is_file() and fetch:
        url=(f'https://raw.githubusercontent.com/libretro/libretro-database/{REVISION}/'
             f'metadat/{name}/Nintendo%20-%20Nintendo%20Entertainment%20System.dat')
        with urlopen(url,timeout=30) as response:
            data=response.read(8*1024*1024)
        if sha256(data).hexdigest()!=SOURCES[name]:
            raise ValueError(f'unexpected {name} metadata download')
        directory.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    data=path.read_bytes()
    if sha256(data).hexdigest()!=SOURCES[name]:
        raise ValueError(f'wrong {name} metadata checksum')
    return entries(data.decode('utf-8'),'.unh' if name=='no-intro' else '.nes')


def entries(text,extension):
    table=defaultdict(set)
    for line in text.splitlines():
        match=ENTRY.match(line)
        if match:
            title,size,digest=match.groups()
            if title.lower().endswith(extension):
                table[int(size),digest.upper()].add(title)
    return table


def tag(title):
    if '(Proto' in title:
        return 'prototype'
    if '(Unl)' in title:
        return 'unlicensed'
    if '(Japan)' in title:
        return 'Japan'
    return 'other'


def classify(data,no_intro,tosec):
    # A No-Intro .unh identifies the declared chips only. TOSEC .nes
    # identifies the entire image, including copier signatures and footers.
    payload=b''.join(parts(data))
    chip=sha1(payload).hexdigest().upper()
    image=sha1(data).hexdigest().upper()
    names=no_intro.get((len(payload),chip),set())
    images=tosec.get((len(data),image),set())
    categories={tag(title) for title in names}
    if names:
        category='No-Intro '+(categories.pop() if len(categories)==1 else 'ambiguous')
    elif images:
        # A TOSEC listing by itself conveys neither licensing nor quality.
        category='TOSEC only'
    else:
        category='unidentified'
    return dict(payload_sha1=chip,image_sha1=image,category=category,
                no_intro=' | '.join(sorted(names)),tosec=' | '.join(sorted(images)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--fetch',action='store_true',help='download missing metadata only')
    parser.add_argument('--cache',type=Path,default=ROOT/'.cache/licensed')
    parser.add_argument('--csv',type=Path,required=True)
    args=parser.parse_args()
    if not args.folder.is_dir() or args.csv.exists():
        parser.error('supply an existing game folder and unused output path')
    targets={key[0] for key in catalog(args.cache/'nes.xml',args.fetch)}
    databases=[metadata(args.cache,name,args.fetch) for name in ('no-intro','tosec')]
    rows=[]
    for path in sorted(args.folder.rglob('*')):
        if not path.is_file() or path.suffix.lower() not in ('.nes','.zip'):
            continue
        data=read_cart(path)
        if identify(data,targets)[1]=='unmatched':
            rows.append(dict(archive_sha256=sha256(path.read_bytes()).hexdigest(),
                             **classify(data,*databases)))
    args.csv.parent.mkdir(parents=True,exist_ok=True)
    with args.csv.open('x',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print('Unmatched files',len(rows),dict(Counter(r['category'] for r in rows)))


if __name__=='__main__':
    main()
