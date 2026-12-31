"""Check SDL options and clock pacing with a temporary player and an input probe."""
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from player_fixture import build
from protocol import probe
from race import measure

def instrument(folder):
    host = folder/'host/desktop.c'
    host.rename(folder/'host/player.c')
    host.write_text(r"""
#define bn_poll real_poll
#include "player.c"
#undef bn_poll
uint32_t bn_poll(void) {
    if (speeds[rate]!=(race ? 100 : 200) || volume!=35 || !integer_scale || !smooth) exit(10);
    if (keymap[0]!=SDL_SCANCODE_Z || padmap[8]!=SDL_GAMEPAD_BUTTON_EAST) exit(11);
    SDL_ScaleMode mode;
    if (!SDL_GetTextureScaleMode(texture,&mode) || mode!=SDL_SCALEMODE_LINEAR) exit(12);
    if (!speaker || SDL_GetAudioStreamGain(speaker)!=0.35f ||
        SDL_GetAudioStreamFrequencyRatio(speaker)!=(race ? 1.f : 2.f)) exit(13);
    return real_poll();
}
""")

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    exe = build(root,instrument)
    rom = root/'settings.nes'
    rom.write_bytes(probe())
    keys=[29,27,229,40,82,81,80,79,11,10,20,8,26,22,4,7]
    pads=[0,2,4,6,11,12,13,14,1,2,4,6,11,12,13,14]
    env=dict(os.environ,SDL_VIDEO_DRIVER='dummy',SDL_AUDIO_DRIVER='dummy',SDL_RENDER_DRIVER='software',
             BLOODNES_TIMING='1',BLOODNES_VOLUME='35',BLOODNES_SPEED='200',BLOODNES_SMOOTH='1',
             BLOODNES_INTEGER='1',BLOODNES_BINDINGS=','.join(map(str,keys+pads)))
    for mode in ('play','race'):
        trace,_=measure(mode,rom,20,env,exe=exe)
        assert len(trace)==20
        assert all(b.deadline-a.deadline==a.period//(2 if mode=='play' else 1)
                   for a,b in zip(trace,trace[1:]))
    print('PASS input mappings, smooth video, gain, audio rate, speed and fixed race pacing')
