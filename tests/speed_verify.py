"""Check optimized native and Wasm builds against earlier binaries, outside timing runs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compare import ROOT, run
from compatibility import read_cart
from gameplay import SCRIPTS, controls
from speed_suite import games, resolve


def verify(row, path, native, wasm):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        cart = folder / 'cart.nes'
        pad = folder / 'inputs.bin'
        cart.write_bytes(read_cart(path))
        pad.write_bytes(controls(SCRIPTS[int(row['script'])], 1500))
        env = dict(os.environ, BLOODNES_BENCH_PCM='1')
        reports = []
        for exe in (native, ROOT/'bin/bloodnes', ROOT/'tests/wasm.mjs'):
            _, report, _ = run([exe, 'bench', cart, pad], folder, env, 1500)
            if 'pcm_hash' not in report or (reports and report != reports[0]):
                raise ValueError(f"{row['game']}: output mismatch with {exe.name}: {reports} vs {report}")
            reports.append(report)
        p = subprocess.run(['node', ROOT/'tests/speed_verify.mjs', cart, pad, wasm],
                           capture_output=True, text=True, timeout=90)
        if p.returncode:
            raise ValueError(f"{row['game']}: {p.stderr}")
        checks = json.loads(p.stdout)
        if checks['samples'] != reports[0]['samples'] or checks['frames'] != 1500 or checks['states'] != 5:
            raise ValueError(f"{row['game']}: incomplete comparison {checks}")
        return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--reference', type=Path, required=True, help='previous native binary')
    parser.add_argument('--wasm-reference', type=Path, required=True, help='previous bloodnes.wasm')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    native = args.reference.resolve(strict=True)
    wasm = args.wasm_reference.resolve(strict=True)
    if native.samefile(ROOT/'bin/bloodnes') or wasm.samefile(ROOT/'bin/web/bloodnes.wasm'):
        parser.error('keep separate copies of both reference binaries')
    paths = resolve(args.folder)
    rows = games()
    with ThreadPoolExecutor(args.jobs) as pool:
        tasks = [pool.submit(verify, row, path, native, wasm) for row, path in zip(rows, paths)]
        results = []
        for row, task in zip(rows, tasks):
            results.append(task.result())
            print('PASS', row['game'], flush=True)
    print(len(results), 'games', {key: sum(r[key] for r in results) for key in results[0]})


if __name__ == '__main__':
    main()
