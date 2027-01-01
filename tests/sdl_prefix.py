"""Build on Linux with an SDL3 that only pkg-config can find, then check which copy the player loads."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]


def sdl(name):
    return Path(subprocess.check_output(['pkg-config','--variable='+name,'sdl3'],text=True).strip())


def main():
    if sys.platform!='linux':
        raise SystemExit('The Mac library folder is fixed in package.blood. Run this on Linux.')
    with TemporaryDirectory() as tmp:
        prefix=Path(tmp)/'prefix'
        checkout=Path(tmp)/'checkout'
        (prefix/'lib/pkgconfig').mkdir(parents=True)
        for file in sdl('libdir').glob('libSDL3.so*'):
            shutil.copy(file,prefix/'lib')
        shutil.copytree(sdl('includedir')/'SDL3',prefix/'include/SDL3')
        (prefix/'lib/pkgconfig/sdl3.pc').write_text(
            f'libdir={prefix}/lib\nincludedir={prefix}/include\nName: sdl3\nDescription: SDL3\nVersion: 3\n'
            'Libs: -L${libdir} -lSDL3\nCflags: -I${includedir}\n')
        for name in ('src','host'):
            shutil.copytree(ROOT/name,checkout/name)
        for name in ('dev','package.blood'):
            shutil.copy(ROOT/name,checkout)
        env={k:v for k,v in os.environ.items() if k not in ('BLOOD_CC','BLOOD_DB')}
        env['PKG_CONFIG_PATH']=str(prefix/'lib/pkgconfig')
        subprocess.run(['./dev','build'],cwd=checkout,env=env,check=True)
        loaded=subprocess.check_output(['ldd','bin/bloodnes'],cwd=checkout,text=True)
        assert str(prefix/'lib/libSDL3.so') in loaded, loaded
    print('PASS the player links and loads the SDL3 that pkg-config names')


if __name__=='__main__':
    main()
