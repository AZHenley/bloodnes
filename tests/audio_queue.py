"""Run the desktop player against virtual audio devices. Count gaps in the sound and time its delay."""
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
// A 48 kHz device on a virtual clock. It takes one block at a time, or that
// many samples at the speed setting, and never waits for the player.
static uint64_t device_now=1, device_due;
static int device_frames, device_speed, device_held, device_puts, device_gaps;
static double device_delay;
static bool device_playing;
static void device_run(uint64_t ns) {
    for (device_now+=ns; device_due<=device_now; device_due+=device_frames*1000000000ull/48000) {
        const int block=device_frames*2*device_speed/100;
        if (device_playing && device_held<block) device_gaps++;
        device_held-=SDL_min(device_held,block);
    }
}
static uint64_t device_ticks(void) { return device_now; }
static int device_queued(SDL_AudioStream *s) { return device_held; }
static bool device_put(SDL_AudioStream *s,const void *pcm,int bytes) {
    device_delay=(device_due-device_now)/1e6+device_held/(.96*device_speed);
    device_held+=bytes;
    device_puts++;
    return device_playing=true;
}
static bool device_clear(SDL_AudioStream *s) { device_held=0; device_playing=false; return true; }
static bool device_format(SDL_AudioDeviceID id,SDL_AudioSpec *spec,int *frames) {
    // SDL reports the block that the player asked for. A sound server can
    // choose another, so answer with the one under test.
    SDL_GetAudioDeviceFormat(id,spec,frames);
    if (*frames!=256) { fprintf(stderr,"the player asked for blocks of %d samples\n",*frames); exit(8); }
    spec->freq=48000;
    *frames=device_frames;
    return true;
}
#define SDL_GetTicksNS device_ticks
#define SDL_DelayPrecise device_run
#define SDL_GetAudioStreamQueued device_queued
#define SDL_PutAudioStreamData device_put
#define SDL_ClearAudioStream device_clear
#define SDL_GetAudioDeviceFormat device_format
#define bn_poll real_poll
#include "player.c"
#undef bn_poll
uint32_t bn_poll(void) {
    // Start the sound 16 times with each block and speed, each time at another
    // point in the device's cycle. A frame takes 3 ms to emulate and one in 25
    // takes 18 ms. Its sound may come two blocks and 20 ms after the picture.
    static int frame;
    const int start=frame/60;
    // The player adds silence before the first frame. Any later is a gap.
    const bool first=frame%60==1;
    if (device_puts>1 && !first) device_gaps++;
    device_puts=0;
    if (device_gaps || (!first && device_delay>20+2*device_frames/48.)) {
        fprintf(stderr,"%d samples, %d%% speed, start %d: %d gaps, %.0f ms of delay\n",
                device_frames,device_speed,start%16,device_gaps,device_delay);
        exit(9);
    }
    if (frame%60==0) {
        if (start==160) return 1u<<31;
        change_rate(start/16%5);
        device_speed=speeds[rate];
        device_frames=start<80 ? 256 : 1024;
        device_due=device_now+1+start%16*(device_frames*1000000000ull/48000/16);
    }
    device_run((++frame+7*start)%25 ? 3000000 : 18000000);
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
    print('PASS continuous sound at every speed, block size, device phase and region, two blocks and 20 ms behind at most')
