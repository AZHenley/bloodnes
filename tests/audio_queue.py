"""Run the desktop player against a virtual audio device and count gaps in the sound."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from player_fixture import build
from protocol import probe


def instrument(folder):
    host = folder/'host/desktop.c'
    host.rename(folder/'host/player.c')
    host.write_text(r"""
#include <SDL3/SDL.h>
#include <stdio.h>
#include <stdlib.h>
// A 48 kHz device on a virtual clock. It takes 1,024 samples at a time, or
// that many at the speed setting, and never waits for the player.
static uint64_t device_now=1, device_due;
static int device_held, device_block, device_gaps;
static bool device_playing;
static void device_run(uint64_t ns) {
    for (device_now+=ns; device_due<=device_now; device_due+=1024*1000000000ull/48000) {
        if (device_playing && device_held<device_block) device_gaps++;
        device_held-=SDL_min(device_held,device_block);
    }
}
static uint64_t device_ticks(void) { return device_now; }
static int device_queued(SDL_AudioStream *s) { return device_held; }
static bool device_put(SDL_AudioStream *s,const void *pcm,int bytes) { device_held+=bytes; return device_playing=true; }
static bool device_clear(SDL_AudioStream *s) { device_held=0; device_playing=false; return true; }
#define SDL_GetTicksNS device_ticks
#define SDL_DelayPrecise device_run
#define SDL_GetAudioStreamQueued device_queued
#define SDL_PutAudioStreamData device_put
#define SDL_ClearAudioStream device_clear
#define bn_poll real_poll
#include "player.c"
#undef bn_poll
uint32_t bn_poll(void) {
    // Start the sound 16 times at each speed, each time at another point in
    // the device's cycle. A frame takes 3 ms to emulate and sometimes 15 ms.
    static int frame;
    const int start=frame/60;
    const int percent=speeds[rate];
    if (device_gaps || device_held>65*96*percent/100) {
        fprintf(stderr,"%d%% speed, start %d: %d gaps, %d ms queued\n",
                percent,start,device_gaps,device_held*100/(96*percent));
        exit(9);
    }
    if (frame%60==0) {
        if (start==80) return 1u<<31;
        change_rate(start/16);
        device_block=2048*speeds[rate]/100;
        device_due=device_now+1+start%16*1333333;
    }
    device_run(++frame%25 ? 3000000 : 15000000);
    return 0;
}
""")


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    exe = build(root,instrument)
    rom = root/'audio.nes'
    rom.write_bytes(probe())
    env = dict(os.environ,SDL_VIDEO_DRIVER='dummy',SDL_AUDIO_DRIVER='dummy',SDL_RENDER_DRIVER='software')
    for region in ('ntsc','pal'):
        subprocess.run([exe,'play',rom],env=dict(env,BLOODNES_REGION=region),check=True,timeout=60)
    print('PASS continuous sound at every speed, device phase and region with at most 65 ms queued')
