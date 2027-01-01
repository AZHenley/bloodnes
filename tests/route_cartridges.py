"""Audit the cartridge metadata on controller recordings tried on alternate files.

All comparisons are read-only. A header match verifies the recorded file
checksum against the local game data with just a different 16-byte prefix.
It does not imply that different board or mirroring settings are equivalent.
"""
import argparse
import base64
from collections import defaultdict
import csv
from hashlib import md5, sha1, sha256
from io import BytesIO
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from catalog_triage import SOURCES
from compatibility import read_cart, ROOT
from endings import cartridges
from route_inputs import member, unpack


def recorded_hash(raw):
    if raw.startswith(b'FCM\x1a'):
        return raw[32:48].hex()
    if raw.startswith(b'PK'):
        with ZipFile(BytesIO(raw)) as archive:
            header = member(archive, 'Header.txt', limit=1024*1024)
        match = re.search(rb'^(?:SHA1|MD5) ([a-fA-F0-9]+)\s*$', header, re.M)
        return match[1].decode().lower() if match else ''
    match = re.search(rb'^romChecksum 0x([0-9A-Fa-f]{32})\s*$', raw.split(b'\n|', 1)[0], re.M)
    if match:
        return match[1].decode().lower()
    match = re.search(rb'^romChecksum base64:(\S+)', raw.split(b'\n|', 1)[0], re.M)
    return base64.b64decode(match[1], validate=True).hex() if match else ''


def catalog(folder):
    labels = defaultdict(set)
    for name, checksum in SOURCES.items():
        data = (folder/(name+'.dat')).read_bytes()
        if sha256(data).hexdigest() != checksum:
            raise ValueError(f'unexpected {name} metadata checksum')
        for line in data.decode().splitlines():
            row = re.search(r'rom \( name "(.*?)" size \d+ .*?md5 (\w+) sha1 (\w+)', line)
            if row:
                for digest in row.group(2, 3):
                    labels[digest.lower()].add(name+' / '+row[1])
    return labels


def identify(image, digest):
    if len(digest) not in (32, 40) or not digest.strip('0'):
        return 'unrecorded', ''
    checksum = md5 if len(digest) == 32 else sha1
    body = image[16:]
    if checksum(image).hexdigest() == digest:
        return 'image', image[:16].hex()
    if checksum(body).hexdigest() == digest:
        return 'payload', ''
    # Common iNES headers strip copier text and NES 2.0 fields. Account for
    # differences in mirroring, battery flags and the PRG RAM size byte.
    if image.startswith(b'NES\x1a'):
        mapper = 0 if image[7:16] == b'DiskDude!' else image[7] & 0xf0
        for flags in (image[6], image[6] ^ 1, image[6] ^ 2, image[6] ^ 3):
            for ram in (0, 1):
                header = image[:6]+bytes([flags, mapper, ram])+bytes(7)
                if checksum(header+body).hexdigest() == digest:
                    return 'header', header.hex()
    return 'unconfirmed', ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roms', type=Path)
    parser.add_argument('--inputs', type=Path, default=ROOT/'.cache/campaign/inputs')
    parser.add_argument('--cache', type=Path, default=ROOT/'.cache/licensed')
    args = parser.parse_args()
    files = cartridges(args.roms)
    labels = catalog(args.cache)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['route','game','match','recorded_checksum','matching_header','catalog'])
    with (ROOT/'tests/playthroughs.csv').open() as file:
        for row in csv.DictReader(file):
            if not row['observation'].startswith(('Alternate cartridge.', 'Different header.')):
                continue
            if not re.fullmatch('s?[0-9]+', row['movie']) or row['source'] != 'tasvideos':
                raise ValueError('invalid movie ID')
            raw = unpack((args.inputs/(row['movie']+'.zip')).read_bytes())
            if sha256(raw).hexdigest() != row['input_sha256']:
                raise ValueError('unexpected input checksum on '+row['route'])
            digest = recorded_hash(raw)
            image = read_cart(files[row['cart_sha256']])
            kind, header = identify(image, digest)
            writer.writerow([row['route'], row['game'], kind, digest, header,
                             ' | '.join(sorted(labels.get(digest, ())))])


if __name__ == '__main__':
    main()
