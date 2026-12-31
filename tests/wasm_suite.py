"""Run Bloodnes test scripts against the web build without replacing the native executable."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    if not args or not (ROOT / 'tests' / args[0]).is_file() or Path(args[0]).name!=args[0]:
        raise SystemExit('usage: python3 tests/wasm_suite.py script.py [arguments with absolute paths]')
    with TemporaryDirectory() as work:
        stage = Path(work)
        # Several existing test runners deliberately resolve bin/bloodnes from
        # their own source tree. Stage only scripts and manifests beside Wasm.
        for directory in ('tests','tools'):
            shutil.copytree(ROOT/directory,stage/directory,ignore=shutil.ignore_patterns('__pycache__'))
        (stage/'bin').mkdir()
        (stage/'bin/bloodnes').symlink_to(ROOT/'tests/wasm.mjs')
        (stage/'.cache').mkdir()
        for directory in ('endings/inputs','licensed/nes.xml'):
            src = ROOT/'.cache'/directory
            dest = stage/'.cache'/directory
            if src.exists():
                dest.parent.mkdir(exist_ok=True,parents=True)
                if src.is_dir():
                    shutil.copytree(src,dest)
                else:
                    shutil.copyfile(src,dest)
        return subprocess.run([sys.executable,stage/'tests'/args[0],*args[1:]],cwd=stage,
                              env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')).returncode


if __name__=='__main__':
    raise SystemExit(run(sys.argv[1:]))
