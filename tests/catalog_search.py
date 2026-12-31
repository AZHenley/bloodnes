"""Find external catalog records for missing NES or Famicom configurations."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from catalog_triage import metadata
from compatibility import DIGEST, ROOT, cartridges, catalog

MAME = ('https://raw.githubusercontent.com/mamedev/mame/'
        'f8e4e45120768779b55cdfd682e505f26216baf3/hash/nes.xml')
CHECKSUM = '3fcf70654c9f468fd3a69d358c5c69c97ce59b0777b75bec8af56c0afa1fe330'
PROFILE = 'https://arcade.vastheman.com/minimaws/softwarelist/nes/'
FIELDS = ('uncovered_us', 'titles', 'type', 'timing', 'mapper', 'new_mapper',
          'markets', 'cartridges', 'boards', 'bytes', 'crc32', 'payload_sha1',
          'no_intro', 'mame', 'profiles')


def mame_catalog(directory, fetch):
    path = directory / 'mame.xml'
    if not path.exists() and fetch:
        with urlopen(MAME, timeout=30) as stream:
            data = stream.read(8 * 1024**2)
        if sha256(data).hexdigest() != CHECKSUM:
            raise ValueError('unexpected MAME download')
        directory.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    data = path.read_bytes()
    if sha256(data).hexdigest() != CHECKSUM:
        raise ValueError('wrong MAME checksum')
    return mame_index(ET.fromstring(data))


def mame_chips(part):
    # Reject partial, interleaved or suspect records, even if the other chips match.
    chips = []
    for kind in ('prg', 'chr'):
        for area in part.findall(f'dataarea[@name="{kind}"]'):
            offset = 0
            last_size = None
            for rom in area.findall('rom'):
                if (rom.get('status', 'good') != 'good'
                        or int(rom.get('offset', '0'), 0) != offset):
                    return ()
                size = int(rom.attrib['size'], 0)
                offset += size
                # NROM-128 maps one physical chip at two CPU addresses.
                if rom.get('loadflag') == 'reload' and size == last_size and not rom.get('sha1'):
                    continue
                if rom.get('loadflag') or not rom.get('sha1'):
                    return ()
                chips.append((kind, size, rom.attrib['sha1'].upper()))
                last_size = size
            if offset != int(area.attrib['size'], 0):
                return ()
    return tuple(chips)


def mame_index(root):
    index = defaultdict(set)
    for game in root.findall('software'):
        for part in game.findall('part[@interface="nes_cart"]'):
            chips = mame_chips(part)
            if chips:
                index[chips].add((game.attrib['name'], game.findtext('description')))
    return index


def kind(game, cart):
    if cart.get('prototype') == '1':
        return 'prototype'
    if game.get('subclass') == 'Competition':
        return 'competition'
    return 'retail'


def join(items):
    return ' | '.join(sorted(set(items)))


def search(root, report, no_intro, mame):
    records = defaultdict(list)
    for key, game, cart in cartridges(root, report['scope']):
        records[key].append((game, cart))
    status = {(r['payload'], r['region'], r['mapper']): r['status'] for r in report['cases']}
    if (report['catalog'] != DIGEST or set(status) != set(records)
            or len(status) != len(report['cases']) or set(status.values()) - {'missing', 'replayed'}):
        raise ValueError('need a complete audit with no failed probes')

    covered = {g.get('name') for key in records if status[key] == 'replayed'
               for g, c in records[key] if g.get('region') == 'USA' and kind(g, c) == 'retail'}
    mappers = {k[2] for k in records if status[k] == 'replayed'}
    rows = []
    for key, group in records.items():
        if status[key] != 'missing':
            continue
        digest, timing, mapper = key
        names, matches, labels, sizes = set(), set(), set(), set()
        for game, cart in group:
            board = cart.find('board')
            chips = tuple((tag, int(c.attrib['size'].removesuffix('k')) * 1024,
                           c.get('sha1', '').upper())
                          for tag in ('prg', 'chr') for c in board.findall(tag))
            size = sum(chip[1] for chip in chips)
            sizes.add(size)
            names.update(no_intro.get((size, digest), ()))
            matches.update(mame.get(chips, ()))
            label = game.get('catalog') or game.get('region')
            if cart.get('revision'):
                label += ' Rev ' + cart.get('revision')
            labels.add(label)
        us = {g.get('name') for g, c in group if g.get('region') == 'USA'
              and kind(g, c) == 'retail'} - covered
        types = {kind(g, c) for g, c in group}
        rows.append(dict(uncovered_us=join(us), titles=join(g.get('name') for g, c in group),
                         type='retail' if 'retail' in types else join(types),
                         timing=timing, mapper=mapper, new_mapper=mapper not in mappers,
                         markets=join(g.get('region') for g, c in group),
                         cartridges=join(labels), boards=join(c.find('board').get('type') or '?'
                                                           for g, c in group),
                         bytes=join(map(str, sizes)), crc32=join(c.get('crc') for g, c in group),
                         payload_sha1=digest, no_intro=join(n.removesuffix('.unh') for n in names),
                         mame=join(desc for code, desc in matches),
                         profiles=join(PROFILE + code for code, desc in matches)))
    return sorted(rows, key=lambda r: (not r['uncovered_us'], r['type'] != 'retail',
                                       r['timing'], r['titles'], r['payload_sha1']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT / '.cache/licensed')
    parser.add_argument('--fetch', action='store_true', help='download pinned metadata only')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--csv', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    path = args.cache / 'nes.xml'
    catalog(path, args.fetch, report['scope'])
    rows = search(ET.parse(path).getroot(), report, metadata(args.cache, 'no-intro', args.fetch),
                  mame_catalog(args.cache, args.fetch))
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print('Missing', len(rows), dict(Counter((r['type'], r['timing']) for r in rows)))
    print('Uncovered US retail titles', len({t for r in rows for t in r['uncovered_us'].split(' | ') if t}))
    print('Catalog matches', dict(Counter((bool(r['no_intro']), bool(r['mame'])) for r in rows)),
          '(No-Intro, MAME)')


if __name__ == '__main__':
    main()
