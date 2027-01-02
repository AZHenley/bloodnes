// macOS loads SDL and its framework dependencies when opening a player.
// Keep direct C type checking against the installed SDL headers. There is
// no dynamic lookup on the frame path or in the input or audio loops.
#include <dlfcn.h>

#define BN_SDL_FUNCTIONS(X) \
 X(ClearAudioStream) X(CloseGamepad) X(CreateTexture) X(CreateWindowAndRenderer) \
 X(DelayPrecise) X(DestroyAudioStream) X(DestroyRenderer) X(DestroyTexture) \
 X(DestroyWindow) X(GetAudioDeviceFormat) X(GetAudioStreamDevice) \
 X(GetAudioStreamQueued) X(GetDisplayForWindow) \
 X(GetDisplayUsableBounds) X(GetError) X(GetGamepadButton) X(GetGamepadID) \
 X(GetKeyboardState) X(GetMouseFocus) X(GetMouseState) X(GetTicks) X(GetTicksNS) \
 X(GetWindowFlags) X(GetWindowPosition) X(GetWindowSize) X(Init) X(InitSubSystem) \
 X(OpenAudioDeviceStream) X(OpenGamepad) X(PeepEvents) X(PumpEvents) \
 X(PutAudioStreamData) X(Quit) X(RenderClear) X(RenderCoordinatesFromWindow) \
 X(RenderDebugText) X(RenderFillRect) X(RenderPresent) X(RenderTexture) \
 X(ResumeAudioStreamDevice) X(SetAppMetadata) X(SetAudioStreamFrequencyRatio) \
 X(SetAudioStreamGain) X(SetHint) X(SetRenderDrawColor) X(SetRenderLogicalPresentation) \
 X(SetTextureScaleMode) X(SetWindowFullscreen) X(SetWindowPosition) X(SetWindowSize) \
 X(SetWindowTitle) X(UpdateTexture) X(WaitEventTimeout) X(snprintf) X(strlcpy) X(strtol) \
 X(strtoul)

#define BN_DECLARE(name) __typeof__(&SDL_##name) fn_##name;
static struct { BN_SDL_FUNCTIONS(BN_DECLARE) } sdl;
#undef BN_DECLARE

static bool load_sdl(void) {
    static void *library;
    if (library) return true;
    void *handle = dlopen("@rpath/libSDL3.0.dylib", RTLD_NOW | RTLD_LOCAL);
    if (!handle) {
        fprintf(stderr, "Cannot load SDL3: %s\n", dlerror());
        return false;
    }
#define BN_LOAD(name) do { \
    sdl.fn_##name = dlsym(handle, "SDL_" #name); \
    if (!sdl.fn_##name) { \
        fprintf(stderr, "Cannot load SDL_" #name ": %s\n", dlerror()); \
        dlclose(handle); \
        return false; \
    } \
} while (0);
    BN_SDL_FUNCTIONS(BN_LOAD)
#undef BN_LOAD
    library = handle;
    return true;
}
#undef BN_SDL_FUNCTIONS

#define SDL_ClearAudioStream sdl.fn_ClearAudioStream
#define SDL_CloseGamepad sdl.fn_CloseGamepad
#define SDL_CreateTexture sdl.fn_CreateTexture
#define SDL_CreateWindowAndRenderer sdl.fn_CreateWindowAndRenderer
#define SDL_DelayPrecise sdl.fn_DelayPrecise
#define SDL_DestroyAudioStream sdl.fn_DestroyAudioStream
#define SDL_DestroyRenderer sdl.fn_DestroyRenderer
#define SDL_DestroyTexture sdl.fn_DestroyTexture
#define SDL_DestroyWindow sdl.fn_DestroyWindow
#define SDL_GetAudioDeviceFormat sdl.fn_GetAudioDeviceFormat
#define SDL_GetAudioStreamDevice sdl.fn_GetAudioStreamDevice
#define SDL_GetAudioStreamQueued sdl.fn_GetAudioStreamQueued
#define SDL_GetDisplayForWindow sdl.fn_GetDisplayForWindow
#define SDL_GetDisplayUsableBounds sdl.fn_GetDisplayUsableBounds
#define SDL_GetError sdl.fn_GetError
#define SDL_GetGamepadButton sdl.fn_GetGamepadButton
#define SDL_GetGamepadID sdl.fn_GetGamepadID
#define SDL_GetKeyboardState sdl.fn_GetKeyboardState
#define SDL_GetMouseFocus sdl.fn_GetMouseFocus
#define SDL_GetMouseState sdl.fn_GetMouseState
#define SDL_GetTicks sdl.fn_GetTicks
#define SDL_GetTicksNS sdl.fn_GetTicksNS
#define SDL_GetWindowFlags sdl.fn_GetWindowFlags
#define SDL_GetWindowPosition sdl.fn_GetWindowPosition
#define SDL_GetWindowSize sdl.fn_GetWindowSize
#define SDL_Init sdl.fn_Init
#define SDL_InitSubSystem sdl.fn_InitSubSystem
#define SDL_OpenAudioDeviceStream sdl.fn_OpenAudioDeviceStream
#define SDL_OpenGamepad sdl.fn_OpenGamepad
#define SDL_PeepEvents sdl.fn_PeepEvents
#define SDL_PumpEvents sdl.fn_PumpEvents
#define SDL_PutAudioStreamData sdl.fn_PutAudioStreamData
#define SDL_Quit sdl.fn_Quit
#define SDL_RenderClear sdl.fn_RenderClear
#define SDL_RenderCoordinatesFromWindow sdl.fn_RenderCoordinatesFromWindow
#define SDL_RenderDebugText sdl.fn_RenderDebugText
#define SDL_RenderFillRect sdl.fn_RenderFillRect
#define SDL_RenderPresent sdl.fn_RenderPresent
#define SDL_RenderTexture sdl.fn_RenderTexture
#define SDL_ResumeAudioStreamDevice sdl.fn_ResumeAudioStreamDevice
#define SDL_SetAppMetadata sdl.fn_SetAppMetadata
#define SDL_SetAudioStreamFrequencyRatio sdl.fn_SetAudioStreamFrequencyRatio
#define SDL_SetAudioStreamGain sdl.fn_SetAudioStreamGain
#define SDL_SetHint sdl.fn_SetHint
#define SDL_SetRenderDrawColor sdl.fn_SetRenderDrawColor
#define SDL_SetRenderLogicalPresentation sdl.fn_SetRenderLogicalPresentation
#define SDL_SetTextureScaleMode sdl.fn_SetTextureScaleMode
#define SDL_SetWindowFullscreen sdl.fn_SetWindowFullscreen
#define SDL_SetWindowPosition sdl.fn_SetWindowPosition
#define SDL_SetWindowSize sdl.fn_SetWindowSize
#define SDL_SetWindowTitle sdl.fn_SetWindowTitle
#define SDL_UpdateTexture sdl.fn_UpdateTexture
#define SDL_WaitEventTimeout sdl.fn_WaitEventTimeout
#define SDL_snprintf sdl.fn_snprintf
#define SDL_strlcpy sdl.fn_strlcpy
#define SDL_strtol sdl.fn_strtol
#define SDL_strtoul sdl.fn_strtoul
