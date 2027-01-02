// SDL view for src/cheats.blood. The emulator lends immutable slices to
// this modal dialog and handles one command between calls.
enum { NEW_SCAN=1, EXACT_SCAN, CHANGED_SCAN, SAME_SCAN, HIGHER_SCAN, LOWER_SCAN,
       WRITE_BYTE, TOGGLE_LOCK, CLEAR_LOCKS };
enum { HITS, ALL_RAM, LOCKS, ROWS=6 };
enum { BROWSE, FIND_VALUE, GO_TO, EDIT_VALUE };
static struct {
    int tab, cursor[3], prompt;
    char digits[5];
    bool hex, invalid;
} ui;

typedef struct { int x,y,w; SDL_Scancode key; const char *text; } Button;
static const Button filters[]={
    {8,25,62,SDL_SCANCODE_N,"N New"}, {74,25,68,SDL_SCANCODE_S,"S Exact"},
    {146,25,70,SDL_SCANCODE_G,"G Go to"},
    {8,44,52,SDL_SCANCODE_X,"X Diff"}, {64,44,52,SDL_SCANCODE_T,"T Same"},
    {120,44,40,SDL_SCANCODE_U,"U Up"}, {164,44,52,SDL_SCANCODE_D,"D Down"}
};
static const unsigned paper=0xf5f4ed, panel_bg=0x151721, subdued=0xadb9cf,
    button_bg=0x303849, turquoise=0x56e6bf, amber=0xffce65, coral=0xff6275;

static void button(Button b,unsigned color) {
    block(b.x,b.y,b.w,16,color);
    label(b.x+(b.w-8*(int)strlen(b.text))/2,b.y+4,color==button_bg ? paper : panel_bg,b.text);
}

static SDL_Scancode hit(Button b,int x,int y) {
    return x>=b.x && x<b.x+b.w && y>=b.y && y<b.y+16 ? b.key : SDL_SCANCODE_UNKNOWN;
}

static void prompt(int type) {
    ui.prompt=type;
    ui.digits[0]=0;
    ui.hex=type==GO_TO;
    ui.invalid=false;
}

static int digit(SDL_Scancode key) {
    if (key>=SDL_SCANCODE_1 && key<=SDL_SCANCODE_9) return key-SDL_SCANCODE_1+1;
    if (key>=SDL_SCANCODE_KP_1 && key<=SDL_SCANCODE_KP_9) return key-SDL_SCANCODE_KP_1+1;
    if (key==SDL_SCANCODE_0 || key==SDL_SCANCODE_KP_0) return 0;
    if (key>=SDL_SCANCODE_A && key<=SDL_SCANCODE_F) return key-SDL_SCANCODE_A+10;
    return -1;
}

static uint32_t enter_number(SDL_Scancode key,unsigned address) {
    int n=(int)strlen(ui.digits);
    if (key==SDL_SCANCODE_ESCAPE) prompt(BROWSE);
    else if (key==SDL_SCANCODE_BACKSPACE) {
        if (n) ui.digits[n-1]=0;
        else if (ui.prompt!=GO_TO) ui.hex=false;
        ui.invalid=false;
    } else if (key==SDL_SCANCODE_X && ui.prompt!=GO_TO) {
        ui.hex=!ui.hex;
        ui.digits[0]=0;
        ui.invalid=false;
    } else if (key==SDL_SCANCODE_RETURN || key==SDL_SCANCODE_KP_ENTER) {
        unsigned v=(unsigned)SDL_strtoul(ui.digits,NULL,ui.hex ? 16 : 10);
        if (!n || ui.invalid || v>(ui.prompt==GO_TO ? 2047u : 255u)) {
            ui.invalid=true;
            return 0;
        }
        int type=ui.prompt;
        prompt(BROWSE);
        if (type==GO_TO) {
            ui.tab=ALL_RAM;
            ui.cursor[ALL_RAM]=(int)v;
        } else if (type==FIND_VALUE) {
            ui.tab=HITS;
            ui.cursor[HITS]=0;
            return EXACT_SCAN | (v<<8);
        } else return WRITE_BYTE | (v<<8) | (address<<16);
    } else {
        int d=digit(key);
        if (d>=0) {
            if ((!ui.hex && d>=10) || n>=(ui.prompt==GO_TO ? 4 : ui.hex ? 2 : 3)) {
                ui.invalid=true;
            } else {
                ui.digits[n]="0123456789ABCDEF"[d];
                ui.digits[n+1]=0;
            }
        }
    }
    return 0;
}

static void editor_view(bool open) {
    int old=view_width();
    editing=open;
    resize_view(old);
    deadline=SDL_GetTicksNS();
}

uint32_t bn_editor(const uint8_t *ram,size_t bytes,const uint8_t *base,size_t base_len,
                   const uint16_t *matches,size_t count,const uint16_t *locks,size_t held) {
    if (race || bytes!=2048 || base_len!=bytes) return 0;
    if (!editing) editor_view(true);
    frozen=(unsigned)held;
    bool locked[2048]={0};
    for (size_t i=0;i<held;i++) locked[locks[i]]=true;
    char hits[16],pins[16],text[64];
    SDL_snprintf(hits,sizeof hits,"Hits %u",(unsigned)count);
    SDL_snprintf(pins,sizeof pins,"Locks %u",(unsigned)held);
    const Button tabs[]={{8,65,78,SDL_SCANCODE_1,hits},{90,65,34,SDL_SCANCODE_2,"All"},
                         {128,65,88,SDL_SCANCODE_3,pins}};
    while (true) {
        const uint16_t *list=ui.tab==HITS ? matches : ui.tab==LOCKS ? locks : NULL;
        int total=(int)(ui.tab==HITS ? count : ui.tab==LOCKS ? held : bytes);
        int *pos=&ui.cursor[ui.tab];
        *pos=total ? SDL_clamp(*pos,0,total-1) : 0;
        int first=*pos/ROWS*ROWS;
        unsigned addr=total && list ? list[*pos] : (unsigned)*pos;
        const Button actions[]={
            {8,177,52,SDL_SCANCODE_E,"E Edit"},
            {64,177,68,SDL_SCANCODE_F,locked[addr] ? "F Unlock" : "F Freeze"},
            {136,177,80,SDL_SCANCODE_L,"L All off"},
            {153,197,29,SDL_SCANCODE_LEFT,"<"}, {187,197,29,SDL_SCANCODE_RIGHT,">"},
            {8,217,72,SDL_SCANCODE_C,"C Back"}
        };
        const Button entry[]={{8,217,96,SDL_SCANCODE_RETURN,"Enter OK"},
                              {108,217,108,SDL_SCANCODE_ESCAPE,"Esc Cancel"}};
        ink(0);
        SDL_RenderClear(renderer);
        SDL_FRect picture={0,0,256,240};
        SDL_RenderTexture(renderer,texture,NULL,&picture);
        block(0,0,EDIT_WIDTH,240,panel_bg);
        label(8,9,turquoise,"RAM SEARCH");
        label(168,9,amber,"PAUSED");
        for (size_t i=0;i<SDL_arraysize(filters);i++) button(filters[i],button_bg);
        for (int i=0;i<3;i++) button(tabs[i],i==ui.tab ? turquoise : button_bg);
        label(12,87,subdued,"ADDR   BASE  NOW  HEX PIN");
        if (!total) label(12,127,subdued,ui.tab==LOCKS ? "No frozen bytes" : "No hits. N to start over");
        for (int j=first;j<SDL_min(first+ROWS,total);j++) {
            unsigned a=list ? list[j] : (unsigned)j;
            int y=98+13*(j-first);
            if (j==*pos) block(8,y,208,12,0x364962);
            SDL_snprintf(text,sizeof text,"$%04X  %3u   %3u  $%02X",a,base[a],ram[a],ram[a]);
            label(12,y+2,ram[a]!=base[a] ? amber : paper,text);
            if (locked[a]) label(200,y+2,turquoise,"*");
        }
        if (ui.prompt) {
            SDL_snprintf(text,sizeof text,"%s  %s%s_",ui.prompt==GO_TO ? "Address" :
                         ui.prompt==EDIT_VALUE ? "Write byte" : "Find byte",ui.hex ? "$" : "",ui.digits);
            label(8,181,ui.invalid ? coral : turquoise,text);
            label(8,200,ui.invalid ? coral : subdued,ui.prompt==GO_TO ? "Hex address 0000-07FF" :
                  ui.hex ? "00-FF   X for decimal" : "0-255   X for hex");
            for (int i=0;i<2;i++) button(entry[i],i ? button_bg : turquoise);
        } else {
            for (size_t i=0;i<SDL_arraysize(actions);i++) button(actions[i],button_bg);
            SDL_snprintf(text,sizeof text,"%d / %d",total ? *pos+1 : 0,total);
            label(8,201,subdued,text);
            label(90,221,subdued,"Tab switch view");
        }
        ink(0);
        SDL_RenderPresent(renderer);
        SDL_Event ev;
        do {
            if (!SDL_WaitEventTimeout(&ev,100)) { ev.type=0; break; }
        } while (ev.type==SDL_EVENT_MOUSE_MOTION);
        if (ev.type==SDL_EVENT_QUIT || ev.type==SDL_EVENT_WINDOW_CLOSE_REQUESTED) return 1u<<31;
        gamepad_event(ev);
        SDL_Scancode key=SDL_SCANCODE_UNKNOWN;
        if (ev.type==SDL_EVENT_KEY_DOWN) {
            key=ev.key.scancode;
            if (ev.key.repeat && key!=SDL_SCANCODE_UP && key!=SDL_SCANCODE_DOWN &&
                key!=SDL_SCANCODE_LEFT && key!=SDL_SCANCODE_RIGHT && key!=SDL_SCANCODE_BACKSPACE) continue;
        } else if (ev.type==SDL_EVENT_MOUSE_WHEEL && !ui.prompt) {
            // Trackpads send fractions of a tick. Move a row per whole tick.
            static float turned;
            turned+=ev.wheel.y;
            *pos-=(int)turned;
            turned-=(int)turned;
        } else if (ev.type==SDL_EVENT_MOUSE_BUTTON_DOWN && ev.button.button==SDL_BUTTON_LEFT) {
            float px,py;
            if (!SDL_RenderCoordinatesFromWindow(renderer,ev.button.x,ev.button.y,&px,&py) || px<256) continue;
            int x=(int)px-256,y=(int)py;
            if (ui.prompt) {
                for (int i=0;i<2;i++) if (hit(entry[i],x,y)) key=entry[i].key;
            } else {
                for (size_t i=0;i<SDL_arraysize(filters);i++) if (hit(filters[i],x,y)) key=filters[i].key;
                for (size_t i=0;i<SDL_arraysize(actions);i++) if (hit(actions[i],x,y)) key=actions[i].key;
                for (int i=0;i<3;i++) if (hit(tabs[i],x,y)) key=tabs[i].key;
                if (x>=8 && x<216 && y>=98 && y<98+ROWS*13) {
                    int idx=first+(y-98)/13;
                    if (idx<total) {
                        *pos=idx;
                        if (ev.button.clicks>=2) prompt(EDIT_VALUE);
                    }
                }
            }
        }
        if (!key) continue;
        if (ui.prompt) {
            uint32_t command=enter_number(key,addr);
            if (command) return command;
            continue;
        }
        switch (key) {
        case SDL_SCANCODE_ESCAPE: case SDL_SCANCODE_C:
            editor_view(false);
            return 0;
        case SDL_SCANCODE_TAB: ui.tab=(ui.tab+1)%3; break;
        case SDL_SCANCODE_1: case SDL_SCANCODE_2: case SDL_SCANCODE_3:
            ui.tab=key-SDL_SCANCODE_1; break;
        case SDL_SCANCODE_UP: (*pos)--; break;
        case SDL_SCANCODE_DOWN: (*pos)++; break;
        case SDL_SCANCODE_PAGEUP: case SDL_SCANCODE_LEFT: *pos-=ROWS; break;
        case SDL_SCANCODE_PAGEDOWN: case SDL_SCANCODE_RIGHT: *pos+=ROWS; break;
        case SDL_SCANCODE_HOME: *pos=0; break;
        case SDL_SCANCODE_END: *pos=total-1; break;
        case SDL_SCANCODE_S: prompt(FIND_VALUE); break;
        case SDL_SCANCODE_G: prompt(GO_TO); break;
        case SDL_SCANCODE_E: case SDL_SCANCODE_RETURN: if (total) prompt(EDIT_VALUE); break;
        case SDL_SCANCODE_F: if (total) return TOGGLE_LOCK | (addr<<16); break;
        case SDL_SCANCODE_L: return CLEAR_LOCKS;
        default: {
            int scan=key==SDL_SCANCODE_N ? NEW_SCAN : key==SDL_SCANCODE_X ? CHANGED_SCAN :
                     key==SDL_SCANCODE_T ? SAME_SCAN : key==SDL_SCANCODE_U ? HIGHER_SCAN :
                     key==SDL_SCANCODE_D ? LOWER_SCAN : 0;
            if (scan) { ui.tab=HITS; ui.cursor[HITS]=0; return scan; }
        }
        }
    }
}
