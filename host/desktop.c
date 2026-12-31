// Host IO only. Blood supplies one indexed picture and one PCM block per frame.
#include <SDL3/SDL.h>
#include <stdint.h>
#include <stdio.h>
#include <inttypes.h>
#include <stdlib.h>
#include <string.h>

static SDL_Window *window;
static SDL_Renderer *renderer;
static SDL_Texture *texture;
static SDL_AudioStream *speaker;
static SDL_Gamepad *pad[2];
static uint64_t deadline, sampled;
static bool race, timing;
static bool muted, zapper, mat, paddle;

void bn_close(void) {
    for (int i=0;i<2;i++) if (pad[i]) SDL_CloseGamepad(pad[i]);
    if (speaker) SDL_DestroyAudioStream(speaker);
    if (texture) SDL_DestroyTexture(texture);
    if (renderer) SDL_DestroyRenderer(renderer);
    if (window) SDL_DestroyWindow(window);
    SDL_Quit();
}

int bn_open(int race_mode) {
    race=race_mode!=0;
    const char *setting=getenv("BLOODNES_TIMING");
    timing=setting && !strcmp(setting,"1");
    int height=race ? 268 : 240;
    SDL_SetAppMetadata("Bloodnes","0.1.0","io.github.azhenley.bloodnes");
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMEPAD) ||
        !SDL_CreateWindowAndRenderer(race ? "Bloodnes - Race" : "Bloodnes",768,height*3,SDL_WINDOW_RESIZABLE,&window,&renderer))
        goto error;
    texture=SDL_CreateTexture(renderer,SDL_PIXELFORMAT_XRGB8888,SDL_TEXTUREACCESS_STREAMING,256,240);
    if (!texture) goto error;
    SDL_SetTextureScaleMode(texture,SDL_SCALEMODE_NEAREST);
    SDL_SetRenderLogicalPresentation(renderer,256,height,SDL_LOGICAL_PRESENTATION_LETTERBOX);
    SDL_AudioSpec spec={.format=SDL_AUDIO_S16,.channels=1,.freq=48000};
    if (SDL_InitSubSystem(SDL_INIT_AUDIO))
        speaker=SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK,&spec,NULL,NULL);
    if (speaker) SDL_ResumeAudioStreamDevice(speaker);
    else fprintf(stderr,"No audio device: %s\n",SDL_GetError());
    deadline=SDL_GetTicksNS();
    return 1;
error:
    fprintf(stderr,"Cannot start Bloodnes: %s\n",SDL_GetError());
    bn_close();
    return 0;
}

uint32_t bn_poll(void) {
    uint32_t keys=0;
    SDL_Event ev;
    while (SDL_PollEvent(&ev)) {
        if (ev.type==SDL_EVENT_QUIT) return 1u<<31;
        if (ev.type==SDL_EVENT_GAMEPAD_ADDED) {
            for (int i=0;i<2;i++) if (!pad[i]) {
                pad[i]=SDL_OpenGamepad(ev.gdevice.which);
                break;
            }
        }
        if (ev.type==SDL_EVENT_GAMEPAD_REMOVED) {
            for (int i=0;i<2;i++) if (pad[i] && SDL_GetGamepadID(pad[i])==ev.gdevice.which) {
                SDL_CloseGamepad(pad[i]);
                pad[i]=NULL;
            }
        }
        if (ev.type!=SDL_EVENT_KEY_DOWN || ev.key.repeat) continue;
        if (race && ev.key.scancode!=SDL_SCANCODE_ESCAPE && ev.key.scancode!=SDL_SCANCODE_M &&
            ev.key.scancode!=SDL_SCANCODE_F11) continue;
        switch (ev.key.scancode) {
        case SDL_SCANCODE_ESCAPE: return 1u<<31;
        case SDL_SCANCODE_SPACE: keys |= 1u<<16; break;
        case SDL_SCANCODE_PERIOD: keys |= 1u<<17; break;
        case SDL_SCANCODE_F5: keys |= 1u<<18; break;
        case SDL_SCANCODE_F6:
            paddle=mat=false;
            zapper=!zapper;
            SDL_SetWindowTitle(window,zapper ? "Bloodnes - Zapper" : "Bloodnes");
            break;
        case SDL_SCANCODE_F7:
            paddle=zapper=false;
            mat=!mat;
            SDL_SetWindowTitle(window,mat ? "Bloodnes - Power Pad" : "Bloodnes");
            break;
        case SDL_SCANCODE_F9:
            mat=zapper=false;
            paddle=!paddle;
            SDL_SetWindowTitle(window,paddle ? "Bloodnes - Paddle" : "Bloodnes");
            break;
        case SDL_SCANCODE_F8: keys |= 1u<<19; break;
        case SDL_SCANCODE_M: muted=!muted; break;
        case SDL_SCANCODE_F11: SDL_SetWindowFullscreen(window,!(SDL_GetWindowFlags(window)&SDL_WINDOW_FULLSCREEN)); break;
        default: break;
        }
    }
    if (timing) sampled=SDL_GetTicksNS();
    const bool *down=SDL_GetKeyboardState(NULL);
    static const SDL_Scancode map[]={
        SDL_SCANCODE_X,SDL_SCANCODE_Z,SDL_SCANCODE_RSHIFT,SDL_SCANCODE_RETURN,
        SDL_SCANCODE_UP,SDL_SCANCODE_DOWN,SDL_SCANCODE_LEFT,SDL_SCANCODE_RIGHT,
        SDL_SCANCODE_H,SDL_SCANCODE_G,SDL_SCANCODE_Q,SDL_SCANCODE_E,
        SDL_SCANCODE_W,SDL_SCANCODE_S,SDL_SCANCODE_A,SDL_SCANCODE_D
    };
    static const SDL_GamepadButton buttons[]={
        SDL_GAMEPAD_BUTTON_SOUTH,SDL_GAMEPAD_BUTTON_WEST,SDL_GAMEPAD_BUTTON_BACK,SDL_GAMEPAD_BUTTON_START,
        SDL_GAMEPAD_BUTTON_DPAD_UP,SDL_GAMEPAD_BUTTON_DPAD_DOWN,SDL_GAMEPAD_BUTTON_DPAD_LEFT,SDL_GAMEPAD_BUTTON_DPAD_RIGHT
    };
    for (int i=0;i<16;i++)
        if (down[map[i]] || (pad[i/8] && SDL_GetGamepadButton(pad[i/8],buttons[i%8]))) keys|=1u<<i;
    if (down[SDL_SCANCODE_TAB]) keys|=1u<<20;
    if (down[SDL_SCANCODE_BACKSPACE]) keys|=1u<<21;
    return keys;
}

uint32_t bn_accessory(void) {
    if (mat) {
        const bool *down=SDL_GetKeyboardState(NULL);
        static const SDL_Scancode grid[]={
            SDL_SCANCODE_1,SDL_SCANCODE_2,SDL_SCANCODE_3,SDL_SCANCODE_4,
            SDL_SCANCODE_Q,SDL_SCANCODE_W,SDL_SCANCODE_E,SDL_SCANCODE_R,
            SDL_SCANCODE_A,SDL_SCANCODE_S,SDL_SCANCODE_D,SDL_SCANCODE_F
        };
        uint32_t sensors=1u<<18;
        for (int i=0;i<12;i++) if (down[grid[i]]) sensors|=1u<<i;
        return sensors;
    }
    if (!zapper && !paddle) return 0;
    float x,y,px,py;
    SDL_MouseButtonFlags held=SDL_GetMouseState(&x,&y);
    if (paddle) {
        if (SDL_GetMouseFocus()!=window || !SDL_RenderCoordinatesFromWindow(renderer,x,y,&px,&py))
            return (1u<<20) | 72;
        unsigned position=px<=0 ? 0 : px>=255 ? 144 : (unsigned)(px*144/255+0.5f);
        return (1u<<20) | ((held & SDL_BUTTON_LMASK) ? 256u : 0) | position;
    }
    uint32_t gun=(1u<<16) | ((held & SDL_BUTTON_LMASK) ? 1u<<17 : 0);
    if (SDL_GetMouseFocus()!=window ||
        !SDL_RenderCoordinatesFromWindow(renderer,x,y,&px,&py) ||
        px<0 || px>=256 || py<0 || py>=240)
        return gun | (240u<<8);
    return gun | ((uint32_t)py<<8) | (uint32_t)px;
}

void bn_flush(void) {
    if (speaker) SDL_ClearAudioStream(speaker);
}

static void raster(void *raw,int pitch,const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb) {
    for (int y=0;y<240;y++) {
        uint32_t *row=(uint32_t*)((uint8_t*)raw+pitch*y);
        if (n==256*240) {
            for (int x=0;x<256;x++) row[x]=rgb[(*tint++ & 7)*64+(*pixels++ & 63)];
        } else {
            for (int x=0;x<256;x++) row[x]=rgb[*pixels++ & 63];
        }
    }
}

uint32_t bn_measure(const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb,uint32_t hash) {
    static uint32_t picture[240][256];
    raster(picture,256*sizeof(uint32_t),pixels,tint,n,rgb);
    for (int y=0;y<240;y+=16) for (int x=0;x<256;x+=16)
        hash=hash*33u+picture[y][x];
    return hash;
}

// Draw the post-filter masks below the raster, keeping every NES pixel visible.
static void draw_pads(uint32_t pads) {
    static const char *labels[]={"A","B","SEL","START","U","D","L","R"};
    static const int x[]={234,214,116,152,32,52,72,92};
    SDL_FRect strip={0,240,256,28};
    SDL_SetRenderDrawColor(renderer,19,25,37,255);
    SDL_RenderFillRect(renderer,&strip);
    for (int i=0;i<2;i++) {
        int y=243+i*14;
        SDL_SetRenderDrawColor(renderer,208,217,235,255);
        SDL_RenderDebugText(renderer,5,y,i ? "P2" : "P1");
        for (int b=0;b<8;b++) {
            bool pressed=(pads & (1u<<(8*i+b)))!=0;
            if (pressed) {
                SDL_FRect box={x[b]-4,y-2,8*strlen(labels[b])+8,12};
                SDL_SetRenderDrawColor(renderer,83,242,195,255);
                SDL_RenderFillRect(renderer,&box);
                SDL_SetRenderDrawColor(renderer,9,25,33,255);
            } else SDL_SetRenderDrawColor(renderer,145,158,178,255);
            SDL_RenderDebugText(renderer,x[b],y,labels[b]);
        }
    }
    SDL_SetRenderDrawColor(renderer,0,0,0,255);
}

void bn_show(const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb,const int16_t *pcm,size_t samples,int fast,uint32_t period,uint32_t pads) {
    void *raw;
    int pitch;
    if (SDL_LockTexture(texture,NULL,&raw,&pitch)) {
        raster(raw,pitch,pixels,tint,n,rgb);
        SDL_UnlockTexture(texture);
    }
    SDL_RenderClear(renderer);
    SDL_FRect picture={0,0,256,240};
    SDL_RenderTexture(renderer,texture,NULL,&picture);
    if (race) draw_pads(pads);
    uint64_t submit=timing ? SDL_GetTicksNS() : 0;
    bool presented=SDL_RenderPresent(renderer);
    if (timing) {
        uint64_t done=SDL_GetTicksNS();
        fprintf(stderr,"bloodnes-timing %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %u %u %d %d\n",
                sampled,submit,done,deadline,period,pads,fast,presented);
    }
    if (speaker && !fast && !muted && samples && SDL_GetAudioStreamQueued(speaker)<9600)
        SDL_PutAudioStreamData(speaker,pcm,(int)(samples*sizeof(*pcm)));
    deadline+=period;
    Uint64 now=SDL_GetTicksNS();
    if (fast || now>deadline+50000000) deadline=now;
    else if (deadline>now) SDL_DelayPrecise(deadline-now);
}
