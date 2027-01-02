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
static int session_mode;
static bool muted, zapper, mat, paddle;
enum { PLAY, FAST, PAUSED, REWIND };
enum { PANEL=120, EDIT_WIDTH=224 };
static bool editing;
static unsigned frozen;
static bool info, pal;
static uint32_t mapper;
static char notice[32];
static uint64_t notice_until;

static void notify_player(const char *message) {
    SDL_strlcpy(notice,message,sizeof notice);
    notice_until=SDL_GetTicks()+1800;
}

#include "settings.h"

void bn_slot(uint32_t number,uint32_t status) {
    static const char *messages[]={"selected","saved","save failed","loaded",
                                    "saved, no preview","empty or invalid"};
    char text[32];
    if(status==6) {
        if(number) SDL_snprintf(text,sizeof text,"Disk side %u",number);
        else SDL_strlcpy(text,"Disk ejected",sizeof text);
    } else SDL_snprintf(text,sizeof text,"Slot %u %s",number,messages[status]);
    fprintf(stderr,"%s\n",text);
    notify_player(text);
}

static struct {
    uint64_t start, last_frame, last_tick;
    unsigned count;
    int mode;
    double fps;
    uint8_t graph[52];
} meter;

static void update_title(void) {
    const char *device=session_mode==2 ? " - Recording (Esc to finish)" : session_mode==3 ? " - Playback" : race ? " - Race" : zapper ? " - Zapper" : mat ? " - Power Pad" : paddle ? " - Paddle" : "";
    char title[120],tools[48]="";
    if (!race) {
        if (editing) SDL_strlcpy(tools,"   RAM search (paused)",sizeof tools);
        else if (frozen) SDL_snprintf(tools,sizeof tools,"   [C] Cheats (%u frozen)",frozen);
        else SDL_strlcpy(tools,"   [C] Cheats",sizeof tools);
    }
    SDL_snprintf(title,sizeof title,"Bloodnes%s%s%s",device,(editing || info) ? "" : "   [I] Info",tools);
    SDL_SetWindowTitle(window,title);
}

static int view_width(void) { return 256+(editing ? EDIT_WIDTH : info ? PANEL : 0); }
static int view_height(void) { return race ? 268 : 240; }

static void resize_view(int old) {
    static SDL_Rect before_editor;
    static int editor_width;
    memset(&meter,0,sizeof meter);
    // Keep the raster at its current scale in a normal window. Fullscreen
    // and maximized windows use the available space and letterbox instead.
    if (!(SDL_GetWindowFlags(window)&(SDL_WINDOW_FULLSCREEN|SDL_WINDOW_MAXIMIZED))) {
        int w,h,x,y;
        SDL_GetWindowSize(window,&w,&h);
        SDL_GetWindowPosition(window,&x,&y);
        int width=(w*view_width()+old/2)/old;
        SDL_Rect bounds;
        if (editing) before_editor=(SDL_Rect){x,y,w,h};
        // A narrow display may have clipped the expanded window. Restore
        // the original scale unless the player resized the editor.
        bool restore=old==256+EDIT_WIDTH && w==editor_width && h==before_editor.h;
        if (restore) width=before_editor.w;
        if (width>w && SDL_GetDisplayUsableBounds(SDL_GetDisplayForWindow(window),&bounds)) {
            width=SDL_min(width,bounds.w);
            if (x+width>bounds.x+bounds.w)
                SDL_SetWindowPosition(window,bounds.x+bounds.w-width,y);
        }
        if (editing) editor_width=width;
        SDL_SetWindowSize(window,width,h);
        if (restore) SDL_SetWindowPosition(window,before_editor.x,before_editor.y);
    }
    SDL_SetRenderLogicalPresentation(renderer,view_width(),view_height(),presentation());
    update_title();
}

void bn_close(void) {
    for (int i=0;i<2;i++) if (pad[i]) SDL_CloseGamepad(pad[i]);
    if (speaker) SDL_DestroyAudioStream(speaker);
    if (texture) SDL_DestroyTexture(texture);
    if (renderer) SDL_DestroyRenderer(renderer);
    if (window) SDL_DestroyWindow(window);
    SDL_Quit();
}

int bn_open(int race_mode,int pal_mode,uint32_t board) {
    session_mode=race_mode;
    race=race_mode!=0;
    read_settings();
    pal=pal_mode!=0;
    mapper=board;
    const char *setting=getenv("BLOODNES_TIMING");
    timing=setting && !strcmp(setting,"1");
    setting=getenv("BLOODNES_INFO");
    info=setting && !strcmp(setting,"1");
    SDL_SetAppMetadata("Bloodnes","0.1.0","io.github.azhenley.bloodnes");
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMEPAD) ||
        !SDL_CreateWindowAndRenderer("Bloodnes",view_width()*3,view_height()*3,SDL_WINDOW_RESIZABLE,&window,&renderer))
        goto error;
    update_title();
    texture=SDL_CreateTexture(renderer,SDL_PIXELFORMAT_XRGB8888,SDL_TEXTUREACCESS_STREAMING,256,240);
    if (!texture) goto error;
    SDL_SetTextureScaleMode(texture,smooth ? SDL_SCALEMODE_LINEAR : SDL_SCALEMODE_NEAREST);
    SDL_SetRenderLogicalPresentation(renderer,view_width(),view_height(),presentation());
    SDL_AudioSpec spec={.format=SDL_AUDIO_S16,.channels=1,.freq=48000};
    // By default SDL takes 1,024 samples (21 ms) at a time. A smaller block
    // needs less sound in the queue.
    SDL_SetHint(SDL_HINT_AUDIO_DEVICE_SAMPLE_FRAMES,"256");
    if (SDL_InitSubSystem(SDL_INIT_AUDIO))
        speaker=SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK,&spec,NULL,NULL);
    if (speaker) { set_audio(); SDL_ResumeAudioStreamDevice(speaker); }
    else fprintf(stderr,"No audio device: %s\n",SDL_GetError());
    deadline=SDL_GetTicksNS();
    return 1;
error:
    fprintf(stderr,"Cannot start Bloodnes: %s\n",SDL_GetError());
    bn_close();
    return 0;
}

static void gamepad_event(SDL_Event ev) {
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
}

uint32_t bn_poll(void) {
    uint32_t keys=0;
    SDL_Event ev;
    // Return one shortcut per frame and leave later events queued. The mask has
    // no order, so F5 could follow a slot change or vanish before Escape.
    SDL_PumpEvents();
    while (!keys && SDL_PeepEvents(&ev,1,SDL_GETEVENT,SDL_EVENT_FIRST,SDL_EVENT_LAST)>0) {
        if (ev.type==SDL_EVENT_QUIT) return 1u<<31;
        gamepad_event(ev);
        if (ev.type!=SDL_EVENT_KEY_DOWN || ev.key.repeat) continue;
        if (ev.key.scancode==SDL_SCANCODE_I) {
            int old=view_width();
            info=!info;
            resize_view(old);
            continue;
        }
        if (race && ev.key.scancode!=SDL_SCANCODE_ESCAPE && ev.key.scancode!=SDL_SCANCODE_M &&
            ev.key.scancode!=SDL_SCANCODE_F11) continue;
        switch (ev.key.scancode) {
        case SDL_SCANCODE_ESCAPE: return 1u<<31;
        case SDL_SCANCODE_C: return 1u<<22;
        case SDL_SCANCODE_SPACE: keys |= 1u<<16; break;
        case SDL_SCANCODE_PERIOD: keys |= 1u<<17; break;
        case SDL_SCANCODE_LEFTBRACKET: keys |= 1u<<23; break;
        case SDL_SCANCODE_RIGHTBRACKET: keys |= 1u<<24; break;
        case SDL_SCANCODE_F2: if(mapper==20) keys |= 1u<<25; break;
        case SDL_SCANCODE_F3: if(mapper==20) keys |= 1u<<26; break;
        case SDL_SCANCODE_F5: keys |= 1u<<18; break;
        case SDL_SCANCODE_F6:
            paddle=mat=false;
            zapper=!zapper;
            update_title();
            break;
        case SDL_SCANCODE_F7:
            paddle=zapper=false;
            mat=!mat;
            update_title();
            break;
        case SDL_SCANCODE_F9:
            mat=zapper=false;
            paddle=!paddle;
            update_title();
            break;
        case SDL_SCANCODE_F8: keys |= 1u<<19; break;
        case SDL_SCANCODE_M: muted=!muted; set_audio(); break;
        case SDL_SCANCODE_MINUS: change_rate(rate-1); break;
        case SDL_SCANCODE_EQUALS: change_rate(rate+1); break;
        case SDL_SCANCODE_0: change_rate(2); break;
        case SDL_SCANCODE_F11: SDL_SetWindowFullscreen(window,!(SDL_GetWindowFlags(window)&SDL_WINDOW_FULLSCREEN)); break;
        default: break;
        }
    }
    if (timing) sampled=SDL_GetTicksNS();
    const bool *down=SDL_GetKeyboardState(NULL);
    for (int i=0;i<16;i++)
        if (down[keymap[i]] || (pad[i/8] && SDL_GetGamepadButton(pad[i/8],padmap[i]))) keys|=1u<<i;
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
        // SDL keeps the pointer at the edge where it left the window. Hold the
        // middle only until the pointer first enters.
        static bool entered;
        entered|=SDL_GetMouseFocus()==window;
        if (!entered || !SDL_RenderCoordinatesFromWindow(renderer,x,y,&px,&py)) return (1u<<20) | 72;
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

// The device takes a block of sound at a time, and a frame can come late. After
// any break, pad with silence so that one block and 20 ms wait when the next
// frame is due. Read the block back, since a sound server can choose its own.
// Count wall time, since the speed setting changes how fast the samples drain.
static void queue_audio(const int16_t *pcm,size_t samples,uint64_t now) {
    static int16_t quiet[9600];
    const int ms=96*speeds[rate]/100,bytes=(int)(samples*sizeof(*pcm));
    const int queued=SDL_GetAudioStreamQueued(speaker);
    // SDL's resampler holds on to a few samples of a drained queue.
    if (queued<ms) {
        SDL_AudioSpec spec={.freq=48000};
        int block=1024;
        SDL_GetAudioDeviceFormat(SDL_GetAudioStreamDevice(speaker),&spec,&block);
        const double wait=20+1000.0*block/spec.freq+(int64_t)(deadline-now)/1e6;
        const int pad=((int)(wait*ms)-queued-bytes)&~1;
        if (pad>0) SDL_PutAudioStreamData(speaker,quiet,SDL_min(pad,(int)sizeof quiet));
    }
    if (queued<100*ms) SDL_PutAudioStreamData(speaker,pcm,bytes);
}

// All three native consumers use the same persistent output buffer.
// Compare the indexed colors and emphasis, including changes mid-row.
static uint32_t raster_pixels[240][256];
static void raster(const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb) {
    static uint8_t previous[240][256], banks[240][256];
    static uint32_t palette[512];
    static bool ready, emphasized;
    bool has_banks=n==256*240;
    bool reuse=ready && emphasized==has_banks && !memcmp(rgb,palette,sizeof palette);
    if (!reuse) memcpy(palette,rgb,sizeof palette);
    ready=true;
    emphasized=has_banks;
    for (int y=0;y<240;y++) {
        const uint8_t *row=pixels+256*y;
        const uint8_t *bank=has_banks ? tint+256*y : NULL;
        if (reuse && !memcmp(row,previous[y],256) &&
            (!bank || !memcmp(bank,banks[y],256))) continue;
        memcpy(previous[y],row,256);
        if (bank) {
            memcpy(banks[y],bank,256);
            for (int x=0;x<256;x++) raster_pixels[y][x]=rgb[(bank[x]&7)*64+(row[x]&63)];
        } else {
            for (int x=0;x<256;x++) raster_pixels[y][x]=rgb[row[x]&63];
        }
    }
}

// Stream one little-endian packet per frame to tools/video.py. The sample
// count varies with the APU clock, so retain it alongside each picture.
int bn_packet(const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb,
              const int16_t *pcm,size_t samples) {
    const uint32_t count=(uint32_t)samples;
    raster(pixels,tint,n,rgb);
    return fwrite(&count,sizeof count,1,stdout)==1 &&
           fwrite(raster_pixels,sizeof raster_pixels,1,stdout)==1 && fwrite(pcm,2,samples,stdout)==samples;
}

uint32_t bn_measure(const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb,uint32_t hash) {
    raster(pixels,tint,n,rgb);
    for (int y=0;y<240;y+=16) for (int x=0;x<256;x+=16)
        hash=hash*33u+raster_pixels[y][x];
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

// Use the emulated frame counter, not render calls. Repeated presents while
// paused and jumps after loading a save are not forward emulation.
static void sample_rate(uint64_t now,uint64_t frame,int mode,uint32_t period) {
    if (!meter.start || mode!=meter.mode || frame!=meter.last_frame+1) {
        meter.start=now;
        meter.count=0;
        meter.mode=mode;
        meter.fps=0;
    } else if (mode==PLAY || mode==FAST) {
        // Last 52 frame intervals. Eight pixels is one NTSC or PAL period.
        uint64_t interval=now-meter.last_tick;
        memmove(meter.graph,meter.graph+1,sizeof meter.graph-1);
        meter.graph[51]=(uint8_t)SDL_clamp((interval*8+period/2)/period,1,16);
        meter.count++;
        uint64_t elapsed=now-meter.start;
        if (elapsed>=250000000) {
            meter.fps=meter.count*1e9/elapsed;
            meter.start=now;
            meter.count=0;
        }
    }
    meter.last_frame=frame;
    meter.last_tick=now;
}

static void ink(unsigned color) {
    SDL_SetRenderDrawColor(renderer,color>>16,color>>8,color,255);
}

static void block(int x,int y,int w,int h,unsigned color) {
    SDL_FRect r={256+x,y,w,h};
    ink(color);
    SDL_RenderFillRect(renderer,&r);
}

static void label(int x,int y,unsigned color,const char *text) {
    ink(color);
    SDL_RenderDebugText(renderer,256+x,y,text);
}

#include "cheats.h"

static void draw_info(int mode,uint32_t period,uint32_t pads,uint64_t frame,uint32_t history) {
    const unsigned bg=0x151721, dim=0x9da9c2, white=0xf5f4ed, line=0x323849;
    const unsigned mint=0x56e6bf, gold=0xffce65, blue=0x82baff, red=0xff6275;
    const unsigned accent=mode==PAUSED ? gold : mode==REWIND ? red : mode==FAST ? blue : mint;
    const char *status=mode==PAUSED ? "PAUSED" : mode==REWIND ? "REWIND" :
        mode==FAST ? "FAST FORWARD" : session_mode==2 ? "RECORDING" :
        session_mode==3 ? "PLAYBACK" : race ? "RACE" : "PLAYING";
    char text[32];
    sample_rate(SDL_GetTicksNS(),frame,mode,period);
    block(0,0,PANEL,view_height(),bg);
    block(8,8,104,20,accent);
    label((PANEL-8*(int)strlen(status))/2,14,bg,status);

    label(8,38,dim,"FPS");
    label(72,38,dim,"SPEED");
    bool measuring=!meter.fps && (mode==PLAY || mode==FAST);
    SDL_snprintf(text,sizeof text,measuring ? "--" : "%.1f",meter.fps);
    label(8,50,white,text);
    SDL_snprintf(text,sizeof text,measuring ? "--" : "%.0f%%",meter.fps*period/1e7);
    label(112-8*(int)strlen(text),50,white,text);
    block(8,66,104,16,line);
    for (int i=0;i<52;i++) {
        int v=meter.graph[i];
        if (v) block(8+i*2,82-v,1,v,v>10 ? gold : mint);
    }

    label(8,92,dim,frame<100000000 ? "FRAME" : "#");
    SDL_snprintf(text,sizeof text,"%" PRIu64,frame);
    label(112-8*(int)strlen(text),92,white,text);
    label(8,106,dim,"REWIND");
    if (race) SDL_strlcpy(text,"OFF",sizeof text);
    else SDL_snprintf(text,sizeof text,"%.1fs",history*(double)period/1e9);
    label(112-8*(int)strlen(text),106,white,text);
    block(8,120,104,3,line);
    if (history) block(8,120,(104*history+599)/600,3,blue);

    label(8,134,white,pal ? "PAL" : "NTSC");
    SDL_snprintf(text,sizeof text,"MAP %03u",mapper);
    label(56,134,dim,text);
    label(8,148,dim,"AUDIO");
    const char *audio=!speaker ? "OFF" : (muted || !volume) ? "MUTED" : mode==PLAY ? "ON" : "IDLE";
    label(112-8*(int)strlen(audio),148,muted ? gold : white,audio);
    label(8,162,dim,"PORT 2");
    const char *port=zapper ? "ZAPPER" : mat ? "MAT" : paddle ? "PADDLE" : "PAD";
    label(112-8*(int)strlen(port),162,white,port);
    block(8,178,104,1,line);

    static const char *buttons[]={"U","D","L","R","-","+","B","A"};
    static const int bits[]={4,5,6,7,2,3,1,0};
    for (int i=0;i<2;i++) {
        int y=188+i*14;
        label(8,y,white,i ? "P2" : "P1");
        if (i && (zapper || mat || paddle)) { label(32,y,blue,port); continue; }
        for (int j=0;j<8;j++) {
            int x=32+10*j;
            bool held=(pads & (1u<<(bits[j]+8*i)))!=0;
            if (held) block(x-1,y-1,10,10,mint);
            label(x,y,held ? bg : dim,buttons[j]);
        }
    }
    block(8,view_height()-22,104,1,line);
    if (frozen) {
        SDL_snprintf(text,sizeof text,"[C] %u locks",frozen);
        label(8,view_height()-15,gold,text);
    } else label(8,view_height()-15,dim,"[I] Hide info");
    ink(0);
}

void bn_show(const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb,const int16_t *pcm,size_t samples,int mode,uint32_t period,uint32_t pads,uint64_t frame,uint32_t history) {
    int fast=mode==FAST || (mode==PLAY && !speeds[rate]);
    raster(pixels,tint,n,rgb);
    SDL_UpdateTexture(texture,NULL,raster_pixels,sizeof raster_pixels[0]);
    SDL_RenderClear(renderer);
    SDL_FRect picture={0,0,256,240};
    SDL_RenderTexture(renderer,texture,NULL,&picture);
    if (race) draw_pads(pads);
    if (info) draw_info(fast ? FAST : mode,period,pads,frame,history);
    if (!race && notice_until && SDL_GetTicks()<notice_until) {
        SDL_FRect toast={5,219,12+8*strlen(notice),16};
        ink(0x151721);
        SDL_RenderFillRect(renderer,&toast);
        ink(0x56e6bf);
        SDL_RenderDebugText(renderer,11,223,notice);
        ink(0);
    }
    uint64_t submit=timing ? SDL_GetTicksNS() : 0;
    bool presented=SDL_RenderPresent(renderer);
    if (timing) {
        uint64_t done=SDL_GetTicksNS();
        fprintf(stderr,"bloodnes-timing %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %u %u %d %d\n",
                sampled,submit,done,deadline,period,pads,fast,presented);
    }
    // Pacing changes wall time only. Keep original periods for the HUD,
    // race traces, audio generation and the emulated hardware.
    deadline+=mode==PLAY && speeds[rate] ? (uint64_t)period*100/speeds[rate] : period;
    Uint64 now=SDL_GetTicksNS();
    if (fast || now>deadline+50000000) deadline=now;
    if (speaker && !fast && !muted && volume && samples) queue_audio(pcm,samples,now);
    if (deadline>now) SDL_DelayPrecise(deadline-now);
}
