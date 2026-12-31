"""Compile a temporary test player with a narrowly scoped instrumentation hook."""
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def build(folder, instrument):
    for name in ('src','host','.cache/include'):
        shutil.copytree(ROOT/name,folder/name)
    shutil.copy(ROOT/'package.blood',folder)
    instrument(folder)
    env = dict(os.environ,BLOOD_TOOLCHAIN='0.0.25',
               PATH=str(ROOT/'.blood/toolchain')+os.pathsep+os.environ['PATH'])
    subprocess.run(['blood','build','bloodnes.main','--release','--opt','3','-o','runner'],
                   check=True,env=env,cwd=folder)
    return folder/'runner'
