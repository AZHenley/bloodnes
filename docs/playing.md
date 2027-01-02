# Playing Bloodnes

[Bloodnes](../README.md) · [All guides](README.md)

[Build](#build-and-play) · [Library](#game-library) · [Controls](#controls) · [Recordings](#recordings) · [Race mode](#race-mode) · [Headless commands](#headless-commands)

## Build and play

The tested environment is Apple silicon with [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) on PATH.
Run these commands from the repository root. Use your own cartridges.
A ZIP can hold folders and notes beside the game. Bloodnes loads its first
`.nes` or `.fds` file, stored or deflated, up to 8 MiB. It refuses
encrypted files.

```sh
brew install sdl3 pkg-config
./dev build
./dev test
bin/bloodnes info /path/to/file.nes
bin/bloodnes play /path/to/file.zip
```

On our macOS 26.7.3 test system, Homebrew SDL 3.4.12 targeted macOS 26
and the linker warned that the build targeted macOS 15. The build and
desktop smoke test passed on that system. Earlier macOS versions remain unverified.

Use `bin/bloodnes info` to check the selected region. See [regional timing](hardware.md#regional-timing)
to override NTSC or PAL detection.

## Game library

With the Xcode command line tools installed, run
`./dev library "/path/to/roms"` to build and open the Mac app. To build
without launching, run `./dev app`. Open `bin/Bloodnes.app` in Finder
to return to your last folder.

**Open Folder** (Command-O) lists .nes, .fds and .zip files directly inside
one folder. Bloodnes leaves them in place and checks the cartridge when
you launch it. Refresh after adding files. Search by title, star games
for **Favorites**, or check **Recent** for the last 30 successful sessions.

For [Disk System games](hardware.md#disk-system), put your 8 KiB
`disksys.rom` beside the disk images or set `BLOODNES_FDS_BIOS` before
launching the library. F2 ejects or reinserts a disk and F3 inserts the
next side. Input recordings only store controller buttons, so they
cannot reproduce disk changes.

Select a title and click **Play** to start normally. To continue from a
checkpoint, select a preview under **Save states** and click **Resume**.
The newest slot is selected by default. The gallery refreshes when you
close the player.

Open **Settings** (Command-comma) to set defaults for future launches from
the library. These preferences are stored locally.

- **Controls** lets each player pick a keyboard key and gamepad button
  for each NES button. Reusing a key swaps the two assignments. Gamepad
  buttons swap only within the selected player.
- **Video** offers smooth filtering, integer scaling and the info panel.
  Turn off smoothing for sharp pixels.
- **Volume** adjusts the player from 0 to 100%. Press **M** to mute in game.
  Sound comes about 27 ms after its picture so that a late frame leaves no gap.
- **Speed** offers 25%, 50%, 100%, 200%, 400% and Max. Audio pitch follows
  the speed. Max runs without a speed limit and silences audio.

## Controls

Play with up to two SDL gamepads or use the keyboard.

| Action | Player 1 | Player 2 |
| --- | --- | --- |
| Move | Arrow keys | W A S D |
| A and B | X and Z | H and G |
| Select and Start | Right Shift and Return | Q and E |

Desktop controls cancel opposite directions on the same axis. Recorded and
agent inputs preserve every button combination.

| Key | Action |
| --- | --- |
| I | Show or hide the [info panel](#info-panel) |
| C | Pause for [memory search and cheats](#memory-search-and-cheats) or return to the game |
| Space | Pause or resume |
| Period | Advance one frame while paused |
| Tab | Fast-forward |
| `-` / `=` / `0` | Slow down / speed up / return to 100% |
| Backspace | Hold to rewind up to 600 frames (about 10 seconds) |
| `[` / `]` | Previous / next save slot |
| F5 / F8 | Save / load the selected slot |
| M | Toggle sound |
| F11 | Toggle fullscreen |
| Escape | Quit |

### Save states

Slot 0 keeps the original `<rom-path>.state` filename. Slots 1–9 use
`<rom-path>.1.state` through `<rom-path>.9.state`. F5 atomically replaces
the selected state and writes a preview beside it with an extra `.png`
extension. Older states work without previews. Choose an empty slot
before saving if you want to keep an earlier checkpoint.

F8 checks the format, cartridge,
CPU model and checksum before loading. Use trusted local states. Desktop play
writes battery RAM to `<rom-path>.sav` and a changed disk to `<rom-path>.track`
on exit. If that fails, the player names the file and exits with status 3, and
the Mac library reports the lost save. Headless commands leave saves untouched.

The command-line player defaults to slot 0. For example, to start in slot 3
and immediately load its contents, run
`BLOODNES_SLOT=3 BLOODNES_RESUME=1 bin/bloodnes play "/path/to/game.nes"`.

### Info panel

Press **I** in play or race mode to open a panel beside the game. Press it
again to hide it. To start with the panel open, run
`BLOODNES_INFO=1 bin/bloodnes play "/path/to/game.nes"`.

- **Playback** shows playing, paused, fast-forward, rewind or race. Space
  pauses the emulator. A game's own Start menu can still be running.
- **FPS** counts forward emulation over roughly a quarter second. **Speed**
  compares that rate with the cartridge's NTSC or PAL timing. Both read zero
  while paused or rewinding. Each bar shows the time between frames. Half
  height is one normal frame interval and amber highlights long intervals.
- **Frame** follows the emulated timeline, including single steps and restores.
  **Rewind** shows how many seconds you can go back. Race mode disables rewind.
- **Hardware** shows the region, mapper number, audio status and port two device.
  The pad rows highlight the last emulated inputs. `-` means Select and `+` means Start.

### Memory search and cheats

Press **C** during normal play. The panel pauses emulation and searches
the 2,048 bytes of internal CPU RAM (`$0000`–`$07FF`). **C** or **Escape**
returns to the previous play or pause state. Race mode disables cheats.

**Find a value** such as lives or health.

1. Press **N** to start a new search. If you know the current number,
   press **S**, type it and press **Return**. Otherwise keep all addresses.
2. Press **C**, change the value in the game, then press **C** again.
3. Press **D** if it decreased, **U** if it increased, **X** if it changed
   either way or **T** if it stayed the same. **S** filters by an exact
   value. Each scan narrows the hits and updates the baseline.
4. Repeat until a few addresses remain. Compare **BASE** (last scan) with
   **NOW** (current value). The **HEX** column shows the same byte in hexadecimal.

Click a row or use the arrow keys to select a byte. Left and Right page
through the list. Click the tabs or press **Tab** to switch between search
hits, all RAM and frozen bytes. **G** jumps to a hexadecimal address.

- **E** or double-click edits the selected byte. Enter a decimal value
  from 0 to 255, or press **X** first for hex. **Return** confirms and
  **Escape** cancels. Editing a frozen byte updates its locked value.
- **F** freezes or releases the selected byte. **L** releases all locks.
  Starting a new search keeps existing locks. Releasing a byte leaves
  its current value in place until the game changes it.

**Mega Man II example.** In Air Man's stage on the tested NTSC cartridge,
press **C**, **G**, type `06C0` and press **Return**. Press **E**, type
`28` and press **Return** to refill health. Press **F** to freeze it,
then **C** to play.

Locks apply at frame boundaries, including after rewind and loading a
checkpoint. A game can still react to a change within a frame. Locks
and searches end when you quit. A checkpoint includes the edited RAM
itself. Save a checkpoint with **F5** before experimenting. If an edit
breaks the game, release all locks before restoring with **F8**.

### Port two accessories

Press the same key again to return to a gamepad.

- **F6 · [Zapper](https://www.nesdev.org/wiki/Zapper)**. Aim with the mouse and
  left-click to fire. Letterbox bars count as off-screen. The sensor uses
  an approximate brightness and decay model tied to the CRT beam.
- **F7 · [Power Pad](https://www.nesdev.org/wiki/Power_Pad)**. Keyboard rows
  `1234`, `QWER` and `ASDF` map to side B sensors 1–12. Side A reverses each row.
- **F9 · [Vaus paddle](https://www.nesdev.org/wiki/Arkanoid_controller)**. Move
  the mouse horizontally and left-click to launch. The window maps to the
  145 positions available with the normal bat in US Arkanoid. The bat stays
  at the edge when the pointer leaves the window.

## Recordings

Select a game in the library and open **Recordings**. Choose **Record Inputs**
for a compact two-controller movie or **Record Video** for an MP4. Pick a new
filename, play, then press **Escape** to finish. A missing or read-only
folder is refused before the player opens. Video encoding starts when you
exit the player. The library reveals the completed file in Finder.

Use **Play Recording** to watch a saved input movie, or **Export Recording to
MP4** to render it. Use the same cartridge revision and power-on settings.
The input file contains only two bytes per frame, with the same button
layout as [headless runs](#headless-commands). It has no cartridge identifier.

Sessions start at power-on with fresh battery RAM and run at normal speed.
Recording and playback leave your saves alone and disable save states,
rewind, cheats and accessories. The limit is 10 million frames.

Video requires Python 3 and FFmpeg with H.264 and AAC support
(`brew install ffmpeg`). Exports include the game picture at 768×720 in
BT.709 color and 48 kHz audio. The info panel, window, speaker volume and
mute setting stay out of the file. If encoding fails after recording, look
for `<output>.mp4.bin` beside the destination and export it to a new name.

The same actions are available from the terminal.

```sh
bin/bloodnes record "/path/to/game.nes" run.bin
bin/bloodnes watch "/path/to/game.nes" run.bin
python3 tools/video.py "/path/to/game.nes" run.mp4 --inputs run.bin
python3 tools/video.py "/path/to/game.nes" new-session.mp4
```

## Race mode

```sh
bin/bloodnes race /path/to/file.zip
python3 tools/race.py /path/to/file.zip --output .cache/attempt.bin
```

Race mode shows both players' buttons below the screen and disables
playback shortcuts and accessories. The optional recorder starts with
fresh battery RAM, leaves saves alone and verifies the result headlessly
before writing the input file. See [timing and replay](speedrunning.md#desktop-race-mode).

## Headless commands

```sh
bin/bloodnes run /path/to/file.nes 600 frame.png
bin/bloodnes run /path/to/file.nes 600 frame.png inputs.bin
bin/bloodnes test /path/to/diagnostic.nes 1800
```

The optional input file holds two bytes per frame, one per controller.
Bits 0–7 represent A, B, Select, Start, Up, Down, Left and Right.
Missing frames have no buttons pressed. The JSON report includes the
frame count, CPU cycles, halt state, and checksums of RAM and the image.
Use `/dev/null` as the picture path to play inputs without keeping a picture.
`test` understands blargg's memory status convention. A result of 256
means the signature was absent.

### Replay by controller poll

For recordings indexed by controller polls, use the same two-byte layout
per falling edge of the controller strobe. Multiple polls in one frame
consume separate pairs. Polls after the last pair read neutral pads.

```sh
bin/bloodnes latches /path/to/file.nes inputs.bin polls.bin
bin/bloodnes replay /path/to/file.nes polls.bin 100000 600 endpoint.png
python3 tests/replay.py
```

`latches` plays the per-frame input and writes a new file with one pair
for every falling edge. It accepts at most ten million frames and limits
output to 64 MiB. To repeat the same duration, pass the returned
`input_frame` to `replay` as the frame budget and subtract that number
from `frames` for the tail. A program reading live buttons while strobe
is high can observe changes absent from a latch-only recording.

Append `--unplugged` to both commands to disconnect port two. Even an
idle [standard pad](https://www.nesdev.org/wiki/NES_controller) reports
ones after eight reads. An empty port keeps reporting zero. This can
affect how many times a game retries a read during sample playback.

In the example, replay has up to 100,000 frames to consume the input, followed by
600 extra frames. The JSON includes the number of pairs consumed, the CPU
cycle of the final pair, its frame and the final video and RAM checksums.
Exit status 2 indicates a halt or timeout. `complete` only means the game
latched all pairs. Check the endpoint to establish the outcome.

### Check game endings

To replay the [reviewed endings](../RESUME.md#reviewed-game-endings), supply a
directory of local iNES files or single-game ZIPs. The optional download
gets the public controller inputs only. Later runs can omit `--fetch`.

```sh
python3 tests/endings.py "$GAMES" --fetch --jobs 4
```

The test requires all matching cartridges and checks movie hashes, CPU
timing, video and RAM. Inspect the PNG files under `.cache/endings/screens`
when a result changes.
