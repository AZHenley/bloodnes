"""JSNES diagnostics and warmed-up throughput. See docs/testing.md for setup."""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from select import select
from statistics import median, geometric_mean
import subprocess
from tempfile import TemporaryDirectory

from coin_compare import score
from compare import ROOT
from compatibility import read_cart
from diagnostics import coin_result, library
from gameplay import SCRIPTS, controls
from mapperel import check_ram, expected
from vrc import EXPECTED


@contextmanager
def host(package):
    with subprocess.Popen(['node', ROOT/'tests/jsnes.mjs', package], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as proc:
        def request(cart, movie, **kwargs):
            payload = dict(cart=str(cart), movie=str(movie), **kwargs)
            print(json.dumps(payload), file=proc.stdin, flush=True)
            if not select([proc.stdout], [], [], 60)[0]:
                proc.kill()
                raise TimeoutError('JSNES host did not respond')
            return json.loads(proc.stdout.readline())
        try:
            yield request
        finally:
            proc.stdin.close()
            proc.wait(timeout=10)


def warm(package, paths, folder):
    movie, cart = folder/'buttons.bin', folder/'game.nes'
    rates = []
    for i, path in enumerate(paths):
        movie.write_bytes(controls(SCRIPTS[i%2], 1500))
        cart.write_bytes(read_cart(path))
        with host(package) as js:
            runs = [js(cart, movie) for _ in range(6)]
            speeds = [1500000/r.pop('ms') for r in runs]
            if any(r != runs[0] for r in runs):
                raise ValueError('Inconsistent JSNES results')
            rates.append(median(speeds[2:]))
            print('Game', i, 'warmed JSNES fps', rates[-1], 'trials', speeds[2:], runs[0], flush=True)
    print('Warmed JSNES geometric mean', geometric_mean(rates))


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f'Unexpected input {path.name}')
    return data


def diagnostics(js, folder):
    movie = folder/'inputs.bin'
    tests = ROOT/'tests'
    coin, = (row.split()[0] for row in (tests/'diagnostics.sha256').read_text().splitlines()
             if row.endswith(' extra/AccuracyCoin.nes'))
    cart = library()/'Diagnostics/extra/AccuracyCoin.nes'
    verified(cart, coin)
    for n in [5400, 16200]:
        pads = bytearray(n*2)
        pads[89*2] = 8
        movie.write_bytes(pads)
        reply = js(cart, movie, ram=True, tiles=True)
        if 'error' in reply:
            print('AccuracyCoin', reply['error'])
            break
        result = score(bytes.fromhex(reply['ram'])[0x400:0x499])
        print('AccuracyCoin', n, result, flush=True)
        if not result.startswith('INCOMPLETE'):
            verdict, text = coin_result(bytes.fromhex(reply['tiles']),bytes.fromhex(reply['ram'])[0x400:0x499])
            if verdict != 'SCORE' or text.split()[0] != result.split()[0]:
                raise ValueError('AccuracyCoin screen and RAM results disagree')
            break
    for suite, where, frames in [('mapperel', 'HolyMapperel', 450), ('vrctest', 'Hardware/vrctest', 120)]:
        movie.write_bytes(bytes(frames*2))
        tally = Counter()
        for line in (tests/(suite+'.sha256')).read_text().splitlines():
            digest, name = line.split()
            cart = library()/where/name
            data = verified(cart, digest)
            reply = js(cart, movie, ram=True)
            if 'error' in reply:
                reason, detail = 'error', reply['error']
            else:
                ram = bytes.fromhex(reply['ram'])
                if suite == 'mapperel':
                    detail = check_ram(ram[0x15:0x21], expected(data))
                else:
                    detail = None if ram[0x80:0x89] == EXPECTED[digest] else 'wrong report'
                reason = 'mismatch' if detail else 'pass'
            tally[reason] += 1
            if detail:
                print(name, detail)
        print(suite, dict(tally), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('package', type=Path)
    p.add_argument('--warm', nargs=4, type=Path, help='four games in README order')
    args = p.parse_args()
    with TemporaryDirectory() as td:
        if args.warm:
            warm(args.package, args.warm, Path(td))
        else:
            with host(args.package) as js:
                diagnostics(js, Path(td))
