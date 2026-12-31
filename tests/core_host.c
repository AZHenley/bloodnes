// Minimal timing frontend for the public libretro C API. Use one process
// per trusted core. No display, sound device, persistent saves or sync.
#include <libretro.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

static unsigned frames, polls, width, height;
static size_t samples;
static uint8_t pads[2];
static uint32_t image;
static unsigned bpp=2;

static bool environment(unsigned command, void *data) {
    switch (command) {
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
        *(const char **)data=".";
        return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:
        *(bool *)data=true;
        return true;
    case RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE:
        *(int *)data=3;
        return true;
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        bpp=*(enum retro_pixel_format *)data==RETRO_PIXEL_FORMAT_XRGB8888 ? 4 : 2;
        return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE:
        ((struct retro_variable *)data)->value=NULL;
        return false;
    default:
        return false;
    }
}

static void video(const void *buf, unsigned w, unsigned h, size_t pitch) {
    ++frames;
    if (!buf) return;
    width=w;
    height=h;
    const uint8_t *p=buf;
    // Sample a grid to detect divergent runs without timing image encoding.
    for (unsigned y=0;y<h;y+=16) for (unsigned x=0;x<w;x+=16) {
        uint32_t pixel=0;
        memcpy(&pixel,p+y*pitch+x*bpp,bpp);
        image=image*33u+pixel;
    }
}

static void sound(int16_t left, int16_t right) { (void)left; (void)right; ++samples; }
static size_t batch(const int16_t *buf,size_t count) { (void)buf; samples+=count; return count; }
static void poll(void) { ++polls; }
static int16_t input(unsigned port,unsigned device,unsigned index,unsigned id) {
    static const unsigned map[8]={
        RETRO_DEVICE_ID_JOYPAD_A, RETRO_DEVICE_ID_JOYPAD_B,
        RETRO_DEVICE_ID_JOYPAD_SELECT, RETRO_DEVICE_ID_JOYPAD_START,
        RETRO_DEVICE_ID_JOYPAD_UP, RETRO_DEVICE_ID_JOYPAD_DOWN,
        RETRO_DEVICE_ID_JOYPAD_LEFT, RETRO_DEVICE_ID_JOYPAD_RIGHT
    };
    if (device!=RETRO_DEVICE_JOYPAD || index || port>=2) return 0;
    unsigned bits=0;
    for (unsigned i=0;i<8;i++) if (pads[port] & (1u<<i)) bits |= 1u<<map[i];
    if (id==RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)bits;
    return id<16 && (bits & (1u<<id))!=0;
}

int main(int argc,char **argv) {
    int coin=argc==4 && !strcmp(argv[3],"--accuracycoin");
    if ((!coin && argc!=3) || retro_api_version()!=RETRO_API_VERSION) return 1;
    FILE *rom=fopen(argv[1],"rb"), *movie=fopen(argv[2],"rb");
    if (!rom || !movie || fseek(rom,0,SEEK_END)) return 2;
    long size=ftell(rom);
    if (size<=0 || size>8388608) return 2;
    rewind(rom);
    void *bytes=malloc((size_t)size);
    if (!bytes || fread(bytes,1,(size_t)size,rom)!=(size_t)size) return 2;
    fclose(rom);
    struct retro_system_info info={0};
    retro_set_environment(environment);
    retro_get_system_info(&info);
    retro_init();
    retro_set_video_refresh(video);
    retro_set_audio_sample(sound);
    retro_set_audio_sample_batch(batch);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    struct retro_game_info game={.path=argv[1],.data=bytes,.size=(size_t)size};
    if (!retro_load_game(&game) || retro_get_region()!=RETRO_REGION_NTSC) return 3;
    for (unsigned i=0;i<2;i++) retro_set_controller_port_device(i,RETRO_DEVICE_JOYPAD);
    while (fread(pads,1,2,movie)==2) retro_run();
    fclose(movie);
    fprintf(stderr,"core %s %s\n",info.library_name,info.library_version);
    if (coin) {
        const uint8_t *ram=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
        size_t size=retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM);
        printf("{\"frames\":%u,\"results\":\"",frames);
        if (ram && size>=0x499)
            for (unsigned i=0x400;i<0x499;i++) printf("%02x",ram[i]);
        puts("\"}");
    } else printf("{\"frames\":%u,\"samples\":%zu,\"polls\":%u,\"width\":%u,\"height\":%u,\"video\":%u}\n",
           frames,samples,polls,width,height,image);
    retro_unload_game();
    retro_deinit();
    free(bytes);
    return 0;
}
