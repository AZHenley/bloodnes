// Capture a compact fingerprint of all horizontal and vertical color
// boundaries. Ignore palette differences that preserve color equality.
#include <libretro.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static FILE *trace;
static retro_video_refresh_t original;
static void fingerprint(const void *, unsigned, unsigned, size_t);

static void capture_edges(retro_video_refresh_t callback) {
    original=callback;
    retro_set_video_refresh(fingerprint);
}

// Read RAM after retro_run returns, not inside the video callback.
static FILE *memory;
static void snapshot(void) {
    retro_run();
    const void *ram=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
    if (!ram || retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM)<2048 ||
        fwrite(ram,2048,1,memory)!=1) exit(9);
}

#define retro_run snapshot
#define retro_set_video_refresh capture_edges
#define main frontend
#include "core_host.c"
#undef main
#undef retro_set_video_refresh
#undef retro_run

static void fingerprint(const void *buf,unsigned w,unsigned h,size_t pitch) {
    if (!buf || w!=256 || h!=240 || (bpp!=2 && bpp!=4) || pitch<w*bpp) exit(9);
    uint64_t hash=0;
    uint32_t above[256]={0};
    for (unsigned y=0;y<h;y++) {
        uint32_t left=0;
        for (unsigned x=0;x<w;x++) {
            uint32_t pixel=0;
            memcpy(&pixel,(const uint8_t *)buf+y*pitch+x*bpp,bpp);
            const unsigned edge=(x && pixel!=left) | ((y && pixel!=above[x])<<1);
            hash=hash*1099511628211ULL+edge;
            above[x]=left=pixel;
        }
    }
    for(unsigned i=0;i<8;i++) if(fputc((hash>>(i*8))&255,trace)==EOF) exit(9);
    original(buf,w,h,pitch);
}

int main(int argc,char **argv) {
    trace=fopen("reference.bin","wbx");
    memory=fopen("system.bin","wbx");
    if(!trace || !memory) return 9;
    int status=frontend(argc,argv);
    if(fclose(trace) || fclose(memory)) return 9;
    return status;
}
