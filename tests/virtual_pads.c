// Test-only wrapper linked in a temporary build. There is no movie input
// path in the shipping desktop player.
#define bn_poll poll_desktop
#include "player.c"
#undef bn_poll

static SDL_Joystick *devices[2];

static void press(SDL_Scancode key) {
    SDL_Event event={0};
    event.type=SDL_EVENT_KEY_DOWN;
    event.key.scancode=key;
    if (!SDL_PushEvent(&event)) exit(5);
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
        press(SDL_SCANCODE_SPACE);
        press(SDL_SCANCODE_M);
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
        break;
    }
    return poll_desktop();
}

static void attach_pads(void) {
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
        SDL_SCANCODE_F8,SDL_SCANCODE_F6,SDL_SCANCODE_F7,SDL_SCANCODE_F9};
    static unsigned frame;
    if (frame==0 || frame==60) press(SDL_SCANCODE_I);
    press(shortcuts[frame++%SDL_arraysize(shortcuts)]);
    uint32_t keys=poll_desktop();
    if (bn_accessory()!=0 || keys>>16 || info!=(frame<=60)) exit(6);
    // Also force the held-key flags for rewind and fast-forward.
    return keys | (3u<<20);
}
