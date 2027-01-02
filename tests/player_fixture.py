"""Compile a temporary test player with a narrowly scoped instrumentation hook."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def build(folder, instrument):
    for name in ('src','host','.cache/include'):
        shutil.copytree(ROOT/name,folder/name)
    # Probes also call SDL directly and may substitute individual APIs.
    package = (ROOT/'package.blood').read_text()
    (folder/'package.blood').write_text(package.replace('c_flags: ["-DBN_LOAD_SDL"]', 'libs: ["SDL3"]'))
    instrument(folder)
    env = dict(os.environ,BLOOD_TOOLCHAIN='0.0.25',
               PATH=str(ROOT/'.blood/toolchain')+os.pathsep+os.environ['PATH'])
    # Blood builds the checkout that owns BLOOD_DB, not the folder it runs in.
    env.pop('BLOOD_DB',None)
    subprocess.run(['blood','build','bloodnes.main','--release','--opt','3','-o','runner'],
                   check=True,env=env,cwd=folder)
    return folder/'runner'


def mark(folder):
    source = folder/'src/main.blood'
    text = source.read_text()
    assert text.count('"unknown command"')==1
    source.write_text(text.replace('"unknown command"','"staged copy"'))


def main():
    with TemporaryDirectory() as tmp:
        os.environ['BLOOD_DB'] = str(Path(tmp)/'store')
        subprocess.run([ROOT/'dev','build'],check=True)
        folder = Path(tmp)/'copy'
        folder.mkdir()
        rom = folder/'probe.nes'
        rom.write_bytes(probe())
        result = subprocess.run([build(folder,mark),'nothing',rom],capture_output=True,text=True)
        assert result.stderr.strip()=='staged copy', result.stderr
    print('PASS a store that belongs to the checkout leaves staged builds alone')


if __name__=='__main__':
    from protocol import probe
    main()
