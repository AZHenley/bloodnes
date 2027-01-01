"""Check the desktop movie format, replay and synchronized export with a generated probe."""
import json
import os
import shlex
from pathlib import Path
from subprocess import check_output, run
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from protocol import probe
from agent import EXE
import video as exporter

# Set the backdrop to red ($16) after each poll and loop.
PAINT=bytes.fromhex('a9 3f 8d 06 20 a9 00 8d 06 20 a9 16 8d 07 20 a9 3f 8d 06 20 a9 00 8d 06 20 4c 00 80')
LABELS=dict(color_range='tv',color_space='bt709',color_primaries='bt709',color_transfer='bt709')

def center(picture):
    # RGB in the middle of the last frame. Read video as BT.709, like Chrome and mpv.
    return tuple(check_output(['ffmpeg','-loglevel','error','-i',picture,'-vf','scale=in_color_matrix=bt709,crop=2:2',
                               '-pix_fmt','rgb24','-f','rawvideo','-'])[-3:])

def test(folder,region):
    env=dict(os.environ,SDL_VIDEO_DRIVER='dummy',SDL_AUDIO_DRIVER='dummy',SDL_RENDER_DRIVER='software',
             BLOODNES_REGION=region)
    rom=folder/'controller probe.nes'
    image=bytearray(probe())
    end=image.index(bytes.fromhex('4c 00 80'))
    image[end:end+len(PAINT)]=PAINT
    rom.write_bytes(image)
    movie=folder/'controls.bin'
    clip=folder/'movie.mp4'
    def result(*args):
        return json.loads(check_output([EXE,args[0],rom,*args[1:]],env=env))
    record=result('record',movie,'12')
    assert movie.read_bytes()==bytes(24) and result('watch',movie)==record
    # Inputs stay in memory until the session ends, so a destination that
    # cannot hold them must be refused before the first frame.
    for name in (movie,folder/'missing/new.bin',''):
        refused=run([EXE,'record',rom,name,'5'],env=dict(env,BLOODNES_TIMING='1'),capture_output=True,text=True)
        played=refused.stderr.count('bloodnes-timing ')
        assert refused.returncode==1 and played==0,f'record {name}: exit {refused.returncode} after {played} frames'
    # A player that cannot start leaves no empty file behind.
    unused=folder/'unused.bin'
    assert run([EXE,'record',rom,unused,'5'],env=dict(env,SDL_VIDEO_DRIVER='none'),capture_output=True).returncode==1
    assert not unused.exists()
    movie.write_bytes(b'X')
    assert run([EXE,'watch',rom,movie],env=env,capture_output=True).returncode!=0
    movie.write_bytes(bytes([128,1,129,3])*30)
    assert result('watch',movie)==result('run','60',folder/'out.png',movie)
    run([sys.executable,'tools/video.py',rom,clip,'--inputs',movie],env=env,check=True)
    streams=json.loads(check_output(['ffprobe','-loglevel','error','-show_streams','-of','json',clip]))['streams']
    video,audio=streams
    assert video['codec_name']=='h264' and video['nb_frames']=='60'
    assert audio['codec_name']=='aac' and audio['sample_rate']=='48000'
    skew=abs(float(video['duration'])-float(audio['duration']))
    assert skew<0.021,skew
    game,shown=center(folder/'out.png'),center(clip)
    assert game==(180,50,13) and max(abs(a-b) for a,b in zip(game,shown))<=6,(game,shown)
    assert {k:video.get(k) for k in LABELS}==LABELS
    assert movie.read_bytes()==bytes([128,1,129,3])*30
    if region=='ntsc':
        # Simulate Escape after 12 frames, then force an encoder failure.
        player=folder/'bounded player'
        player.write_text('#!/bin/sh\nif [ "$1" = record ]; then set -- "$@" 12; fi\nexec '+
                          shlex.quote(str(EXE))+' "$@"\n')
        player.chmod(0o700)
        live=folder/'live.mp4'
        recovery=folder/'live.mp4.bin'
        command=[sys.executable,'tools/video.py',rom,live,'--player',player]
        assert run([*command,'--ffmpeg','/usr/bin/false'],env=env,capture_output=True).returncode!=0
        assert not live.exists() and recovery.read_bytes()==bytes(24)
        assert run(command,env=env,capture_output=True).returncode!=0
        # Fill the disk while the finished video is copied to its destination.
        def full(src,dst):
            dst.write(src.read(1000))
            raise OSError('disk full')
        retry=[*command,'--inputs',recovery]
        with patch('shutil.copyfileobj',full), patch('sys.argv',list(map(str,retry[1:]))), patch.dict(os.environ,env):
            try:
                exporter.main()
            except OSError as error:
                assert str(error)=='disk full'
            else:
                raise AssertionError('ignored a failed copy')
        assert not live.exists(),'left a cut MP4'
        run(retry,env=env,capture_output=True,check=True)
        assert live.exists() and recovery.exists()
        live.unlink()
        recovery.unlink()
        run(command,env=env,capture_output=True,check=True)
        assert live.exists() and not recovery.exists()
        print('PASS recovery and retry after interrupted video export')
        # Argparse exits 2 before the race, the session or the encoder starts.
        def tool(name,*args):
            return run([sys.executable,f'tools/{name}.py',rom,*args],env=env,capture_output=True).returncode
        attempt,dangling=folder/'attempt.bin',folder/'dangling.bin'
        dangling.symlink_to('nowhere')
        assert tool('race','--frames','5','--output',attempt)==0 and attempt.read_bytes()==bytes(10)
        for name in (folder/'missing/attempt.bin',dangling,attempt):
            assert tool('race','--frames','5','--output',name)==2,name
        for args in ([],['--inputs',movie]):
            assert tool('video',folder/'missing/movie.mp4','--player',player,*args)==2,args
        print('PASS race and video refuse an unusable destination before they start')
    print(f"PASS {region} recording, playback and 60-frame MP4 export, duration gap {skew*1000:.2f} ms")

for region in ('ntsc','pal'):
    with TemporaryDirectory() as tmp:
        test(Path(tmp),region)
