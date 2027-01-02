"""Build an optional comparison host from a local, unmodified Lemurs checkout."""
import argparse
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CRATE = Path('Lemurs/NES/crates/accelerator')


def renderer():
    # Share both the palette and the indexed-to-RGB renderer with Bloodnes.
    # Lemurs provides two full planes and no list of unchanged scanlines.
    source = (ROOT/'src/display.blood').read_text()
    colors = re.findall(r'0x[0-9A-Fa-f]{6}\b', source)
    if len(colors) != 512:
        raise ValueError('Expected eight 64-color emphasis banks')
    return '''#include "host/raster.h"
uint32_t measure(const uint8_t *colors, const uint8_t *banks, size_t n, uint32_t hash) {
    static const uint32_t palette[512] = {''' + ','.join(colors) + '''};
    raster(colors, banks, n, palette, NULL);
    return raster_hash(hash);
}
'''


def build(repo, output):
    repo = repo.resolve(strict=True)
    crate = repo/CRATE
    rustc = os.environ.get('RUSTC', 'rustc')
    cc = os.environ.get('CC', 'cc')
    git = ['git', '-C', repo]
    revision = subprocess.check_output([*git, 'rev-parse', 'HEAD'], text=True).strip()
    if subprocess.check_output([*git, 'status', '--porcelain', '--', CRATE]):
        raise ValueError('The Lemurs accelerator has local changes')
    print('Lemurs', revision, flush=True)
    subprocess.run([rustc, '--version'], check=True)
    # The accelerator has no runtime dependencies. Its own build.rs selects
    # these checked-in Lean-generated kernels for LEMURS_RUSTDOC=1. Compile
    # the native crate directly without requiring Cargo or Lean.
    env = dict(os.environ, OUT_DIR=str(crate/'wasm'), LEMURS_COMMIT=revision[:7])
    common = [rustc, '--edition=2024', '-Copt-level=3', '-Ccodegen-units=1']
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        archive = work/'liblemurs_nes_accelerator.rlib'
        rgb = work/'rgb.c'
        obj = work/'rgb.o'
        rgb.write_text(renderer())
        subprocess.run([cc, '-O3', '-I', ROOT, '-c', rgb, '-o', obj], check=True)
        subprocess.run([*common, '--crate-type=rlib', '--crate-name=lemurs_nes_accelerator',
                        '-Cembed-bitcode=yes', crate/'src/lib.rs', '-o', archive], env=env, check=True)
        subprocess.run([*common, '-Clto=fat', '--extern', f'lemurs_nes_accelerator={archive}',
                        f'-Clink-arg={obj}', ROOT/'tests/lemurs_host.rs', '-o', output],
                       env=env, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT/'.cache/lemurs-host')
    args = parser.parse_args()
    build(args.repo, args.output)
