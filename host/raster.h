// Indexed NES colors to XRGB8888. Native playback, frame export and
// timing runs all materialize the complete 256x240 output here.
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#endif

static uint32_t raster_pixels[240][256];
static void raster(const uint8_t *pixels,const uint8_t *tint,size_t n,const uint32_t *rgb,const uint64_t *reused) {
    static uint8_t previous[240][256], banks[240][256];
    static uint32_t palette[512];
    static bool ready, emphasized;
    bool has_banks=n==256*240;
    bool reuse=ready && emphasized==has_banks && !memcmp(rgb,palette,sizeof palette);
    if (!reuse) memcpy(palette,rgb,sizeof palette);
    ready=true;
    emphasized=has_banks;
#if defined(__aarch64__) && defined(__ARM_NEON)
    // Deinterleave the 64 palette words once per frame. One table
    // lookup per component converts sixteen indices in parallel.
    uint8x16x4_t table[4];
    for (int i=0;i<4;i++) {
        uint8x16x4_t p=vld4q_u8((const uint8_t*)(rgb+i*16));
        for (int j=0;j<4;j++) table[j].val[i]=p.val[j];
    }
#endif
    for (int y=0;y<240;y++) {
        // The PPU can prove a whole row identical to the last frame.
        // All other rows still check the pixels and any emphasis changes.
        if (reuse && reused && !has_banks && ((reused[y>>6]>>(y&63))&1)) continue;
        const uint8_t *row=pixels+256*y;
        const uint8_t *bank=has_banks ? tint+256*y : NULL;
        if (reuse && !memcmp(row,previous[y],256) &&
            (!bank || !memcmp(bank,banks[y],256))) continue;
        memcpy(previous[y],row,256);
        static const uint8_t plain[256];
        if (bank) memcpy(banks[y],bank,256);
        if (bank && memcmp(bank,plain,256)) {
            for (int x=0;x<256;x++) raster_pixels[y][x]=rgb[(bank[x]&7)*64+(row[x]&63)];
        } else {
#if defined(__aarch64__) && defined(__ARM_NEON)
            for (int x=0;x<256;x+=16) {
                uint8x16_t index=vandq_u8(vld1q_u8(row+x),vdupq_n_u8(63));
                uint8x16x4_t color;
                for(int i=0;i<4;i++) color.val[i]=vqtbl4q_u8(table[i],index);
                vst4q_u8((uint8_t*)&raster_pixels[y][x],color);
            }
#else
            for (int x=0;x<256;x++) raster_pixels[y][x]=rgb[row[x]&63];
#endif
        }
    }
}

static uint32_t raster_hash(uint32_t hash) {
    for (int y=0;y<240;y+=16) for (int x=0;x<256;x+=16)
        hash=hash*33u+raster_pixels[y][x];
    return hash;
}
