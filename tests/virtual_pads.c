// Drive both SDL gamepads through a temporary build. The shipping player
// never reads simulated device input from stdin.
#include <SDL3/SDL.h>
static struct { float x; bool inside; } mouse;
#define SDL_GetMouseState(left,top) (*(left)=mouse.x,*(top)=360,0)
#define SDL_GetMouseFocus() (mouse.inside ? window : NULL)
#define bn_poll poll_desktop
#define bn_editor editor_desktop
#include "player.c"
#undef bn_poll
#undef bn_editor

static SDL_Joystick *devices[2];

static void press(SDL_Scancode key) {
    SDL_Event event={0};
    event.type=SDL_EVENT_KEY_DOWN;
    event.key.scancode=key;
    if (!SDL_PushEvent(&event)) exit(5);
}

// Scroll down one row as a trackpad does, in quarters of a tick.
static void scroll_down(void) {
    SDL_Event event={0};
    event.type=SDL_EVENT_MOUSE_WHEEL;
    event.wheel.y=-0.25f;
    for (int i=0;i<4;i++) if (!SDL_PushEvent(&event)) exit(5);
}

static int visits;

uint32_t bn_editor(const uint8_t *ram,size_t bytes,const uint8_t *base,size_t n,
                   const uint16_t *matches,size_t count,const uint16_t *locks,size_t held) {
    if (race || bytes!=2048 || n!=2048) exit(20);
    if (!editing) visits++;
    if (visits==2 && !editing && (ram[1]!=199 || held!=1 || locks[0]!=1)) exit(21);
    uint32_t cmd=editor_desktop(ram,bytes,base,n,matches,count,locks,held);
    if (cmd==NEW_SCAN) {
        // Double-click the second byte, then narrow the search to the edit.
        SDL_Event click={0};
        click.type=SDL_EVENT_MOUSE_BUTTON_DOWN;
        click.button.button=SDL_BUTTON_LEFT;
        click.button.clicks=2;
        if (!SDL_RenderCoordinatesToWindow(renderer,276,116,&click.button.x,&click.button.y) ||
            !SDL_PushEvent(&click)) exit(26);
        press(SDL_SCANCODE_1); press(SDL_SCANCODE_9); press(SDL_SCANCODE_9);
        press(SDL_SCANCODE_RETURN);
        press(SDL_SCANCODE_X);
        press(SDL_SCANCODE_F);
        press(SDL_SCANCODE_C);
    }
    if (!cmd && visits==1 && (count!=1 || matches[0]!=1 || held!=1 || locks[0]!=1 || ram[1]!=199))
        exit(22);
    if (!cmd && visits==2 && (held || count || ram[2047]!=255 || ram[1]!=199)) exit(23);
    return cmd;
}

// Run the real display loop. Check the preceding frame before each key.
static uint32_t check_panel(void) {
    static int step;
    switch (step++) {
    case 0:
        if (info) exit(10);
        // Synthetic 50 Hz sample and a discontinuous jump on loading a state.
        for (int i=0;i<=15;i++) sample_rate(1+i*20000000,10+i,PLAY,20000000);
        if (meter.fps!=50 || meter.graph[51]!=8) exit(11);
        sample_rate(320000001,900,PLAY,20000000);
        if (meter.fps!=0) exit(12);
        press(SDL_SCANCODE_I);
        break;
    case 1:
        if (!info || meter.mode!=PLAY || meter.last_frame!=1) exit(13);
        press(SDL_SCANCODE_M);
        press(SDL_SCANCODE_SPACE); // Ends this poll. Later keys wait a frame.
        break;
    case 2:
        if (!muted || meter.mode!=PAUSED || meter.last_frame!=1 || meter.fps!=0) exit(14);
        press(SDL_SCANCODE_PERIOD);
        break;
    case 3:
        if (meter.mode!=PAUSED || meter.last_frame!=2) exit(15);
        return poll_desktop() | (1u<<21); // Hold Backspace.
    case 4:
        if (meter.mode!=REWIND || meter.last_frame!=1) exit(16);
        press(SDL_SCANCODE_SPACE);
        return poll_desktop() | (1u<<20); // Hold Tab.
    case 5:
        if (meter.mode!=FAST || meter.last_frame!=2) exit(17);
        press(SDL_SCANCODE_I);
        break;
    case 6:
        if (info || view_width()!=256) exit(18);
        // The diagnostic overwrites $01 from pad one every frame.
        press(SDL_SCANCODE_C);
        press(SDL_SCANCODE_N);
        break;
    case 7:
        if (editing || visits!=1 || frozen!=1) exit(24);
        break;
    case 8:
        press(SDL_SCANCODE_C);
        press(SDL_SCANCODE_L);
        press(SDL_SCANCODE_G);
        press(SDL_SCANCODE_7); press(SDL_SCANCODE_F); press(SDL_SCANCODE_E);
        press(SDL_SCANCODE_RETURN);
        scroll_down(); // From $07FE to $07FF.
        press(SDL_SCANCODE_E);
        press(SDL_SCANCODE_2); press(SDL_SCANCODE_5); press(SDL_SCANCODE_6);
        press(SDL_SCANCODE_RETURN); // Reject 256, stay in entry mode.
        press(SDL_SCANCODE_X); press(SDL_SCANCODE_F); press(SDL_SCANCODE_F);
        press(SDL_SCANCODE_RETURN);
        press(SDL_SCANCODE_S); press(SDL_SCANCODE_0); press(SDL_SCANCODE_RETURN);
        press(SDL_SCANCODE_ESCAPE);
        break;
    case 9:
        if (editing || frozen || visits!=2 || view_width()!=256) exit(25);
        // The paddle starts in the middle, follows the pointer and stays at
        // the edge where the pointer left the window.
        paddle=true;
        int width;
        if (!SDL_GetWindowSize(window,&width,NULL)) exit(27);
        const struct { float x; bool inside; unsigned position; } path[]={
            {0,false,72},{width/2.f,true,72},{0,true,0},{0,false,0},{width-1.f,true,144},{width-1.f,false,144}
        };
        for (size_t i=0;i<SDL_arraysize(path);i++) {
            mouse.x=path[i].x;
            mouse.inside=path[i].inside;
            if (bn_accessory()!=((1u<<20) | path[i].position)) exit(27);
        }
        paddle=false;
        break;
    }
    return poll_desktop();
}

// Check the complete output, including positions that the benchmark
// hash never samples. Change only emphasis, a single index, or the palette.
static void check_raster(void) {
    static uint8_t colors[256*240], banks[256*240];
    uint32_t rgb[512];
    for (unsigned i=0;i<512;i++) rgb[i]=i*13;
    for (unsigned step=0;step<14;step++) {
        size_t n=step>=2 && step<8 ? sizeof banks : 0;
        if (step==1) colors[513]=255;
        if (step==3) banks[513]=7;
        if (step==4) colors[513]=42;
        if (step==6) rgb[7*64+42]++;
        if (step==7) banks[sizeof banks-1]=5;
        if (step==9) rgb[0]++;
        uint64_t reused[4]={UINT64_MAX,UINT64_MAX,UINT64_MAX,UINT64_MAX};
        if (step==1 || step==4) reused[0] &= ~(UINT64_C(1)<<2);
        if (step>=10) {
            unsigned y=(step-10)*64+47;
            colors[y*256+252]=(uint8_t)(step*13);
            reused[y/64] &= ~(UINT64_C(1)<<(y%64));
        }
        raster(colors,banks,n,rgb,step ? reused : NULL);
        for (size_t i=0;i<sizeof colors;i++) {
            unsigned index=(colors[i]&63)+(n ? banks[i]*64 : 0);
            if (raster_pixels[i/256][i%256]!=rgb[index]) {
                fprintf(stderr,"RGB mismatch at step %u pixel %zu\n",step,i);
                exit(9);
            }
        }
    }
}

static void attach_pads(void) {
    check_raster();
    SDL_VirtualJoystickDesc desc;
    SDL_INIT_INTERFACE(&desc);
    desc.name="Bloodnes test pad";
    desc.type=SDL_JOYSTICK_TYPE_GAMEPAD;
    desc.nbuttons=SDL_GAMEPAD_BUTTON_COUNT;
    desc.naxes=SDL_GAMEPAD_AXIS_COUNT;
    for (int i=0;i<2;i++) {
        SDL_JoystickID id=SDL_AttachVirtualJoystick(&desc);
        if (!id || !(devices[i]=SDL_OpenJoystick(id))) {
            fprintf(stderr,"SDL virtual controller failed: %s\n",SDL_GetError());
            exit(2);
        }
    }
    poll_desktop();
    for (int i=0;i<2;i++) {
        if (!pad[i] || SDL_GetGamepadJoystick(pad[i])!=devices[i]) {
            fprintf(stderr,"Test requires two virtual gamepads and no physical gamepads\n");
            exit(2);
        }
    }
}

uint32_t bn_poll(void) {
    if (!race) return check_panel();
    if (!devices[0]) attach_pads();
    static const SDL_GamepadButton map[]={
        SDL_GAMEPAD_BUTTON_SOUTH,SDL_GAMEPAD_BUTTON_WEST,SDL_GAMEPAD_BUTTON_BACK,SDL_GAMEPAD_BUTTON_START,
        SDL_GAMEPAD_BUTTON_DPAD_UP,SDL_GAMEPAD_BUTTON_DPAD_DOWN,SDL_GAMEPAD_BUTTON_DPAD_LEFT,SDL_GAMEPAD_BUTTON_DPAD_RIGHT
    };
    for (int i=0;i<2;i++) {
        int mask=getchar();
        if (mask==EOF) exit(3);
        for (int b=0;b<8;b++)
            if (!SDL_SetJoystickVirtualButton(devices[i],map[b],(mask>>b)&1)) exit(4);
    }
    // Try to pause, step, load, save or select accessories during the race.
    static const SDL_Scancode shortcuts[]={SDL_SCANCODE_SPACE,SDL_SCANCODE_PERIOD,SDL_SCANCODE_F5,
        SDL_SCANCODE_F8,SDL_SCANCODE_F6,SDL_SCANCODE_F7,SDL_SCANCODE_F9,SDL_SCANCODE_C,
        SDL_SCANCODE_MINUS,SDL_SCANCODE_EQUALS,SDL_SCANCODE_LEFTBRACKET,SDL_SCANCODE_RIGHTBRACKET};
    static unsigned frame;
    if (frame==0 || frame==60) press(SDL_SCANCODE_I);
    press(shortcuts[frame++%SDL_arraysize(shortcuts)]);
    uint32_t keys=poll_desktop();
    if (speeds[rate]!=100 || bn_accessory()!=0 || keys>>16 || info!=(frame<=60)) exit(6);
    // Also force the held-key flags for rewind and fast-forward.
    return keys | (3u<<20);
}
