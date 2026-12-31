// The native library passes validated preferences to the SDL player. Keep
// defaults here so a bare CLI session needs no config file or native UI.
static SDL_Scancode keymap[16]={
    SDL_SCANCODE_X,SDL_SCANCODE_Z,SDL_SCANCODE_RSHIFT,SDL_SCANCODE_RETURN,
    SDL_SCANCODE_UP,SDL_SCANCODE_DOWN,SDL_SCANCODE_LEFT,SDL_SCANCODE_RIGHT,
    SDL_SCANCODE_H,SDL_SCANCODE_G,SDL_SCANCODE_Q,SDL_SCANCODE_E,
    SDL_SCANCODE_W,SDL_SCANCODE_S,SDL_SCANCODE_A,SDL_SCANCODE_D
};
static SDL_GamepadButton padmap[16];
static const int speeds[]={25,50,100,200,400,0};
static int rate=2,volume=100;
static bool smooth,integer_scale;

static int preference(const char *name,int fallback) {
    const char *value=getenv(name);
    if (!value || !*value) return fallback;
    char *end;
    long n=SDL_strtol(value,&end,10);
    return !*end && n>=0 && n<=400 ? (int)n : fallback;
}

static void read_settings(void) {
    smooth=preference("BLOODNES_SMOOTH",0)==1;
    integer_scale=preference("BLOODNES_INTEGER",0)==1;
    volume=SDL_min(preference("BLOODNES_VOLUME",100),100);
    int speed=race ? 100 : preference("BLOODNES_SPEED",100);
    for (int i=0;i<(int)SDL_arraysize(speeds);i++) if (speeds[i]==speed) rate=i;
    const SDL_GamepadButton defaults[]={
        SDL_GAMEPAD_BUTTON_SOUTH,SDL_GAMEPAD_BUTTON_WEST,SDL_GAMEPAD_BUTTON_BACK,SDL_GAMEPAD_BUTTON_START,
        SDL_GAMEPAD_BUTTON_DPAD_UP,SDL_GAMEPAD_BUTTON_DPAD_DOWN,SDL_GAMEPAD_BUTTON_DPAD_LEFT,SDL_GAMEPAD_BUTTON_DPAD_RIGHT
    };
    for (int i=0;i<16;i++) padmap[i]=defaults[i%8];
    const char *value=getenv("BLOODNES_BINDINGS");
    if (!value) return;
    int fields[32];
    for (int i=0;i<32;i++) {
        char *end;
        long n=SDL_strtol(value,&end,10);
        if (end==value || *end!=(i==31 ? 0 : ',') || n<0 ||
            n>=(i<16 ? (int)SDL_SCANCODE_COUNT : (int)SDL_GAMEPAD_BUTTON_COUNT)) return;
        fields[i]=(int)n;
        if (i<31) value=end+1;
    }
    for (int i=0;i<16;i++) {
        keymap[i]=(SDL_Scancode)fields[i];
        padmap[i]=(SDL_GamepadButton)fields[i+16];
    }
}

static void set_audio(void) {
    if (!speaker) return;
    SDL_ClearAudioStream(speaker);
    SDL_SetAudioStreamGain(speaker,muted ? 0 : volume/100.0f);
    SDL_SetAudioStreamFrequencyRatio(speaker,speeds[rate] ? speeds[rate]/100.0f : 1.0f);
}

static void change_rate(int index) {
    rate=SDL_clamp(index,0,(int)SDL_arraysize(speeds)-1);
    set_audio();
    deadline=SDL_GetTicksNS();
    char msg[24];
    if (speeds[rate]) SDL_snprintf(msg,sizeof msg,"Speed %d%%",speeds[rate]);
    else SDL_strlcpy(msg,"Speed unlimited",sizeof msg);
    notify_player(msg);
}

static SDL_RendererLogicalPresentation presentation(void) {
    return integer_scale ? SDL_LOGICAL_PRESENTATION_INTEGER_SCALE : SDL_LOGICAL_PRESENTATION_LETTERBOX;
}
