// Collect frame-boundary system RAM in the same frontend used for picture
// comparisons. Keep the timing and video benchmark binaries free of RAM I/O.
#include <libretro.h>
#include <stdio.h>
#include <stdlib.h>

static FILE *trace_file;

static void snapshot_frame(void) {
    retro_run();
    const void *ram=retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
    size_t n=retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM);
    if (!ram || n<2048) {
        fprintf(stderr,"Core does not expose 2 KiB of system RAM\n");
        exit(9);
    }
    if (fwrite(ram,2048,1,trace_file)!=1) exit(9);
}

#define retro_run snapshot_frame
#define main frontend
#include "core_host.c"
#undef main
#undef retro_run

int main(int argc,char **argv) {
    trace_file=fopen("ram.bin","wbx");
    if (!trace_file) return 9;
    int status=frontend(argc,argv);
    if (fclose(trace_file)) return 9;
    return status;
}
