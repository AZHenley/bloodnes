// Test-only wrapper linked in a temporary build. There is no movie input
// path in the shipping desktop player.
#define bn_poll poll_desktop
#include "player.c"
#undef bn_poll

static SDL_Joystick *devices[2];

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
    SDL_Event ev={0};
    ev.type=SDL_EVENT_KEY_DOWN;
    ev.key.scancode=shortcuts[frame++%SDL_arraysize(shortcuts)];
    if (!SDL_PushEvent(&ev)) exit(5);
    uint32_t keys=poll_desktop();
    if (bn_accessory()!=0 || keys>>16) exit(6);
    // Also force the held-key flags for rewind and fast-forward.
    return keys | (3u<<20);
}
