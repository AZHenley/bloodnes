"""Build the Mac app twice with stand-in compilers. Each build must install the player as a new file."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]


def main():
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        shutil.copytree(ROOT/'host/mac',folder/'host/mac')
        for name in ('bin','tools','stubs'):
            (folder/name).mkdir()
        shutil.copy(ROOT/'tools/video.py',folder/'tools')
        for name in ('swiftc','codesign'):
            stub=folder/'stubs'/name
            stub.write_text('#!/bin/sh\n')
            stub.chmod(0o755)
        env=dict(os.environ,PATH=str(folder/'stubs')+os.pathsep+os.environ['PATH'])
        player=folder/'bin/Bloodnes.app/Contents/MacOS/bloodnes'
        # A second name keeps the first player's file, as the kernel does while it caches the signature.
        kept=folder/'first player'
        for build in ('first','second'):
            source = folder/'bin/bloodnes'
            source.write_text(build)
            source.chmod(0o755)
            subprocess.run(['sh','host/mac/build.sh'],cwd=folder,env=env,check=True)
            if build=='first':
                os.link(player,kept)
        assert player.read_text()=='second'
        assert kept.read_text()=='first', 'the second build rewrote the signed player in place'
        assert os.access(player, os.X_OK), 'the installed player lost its executable bit'
        # A copy failure must leave the previous player available.
        source.unlink()
        result=subprocess.run(['sh','host/mac/build.sh'],cwd=folder,env=env,capture_output=True)
        assert result.returncode!=0
        assert player.is_file() and player.read_text()=='second', 'failed copy removed the previous player'
        assert not list(player.parent.glob('.bloodnes.*')), 'temporary player left in the bundle'
    print('PASS fresh player on rebuild and preserved player on copy failure')


if __name__=='__main__':
    main()
