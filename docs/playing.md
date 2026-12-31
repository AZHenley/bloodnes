# Playing Bloodnes

[Bloodnes](../README.md) · [All guides](README.md)

[Build](#build-and-play) · [Controls](#controls) · [Race mode](#race-mode) · [Headless commands](#headless-commands)

## Build and play

The tested environment is Apple silicon with [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) on PATH.
Run these commands from the repository root. Use your own cartridges.
A ZIP must have a stored or deflated cartridge as its first local entry,
with its size and checksum in the local header.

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
| Space | Pause or resume |
| Period | Advance one frame while paused |
| Tab | Fast-forward |
| Backspace | Hold to rewind up to 600 frames (about 10 seconds) |
| F5 / F8 | Save / load a checkpoint at `<rom-path>.state` |
| M | Toggle sound |
| F11 | Toggle fullscreen |
| Escape | Quit |

F5 atomically replaces the previous state. F8 checks the format, cartridge,
CPU model and checksum before loading. Use trusted local states. Desktop play
writes battery RAM to `<rom-path>.sav` on exit. Headless commands
leave saves untouched.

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

### Port two accessories

Press the same key again to return to a gamepad.

- **F6 · [Zapper](https://www.nesdev.org/wiki/Zapper)**. Aim with the mouse and
  left-click to fire. Letterbox bars count as off-screen. The sensor uses
  an approximate brightness and decay model tied to the CRT beam.
- **F7 · [Power Pad](https://www.nesdev.org/wiki/Power_Pad)**. Keyboard rows
  `1234`, `QWER` and `ASDF` map to side B sensors 1–12. Side A reverses each row.
- **F9 · [Vaus paddle](https://www.nesdev.org/wiki/Arkanoid_controller)**. Move
  the mouse horizontally and left-click to launch. The window maps to the
  145 positions available with the normal bat in US Arkanoid.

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
