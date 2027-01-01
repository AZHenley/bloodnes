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

// Cores can free their option definitions after the environment callback.
// Only retain the key and default, since this host has no settings UI.
static struct retro_variable *defaults;
static size_t count;
static bool native_video;
static bool capture;
static bool pal, power_pad;
static unsigned mat_device, sensors;
static FILE *screens;

// Explicit comparison profile for the tested NES cores. Preserve all
// other settings and only request values advertised by the core.
static const char *video_setting(const char *key) {
    // Preserve opposite directions only for explicitly requested TAS input.
    if (!strcmp(key,"fceumm_up_down_allowed")) {
        const char *value=getenv("BLOODNES_TAS_OPPOSITES");
        if (value && !strcmp(value,"1")) return "enabled";
    }
    if (pal) {
        if (!strcmp(key,"mesen_region")) return "PAL";
        if (!strcmp(key,"fceumm_region")) return "PAL";
        if (!strcmp(key,"nestopia_favored_system")) return "pal";
        if (!strcmp(key,"nestopia_force_system")) return "pal";
    }
    // The cursor is a frontend overlay, never part of the PPU output.
    if (!strcmp(key,"fceumm_show_crosshair") || !strcmp(key,"nestopia_show_crosshair"))
        return "disabled";
    if (!strcmp(key,"nestopia_blargg_ntsc_filter") || !strcmp(key,"fceumm_ntsc_filter"))
        return "disabled";
    if (!strcmp(key,"mesen_ntsc_filter")) return "Disabled";
    if (!strncmp(key,"mesen_overscan_",15)) return "None";
    if (!strncmp(key,"nestopia_overscan_",18) || !strncmp(key,"fceumm_overscan_",16))
        return "0";
    return NULL;
}

static void clear_defaults(void) {
    for (size_t i=0;i<count;i++) {
        free((void *)defaults[i].key);
        free((void *)defaults[i].value);
    }
    free(defaults);
    defaults=NULL;
    count=0;
}

static void set_defaults(const struct retro_core_option_definition *v1,
                         const struct retro_core_options_v2 *options) {
    clear_defaults();
    const struct retro_core_option_v2_definition *v2=options ? options->definitions : NULL;
    if (!v1 && !v2) return;
    while (v2 ? v2[count].key : v1[count].key) ++count;
    defaults=calloc(count,sizeof(*defaults));
    if (count && !defaults) exit(4);
    for (size_t i=0;i<count;i++) {
        const char *key=v2 ? v2[i].key : v1[i].key;
        const char *value=v2 ? v2[i].default_value : v1[i].default_value;
        if (!value) value=v2 ? v2[i].values[0].value : v1[i].values[0].value;
        const char *target=native_video ? video_setting(key) : NULL;
        if (target) {
            const struct retro_core_option_value *values=v2 ? v2[i].values : v1[i].values;
            unsigned j=0;
            while (j<RETRO_NUM_CORE_OPTION_VALUES_MAX && values[j].value &&
                   strcmp(values[j].value,target)) ++j;
            if (j==RETRO_NUM_CORE_OPTION_VALUES_MAX || !values[j].value) {
                fprintf(stderr,"unsupported option %s=%s\n",key,target);
                exit(5);
            }
            value=target;
        }
        defaults[i].key=strdup(key);
        defaults[i].value=value ? strdup(value) : NULL;
        if (!defaults[i].key || (value && !defaults[i].value)) exit(4);
    }
}

static bool environment(unsigned command, void *data) {
    switch (command) {
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
        if (power_pad && data) {
            const struct retro_controller_info *ports=data;
            if (ports[0].types && ports[1].types) {
                for (unsigned i=0;i<ports[1].num_types;i++) {
                    const struct retro_controller_description *device=ports[1].types+i;
                    if (!strcmp(device->desc,"Power Pad B") || !strcmp(device->desc,"Power Pad"))
                        mat_device=device->id;
                }
            }
        }
        return true;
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
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
        *(unsigned *)data=2;
        return true;
    case RETRO_ENVIRONMENT_SET_CORE_OPTIONS:
        set_defaults(data,NULL);
        return true;
    case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_INTL:
        set_defaults(data ? ((struct retro_core_options_intl *)data)->us : NULL,NULL);
        return true;
    case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2:
        set_defaults(NULL,data);
        return false; // Registered, without category support.
    case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2_INTL:
        set_defaults(NULL,data ? ((struct retro_core_options_v2_intl *)data)->us : NULL);
        return false;
    case RETRO_ENVIRONMENT_GET_VARIABLE: {
        struct retro_variable *v=data;
        if (!v || !v->key) return false;
        v->value=NULL;
        for (size_t i=0;i<count;i++) {
            if (!strcmp(v->key,defaults[i].key)) {
                v->value=defaults[i].value;
                return v->value!=NULL;
            }
        }
        return false;
    }
    default:
        return false;
    }
}

static void video(const void *buf, unsigned w, unsigned h, size_t pitch) {
    ++frames;
    if (!buf) {
        if (capture) exit(6);
        return;
    }
    if (capture) {
        if (w!=256 || h!=240 || pitch<w*bpp || fputc(bpp,screens)==EOF) exit(6);
        for (unsigned y=0;y<h;y++)
            if (fwrite((const uint8_t *)buf+y*pitch,bpp,w,screens)!=w) exit(6);
    }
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
    // FCEUmm exposes the side B grid as keyboard keys. Mesen uses
    // the twelve RetroPad buttons. The sensor probe checks both.
    if (power_pad && device==RETRO_DEVICE_KEYBOARD && port==0) {
        static const char keys[]="qwerasdfzxcv";
        for (unsigned i=0;i<12;i++) if (id==(unsigned)keys[i]) return (sensors>>i)&1;
        return 0;
    }
    if (device!=RETRO_DEVICE_JOYPAD || index || port>=2) return 0;
    if (power_pad && port==1) {
        static const unsigned buttons[]={0,8,1,9,10,11,6,7,4,5,2,3};
        unsigned bits=0;
        for (unsigned i=0;i<12;i++) if (sensors & (1u<<i)) bits|=1u<<buttons[i];
        if (id==RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)bits;
        return id<16 ? (bits>>id)&1 : 0;
    }
    unsigned bits=0;
    for (unsigned i=0;i<8;i++) if (pads[port] & (1u<<i)) bits |= 1u<<map[i];
    if (id==RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)bits;
    return id<16 && (bits & (1u<<id))!=0;
}

int main(int argc,char **argv) {
    if (argc>=5 && !strcmp(argv[1],"--power-pad")) {
        power_pad=true;
        --argc;
        ++argv;
    }
    if (argc==5 && !strcmp(argv[1],"--pal")) {
        pal=true;
        --argc;
        ++argv;
    }
    if (argc==4 && (!strcmp(argv[1],"--native-video") || !strcmp(argv[1],"--capture"))) {
        if (!strcmp(argv[1],"--capture")) {
            screens=fopen("screens.bin","wbx");
            if (!screens) return 6;
        }
        native_video=true;
        --argc;
        ++argv;
    }
    int coin=argc==4 && !strcmp(argv[3],"--accuracycoin");
    int vrc=argc==4 && !strcmp(argv[3],"--vrctest");
    int mapperel=argc==4 && !strcmp(argv[3],"--mapperel");
    int outer=argc==4 && !strcmp(argv[3],"--outer-banks");
    if ((!coin && !vrc && !mapperel && !outer && argc!=3) || retro_api_version()!=RETRO_API_VERSION) return 1;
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
    if (!retro_load_game(&game) || retro_get_region()!=(pal ? RETRO_REGION_PAL : RETRO_REGION_NTSC)) return 3;
    if (power_pad && !mat_device) { fprintf(stderr,"No Power Pad advertised\n"); return 7; }
    retro_set_controller_port_device(0,RETRO_DEVICE_JOYPAD);
    retro_set_controller_port_device(1,power_pad ? mat_device : RETRO_DEVICE_JOYPAD);
    while (fread(pads,1,2,movie)==2) {
        // Standard captures use bit 0 for the screenshot and bit 1 for a
        // soft reset before this frame. The Power Pad uses bits 1–4 for sensors.
        if (screens || power_pad) {
            int flag=fgetc(movie);
            if (flag<0 || flag>(power_pad ? 31 : 3)) return 6;
            if (power_pad) sensors=pads[1] | ((unsigned)(flag>>1)<<8);
            capture=screens && (flag&1);
            if (!power_pad && (flag&2)) retro_reset();
        }
        retro_run();
    }
    if (screens && fclose(screens)) return 6;
    fclose(movie);
    fprintf(stderr,"core %s %s\n",info.library_name,info.library_version);
    if (coin || vrc || mapperel || outer) {
        size_t start=mapperel ? 0x15 : (vrc || outer) ? 0x80 : 0x400;
        size_t end=outer ? 0xc0 : mapperel ? 0x21 : vrc ? 0x89 : 0x499;
        const uint8_t *ram=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
        size_t size=retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM);
        printf("{\"frames\":%u,\"results\":\"",frames);
        if (ram && size>=end)
            for (unsigned i=start;i<end;i++) printf("%02x",ram[i]);
        puts("\"}");
    } else printf("{\"frames\":%u,\"samples\":%zu,\"polls\":%u,\"width\":%u,\"height\":%u,\"video\":%u}\n",
           frames,samples,polls,width,height,image);
    retro_unload_game();
    retro_deinit();
    clear_defaults();
    free(bytes);
    return 0;
}
