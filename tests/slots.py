"""Exercise save slots on a generated cartridge with a temporary SDL player."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from player_fixture import build
from protocol import probe


def automate(folder):
    host = folder/'host/desktop.c'
    host.rename(folder/'host/player.c')
    host.write_text(r"""
#define bn_poll real_poll
#include "player.c"
#undef bn_poll
static void press(SDL_Scancode key) {
    SDL_Event e={0};
    e.type=SDL_EVENT_KEY_DOWN;
    e.key.scancode=key;
    if (!SDL_PushEvent(&e)) exit(7);
}
uint32_t bn_poll(void) {
    static int step;
    static const SDL_Scancode keys[]={
        SDL_SCANCODE_UNKNOWN, SDL_SCANCODE_F5, SDL_SCANCODE_RIGHTBRACKET,
        SDL_SCANCODE_F5, SDL_SCANCODE_LEFTBRACKET, SDL_SCANCODE_F8
    };
    if (getenv("RESUME_TEST")) press(SDL_SCANCODE_ESCAPE);
    else if (step<6) press(keys[step]);
    else if (step==6) {
        // All within one frame. Slot 0 moves to 8, saves, moves to 9 and quits.
        press(SDL_SCANCODE_LEFTBRACKET); press(SDL_SCANCODE_LEFTBRACKET);
        press(SDL_SCANCODE_F5); press(SDL_SCANCODE_RIGHTBRACKET);
        press(SDL_SCANCODE_ESCAPE);
    }
    step++;
    return real_poll();
}
""")


def test():
    with TemporaryDirectory() as td:
        folder=Path(td)
        rom=folder/'slot probe.nes'
        rom.write_bytes(probe())
        exe=build(folder,automate)
        env=dict(os.environ,SDL_VIDEO_DRIVER='dummy',SDL_AUDIO_DRIVER='dummy',SDL_RENDER_DRIVER='software',
                 BLOODNES_SLOT='0',BLOODNES_RESUME='0')
        def run():
            return subprocess.run([exe,'play',rom],env=env,capture_output=True,timeout=10)
        result=run()
        assert result.returncode==0 and b'Slot 0 loaded' in result.stderr, result.stderr
        # The last five keys arrive within one frame and act in the order pressed.
        assert result.stderr.endswith(b'Slot 9 selected\nSlot 8 selected\nSlot 8 saved\nSlot 9 selected\n'), result.stderr
        zero=Path(str(rom)+'.state')
        one=Path(str(rom)+'.1.state')
        assert zero.read_bytes()!=one.read_bytes()
        for save in (zero,one):
            assert Path(str(save)+'.png').read_bytes().startswith(b'\x89PNG')
        env.update(RESUME_TEST='1',BLOODNES_RESUME='1',BLOODNES_SLOT='1')
        assert run().returncode==0
        one.write_bytes(b'invalid')
        assert run().returncode!=0
        for number in ['2','10','bad']:
            env['BLOODNES_SLOT']=number
            assert run().returncode!=0
        # Escape ends a session with a battery. The long name leaves no room for .sav, so only the save is lost.
        cart=bytearray(probe())
        cart[6]|=2
        env.update(BLOODNES_RESUME='0',BLOODNES_SLOT='0')
        for name,status in (('battery',0),('b'*248,3)):
            rom=folder/f'{name}.nes'
            rom.write_bytes(cart)
            result=run()
            assert result.returncode==status and (b'.nes.sav' in result.stderr)==(status==3), result
        assert (folder/'battery.nes.sav').exists()
        # A race saves even if nobody reads its report, and reports even if it can't save.
        (folder/'battery.nes.sav').unlink()
        reader,writer=os.pipe()
        os.close(reader)
        result=subprocess.run([exe,'race',folder/'battery.nes'],env=env,stdout=writer,stderr=subprocess.PIPE,timeout=10)
        os.close(writer)
        assert result.returncode!=0 and (folder/'battery.nes.sav').exists(), result
        result=subprocess.run([exe,'race',rom],env=env,capture_output=True,timeout=10)
        assert result.returncode==3 and b'"frames"' in result.stdout and b'.nes.sav' in result.stderr, result
        print('PASS legacy and numbered slots, previews, resume, invalid state rejection and a lost battery save')


if __name__=='__main__':
    test()
