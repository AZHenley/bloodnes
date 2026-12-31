"""Check the desktop movie format, replay and synchronized export with a generated probe."""
import json
import os
from pathlib import Path
from subprocess import check_output, run
import sys
from tempfile import TemporaryDirectory

from protocol import probe
from agent import EXE

def test(folder,region):
    env=dict(os.environ,SDL_VIDEO_DRIVER='dummy',SDL_AUDIO_DRIVER='dummy',SDL_RENDER_DRIVER='software',
             BLOODNES_REGION=region)
    rom=folder/'controller probe.nes'
    rom.write_bytes(probe())
    movie=folder/'controls.bin'
    clip=folder/'movie.mp4'
    def result(*args):
        return json.loads(check_output([EXE,args[0],rom,*args[1:]],env=env))
    record=result('record',movie,'12')
    assert movie.read_bytes()==bytes(24) and result('watch',movie)==record
    assert run([EXE,'record',rom,movie,'5'],env=env,capture_output=True).returncode!=0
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
    print(f"PASS {region} recording, playback and 60-frame MP4 export, duration gap {skew*1000:.2f} ms")

for region in ('ntsc','pal'):
    with TemporaryDirectory() as tmp:
        test(Path(tmp),region)
