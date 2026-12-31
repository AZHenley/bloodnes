# Bloodnes

Bloodnes is an independent NES emulator written in [Blood](https://github.com/anomalyco/blood).
It has a desktop player, a headless runner, and an agent interface for
observing, branching and replaying deterministic sessions. SDL3 host IO
lives in a small C shim. The CPU, PPU, APU and cartridge hardware run in Blood.

[Development plan](PLAN.md) · [Validation results and ongoing work](RESUME.md)

## Game compatibility

The [licensed-cartridge benchmark](docs/compatibility.md) covered 665 of
1,127 catalog configurations. All 665 completed the extended replay and had
video comparisons with two independent emulators. The [ending tests](RESUME.md#reviewed-game-endings)
reproduced 33 reviewed routes across 24 games. The [ten best-sellers
suite](docs/top-ten.md) tests successful routes and failed recordings
separately. Full gameplay and hardware timing remain unverified across
the catalog.

See [seeded fuzzing](docs/fuzzing.md) for timing and rewind tests and
[regional gameplay checks](docs/pal-play.md) for 25 PAL and four NTSC outcomes.
The catalog runner can also audit Japanese Famicom cartridges separately.

The [Super Mario Bros. speedrun tests](docs/speedrunning.md) check one-frame
changes at the flagpole and the 8-4 wall jump, two tool-assisted routes
and a controller recording from a console replay archive.

## Accuracy checks

Bloodnes passed all 147 tests in the pinned [AccuracyCoin](https://github.com/100thCoin/AccuracyCoin)
suite in both CPU modes. Run the standalone check after building.

```sh
python3 tests/diagnostics.py --accuracycoin
```

The runner verifies the ROM checksum and checks the displayed score
against the individual results in emulated RAM. It saves the result
screen to `.cache/accuracy.png` and exits nonzero on an incomplete run
or any missed test. The [validation notes](RESUME.md) cover other suites,
known failures, game checks and benchmark conditions.

To compare the same pinned test against locally installed Libretro cores,
use the host described in the benchmarking section. Pass one `--core`
per native library.

```sh
python3 tests/coin_compare.py --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM"
```

The runner reads the 147 result slots from system RAM and skips six
unused addresses. It retries an incomplete external run with three times
the frame budget. A core without exposed RAM is marked unavailable.
The Bloodnes check also verifies the score on screen.

Normal play uses the FF behavior of immediate LAX ($AB). This
undocumented instruction loads the supplied byte into both A and X.
[Reported hardware behavior](https://www.nesdev.org/wiki/Talk%3AProgramming_with_unofficial_opcodes)
can vary. Snapshots automatically resume with their saved behavior.
Setting `BLOODNES_LXA=EE` or `BLOODNES_LXA=FF` explicitly locks the
session to that model and rejects incompatible snapshots.

The [single-step traces](https://github.com/SingleStepTests/65x02/tree/main/nes6502)
expect EE. `tests/cpu.sh` uses that model for all 256 files by default.
For a direct comparison with the console, `BLOODNES_LXA=FF tests/cpu.sh`
reports 4,422 differences confined to $AB. Neither run skips any cases.
The native tests independently check the console behavior for all
65,536 accumulator and operand combinations.

Power-on palette RAM defaults to [a measured NTSC sample](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/blargg_ppu_tests_2005.09.15b/source/power_up_palette.asm).
Real units can differ. Use `BLOODNES_POWER_PALETTE=zero` to replay movies
recorded with the old startup colors. Reset preserves palette RAM.

CPU work RAM starts at zero. Set `BLOODNES_POWER_RAM=striped` to alternate
four zero bytes and four $FF bytes throughout the 2 KiB at power-on.
This reproduces the [replay archive's startup convention](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48)
for games such as Marble Madness and Rad Racer. For the Golf recording
use `BLOODNES_POWER_RAM=ones` to fill all 2 KiB with $FF. Neither setting
changes cartridge RAM or overwrites memory during a soft reset.

Bloodnes tracks NTSC [color emphasis](https://www.nesdev.org/wiki/Colour_emphasis)
per pixel, including changes within a scanline. Desktop video, PNG
captures and Zapper sensing share the same display colors. Frames with
emphasis use RGB PNGs. Other frames keep the indexed format. Agent
`image_crc` and the `run` and `replay` video checksums still cover the raw
palette indices. Use the PNG when comparing tints. See the
[color tests](RESUME.md#ntsc-color-emphasis) for calibration limits.

## Build and play

The tested environment is Apple silicon with Blood 0.0.25 on PATH.
Install SDL3 and pkg-config before building. Use your own cartridges.
A ZIP must have a stored or deflated cartridge as its first local entry,
with its size and checksum in the local header.

```sh
brew install sdl3 pkg-config
./dev build
./dev test
bin/bloodnes info /path/to/file.nes
bin/bloodnes play /path/to/file.zip
```

For a profile-guided build, install the matching LLVM `llvm-profdata`
tool and pass representative local games to `./dev pgo`. On macOS the
script uses `xcrun`. Set `LLVM_PROFDATA` to override the tool path.

```sh
./dev pgo "$GAME_A" "$GAME_B" "$GAME_C" "$GAME_D"
```

Training alternates the two controller scripts from `tests/gameplay.py`
for 1,500 frames per cartridge. Use `--frames N` to change that duration.
The script builds a fresh reference, collects temporary profiles, then
checks frame counts, sampled video and every PCM sample by rolling hash
before replacing `bin/bloodnes`. A warning about unprofiled functions is
expected because the scripts exercise only part of the emulator.
Benchmark on separate games to check generalization. Run `./dev build`
to return to the ordinary release.

| Action | Player 1 | Player 2 |
| --- | --- | --- |
| Move | Arrow keys | W A S D |
| A and B | X and Z | H and G |
| Select and Start | Right Shift and Return | Q and E |

Desktop controls cancel opposite directions on the same axis. Recorded and
agent inputs preserve every button combination.

Two SDL gamepads can also be used. Space pauses, period advances one
frame, Tab fast-forwards, M mutes, F11 toggles fullscreen, F5/F8 save
and restore a persistent checkpoint at `<rom-path>.state`, and Escape quits.
Hold Backspace to rewind up to 600 frames (about 10 seconds).
F6 toggles a port-two Zapper. Aim with the mouse and left-click to fire.
Letterbox bars are off-screen. The [light sensor](https://www.nesdev.org/wiki/Zapper)
uses an approximate brightness and decay model tied to the CRT beam.
F7 toggles a port-two [Power Pad](https://www.nesdev.org/wiki/Power_Pad).
Keyboard rows `1234`, `QWER` and `ASDF` map to side B sensors 1–12.
Side A reverses each row. Press the active device key again for a gamepad.
F9 toggles a port-two [Vaus paddle](https://www.nesdev.org/wiki/Arkanoid_controller).
Move the mouse horizontally and left-click to launch. The desktop maps the
window to the 145 positions available with the normal bat in US Arkanoid.
F5 atomically replaces the previous state. F8 checks the format, cartridge,
CPU model and checksum before loading. Use trusted local states. Desktop play
writes battery RAM to `<rom-path>.sav` on exit. Headless commands
leave saves untouched.

### Race mode

```sh
bin/bloodnes race /path/to/file.zip
python3 tools/race.py /path/to/file.zip --output .cache/attempt.bin
```

Race mode shows both players' buttons below the screen and disables
playback shortcuts and accessories. The optional recorder starts with
fresh battery RAM, leaves saves alone and verifies the result headlessly
before writing the input file. See [timing and replay](docs/speedrunning.md#desktop-race-mode).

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

To replay the [reviewed endings](RESUME.md#reviewed-game-endings), supply a
directory of local iNES files or single-game ZIPs. The optional download
gets the public controller inputs only. Later runs can omit `--fetch`.

```sh
python3 tests/endings.py "$GAMES" --fetch --jobs 4
```

The test requires all matching cartridges and checks movie hashes, CPU
timing, video and RAM. Inspect the PNG files under `.cache/endings/screens`
when a result changes.

Implemented mapper IDs are 0, 1, 2, 3, 4, 5, 7, 9, 10, 11, 13, 19, 21, 22, 23, 24, 25, 26, 28, 31,
32, 34, 37, 47, 64, 66, 69, 71, 75, 78, 79, 87, 101, 105, 113, 118, 119, 140, 180, 184, 206 and 232.
[PAL-ZZ](https://www.nesdev.org/wiki/INES_Mapper_037) and
[NES-EVENT](https://www.nesdev.org/wiki/INES_Mapper_105) have synthetic bank and reset tests.
The tournament timer uses the 375-second setting. For [DxROM](https://www.nesdev.org/wiki/INES_Mapper_206)
the loader recognizes specific legacy MMC3 dumps by checksum, including R.B.I. Baseball
and Ring King. Their old mapper 4 snapshots are incompatible. Gauntlet shipped
on both boards with identical data, so its declared mapper takes precedence.
Board support varies. [Jaleco 87 and 101](https://www.nesdev.org/wiki/INES_Mapper_087),
[Jaleco 140](https://www.nesdev.org/wiki/INES_Mapper_066) and
[Sunsoft-1](https://www.nesdev.org/wiki/Sunsoft_1) have synthetic coverage
of bank selection and the $6000–$7FFF register window.
[Mapper 47](https://www.nesdev.org/wiki/INES_Mapper_047) uses a paired
outer bank and MMC3 write protection. Both games on the US mapper 47
cartridge and all three on the PAL mapper 37 cartridge have gameplay tests.
[Irem G-101](https://www.nesdev.org/wiki/INES_Mapper_032) supports the two
program layouts and [Major League's fixed wiring](https://www.nesdev.org/wiki/Submapper#032:_Irem_G101).
[Konami VRC1](https://www.nesdev.org/wiki/VRC1) has three switchable
program windows and two split graphics bank selectors. Both Famicom
boards have synthetic checks in `tests/outer_banks.py`. Real cartridge
verification is still pending.
[VRC2 and VRC4](https://www.nesdev.org/wiki/INES_Mapper_023) support all
nine documented wiring variants on 21, 22, 23 and 25. Use NES 2.0
submappers for exact pin selection. Legacy headers combine address
pairs where ambiguous. See the [VRC checks](RESUME.md#vrc2-and-vrc4).
[Namco 163](https://www.nesdev.org/wiki/Namco_163) on mapper 19
supports banked patterns and nametables, CPU cycle IRQs, protected
external RAM and a shared 128-byte [wavetable and register file](https://www.nesdev.org/wiki/Namco_163_audio).
For battery saves, use NES 2.0 to distinguish internal RAM from external
RAM. Legacy images assume external RAM. Submappers 1 and 2 disable sound.
The default gain assumes a 12 dB boost. The analog output, power-on
contents and debug pins have no hardware validation here. Mixed CHR
ROM and RAM on this mapper is unsupported.
[VRC6](https://www.nesdev.org/wiki/VRC6) on 24 and 26 includes PRG,
CHR and nametable banking, RAM enable, cycle and scanline IRQs and both
[pulses plus the saw channel](https://www.nesdev.org/wiki/VRC6_audio).
Analog mix levels are approximate. Run `python3 tests/expansion.py DIR`
with the local [audio diagnostics](https://github.com/bbbradsmith/nes-audio-tests/tree/99ef107f3f3ffe19f72937507ca0820a4f5c34cd/build)
to check pitch, silence, relative level and replay after state import.
[Action 53](https://www.nesdev.org/wiki/INES_Mapper_028) supports
switchable 8 KiB CHR RAM pages and 16 or 32 KiB PRG windows.
[Mapper 78](https://www.nesdev.org/wiki/INES_Mapper_078) implements
both mirroring variants. Unspecified headers use single-screen
mirroring unless the old alternative nametable flag selects H/V.
[Inverted UNROM](https://www.nesdev.org/wiki/UxROM) switches the upper
PRG window on mapper 180.
NES 2.0 headers can specify absent or mirrored PRG RAM. [MMC1](https://www.nesdev.org/wiki/MMC1)
supports SNROM RAM disable and banked 16 or 32 KiB work RAM. This
assumes both CHR selectors agree on the shared address lines.
FME-7 selects RAM pages through register 8. Old snapshots and battery
files with 8 KiB of work RAM cannot be loaded for newly banked games
that declare larger capacities. Mixed volatile and battery RAM generally
share one save file. On [MMC5](https://www.nesdev.org/wiki/MMC5#PRG-RAM_configurations)
boards with an explicit 8 KiB battery chip and 8 KiB volatile chip,
the next desktop save writes only the first 8 KiB. Older combined saves
load from their first half. Full snapshots still preserve both chips.
Legacy MMC5 headers use a 64 KiB superset because they omit chip sizes.
Mappers 3, 4, 11, 19, 24, 26, 66 and 78 use the NES 2.0 volatile CHR RAM size
for banked pattern memory up to 128 KiB. Mapper 4 images over 512 KiB
can use the [1 MiB flash board extension](https://forums.nesdev.org/viewtopic.php?p=206031).
See the [board report tests](RESUME.md#holy-mapperel) for coverage.
For legacy mapper 4 headers, the two known US HKROM payloads select
MMC6 by combined PRG and CHR checksum. Explicit NES 2.0 submappers take
precedence. Old MMC3 snapshots of these two games are incompatible.
MMC5 has bank switching, ExRAM, fill mode, extended attributes, a
multiplier and scanline interrupts. The [scanline detector](https://www.nesdev.org/wiki/MMC5#Scanline_detection_and_IRQ)
watches three identical nametable reads and clocks on the next read,
normally the attribute fetch at dot 4. MMC5 split screen and audio
and most specialty controllers are still missing.

### Regional timing

Bloodnes uses NTSC by default. It reads PAL from NES 2.0 byte 12 and
clean iNES byte 9. Known PAL-only legacy payloads also select PAL. Use `BLOODNES_REGION=pal` or `BLOODNES_REGION=ntsc`
for a regionless or dual-region game. `bin/bloodnes info FILE` shows the selected
region. Snapshots require the same region on restore.

PAL mode uses [312 lines and 16 PPU dots per five CPU cycles](https://www.nesdev.org/wiki/Cycle_reference_chart),
50 Hz pacing, PAL emphasis bits, audio periods and frame interrupts. The
library runner scores ten PAL APU programs from their displayed verdicts.
The desktop and Zapper use the [2C07 black border](https://www.nesdev.org/wiki/PPU_rendering#PAL).
Use `nes.image(display=True)` or the `display` operation for that picture.
The default `image` and frame hashes retain the raw 256×240 picture.
PAL video, OAM refresh, DMA edge cases and startup alignment still need
comparison with physical consoles. Dendy timing is unsupported.

## Agent control

Run `bin/bloodnes serve FILE` for newline-delimited JSON over standard IO.
The Python client owns one emulator process. For example, from the repo root
with `rom` set to your cartridge path in Python 3.9 or newer, try

```python
from tools.agent import Bloodnes

with Bloodnes(rom) as nes:
    nes.run([{"frames": 120}, {"frames": 2, "p1": "Start"}])
    nes.request("save", slot=0)
    paths = [[{"frames": 10, "p1": direction}] for direction in ("Left", "Right+A")]
    futures = nes.predict(paths, watch=[0, 1])
    assert nes.run(paths[0], watch=[0, 1]) == futures[0]
    nes.request("restore", slot=0)
```

Use `nes.image()` for PNG bytes, `nes.ram()` for internal RAM and
`nes.sprites()` for visible OAM entries. The wire format uses
`{"op":"run","moves":[[60,8,0]],"until":[10,256]}` to hold Start on
port one for up to 60 frames or until byte 10 changes. Use 0–255 in
place of 256 for equality. Predictions share a 3,600 frame budget across
up to 64 paths. Checkpoint slots 0–15 last for the session.
Use `end, data = nes.sample(steps, watch=[1, 2])` to collect these
addresses at **every** frame boundary. The returned bytes are in frame
order, with each row in watch order. The native `sample` operation returns
`end` and base64 `samples`. It advances the same timeline as `run` and
includes the frame that satisfied `until`. The MCP tool returns arrays of
bytes in `rows` and accepts up to 4,096 requested bytes per call.

For a light gun, set `zapper` on each step in Python or MCP. For example,
`{"frames": 5, "zapper": {"x": 138, "y": 52, "trigger": true}}`.
Use x=0–255, y=0–239, or y=240 for off-screen. Keep the aim on the
target during the game's flash after releasing the trigger. The native
form is `[frames, pad1, 0, x, y, trigger]` with trigger 0 or 1.
Omit accessory and extra player fields for two standard controllers.
Run `python3 tests/lightgun.py "$DUCK_HUNT"` with a standalone US
cartridge to exercise Game A using sprite positions and off-screen controls.

To disconnect port two in Python or MCP, use
`{"frames": 60, "p1": "Right", "unplugged": true}`. The native
segment is `[60, 128, "unplugged"]`. Each segment selects its own devices.

For a Vaus paddle, supply `{"frames": 4, "paddle": {"position": 72, "fire": true}}`
in Python or MCP. The native form is `[frames, pad1, "paddle", position, fire]`
with fire 0 or 1. The emulator exposes 0–160 knob steps. Use 0–144 for the
normal bat. The extra travel models the raw wraparound range, including an
all-ones byte at 157 that can be mistaken for a disconnected device. The
conversion timer is approximate and samples the knob at the strobe.
Run `python3 tests/paddle.py "$ARKANOID"` with the standalone US cartridge.

For the [Four Score](https://www.nesdev.org/wiki/Four_Score), include
`p3` or `p4` on every connected step. For example,
`{"frames": 10, "p3": "A", "p4": "Left+B"}` presses buttons on both
extra controllers in Python or MCP. An empty string keeps the adapter
connected with all buttons on that controller released. The wire format
is `[frames, pad1, pad2, pad3, pad4]`. The adapter uses both ports.
The agent models the four-player serial reports. Desktop bindings
and adapter turbo switches are outside this mode. Run
`python3 tests/four_score.py "$ALLPADS"` with the local Allpads r8 diagnostic.

For the Power Pad, use `{"frames": 30, "mat": [2, 3]}` in Python or MCP.
An empty list releases all sensors. The wire format is
`[frames, pad1, 0, mask]` where bit 0 is sensor 1 and bit 11 is sensor 12.
Run `python3 tests/power_pad.py "$ATHLETIC_WORLD" "$DANCE_AEROBICS" "$TRACK_MEET"`
to compare motion and idle from identical machine states.

For cross-process replay, write `nes.export_state()` to a binary file and
pass the bytes to `nes.import_state(data)` in another session. The JSON
operations are `export` and `import` with a base64 `state` field on import.
The request limit is 409,600 bytes. States contain RAM and video, including
private gameplay data, and omit cartridge ROM. Format changes can invalidate
old states. After editing machine structs regenerate the codec using
`python3 tools/state_codec.py` and run `python3 tests/states.py`.
Enable rewind with `nes.request("history", frames=600)`, inspect capacity
and availability with `nes.request("history")`, and undo frames with
`nes.request("rewind", frames=30)`. Setting capacity (0–600) starts an empty
history. Agent sessions default to zero. Predictions leave it untouched.
Reset, CPU stepping, restore and import start a new history. Each retained
frame typically costs about 85 KB.
See [the handoff](RESUME.md) for validation commands and remaining work.

## Connect an MCP client

Build the emulator first. With [uv](https://docs.astral.sh/uv/) installed,
the optional stdio server can run from any directory. It uses the
[Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk).
Use absolute paths in your client's server configuration.

```json
{
  "mcpServers": {
    "bloodnes": {
      "command": "uv",
      "args": ["run", "/path/to/bloodnes/tools/mcp_server.py", "/path/to/cartridge.nes"]
    }
  }
}
```

The cartridge is fixed at launch. Each server has its own live emulator,
RAM, and 16 in-memory checkpoints. No tool exposes file loading, saving
to disk, or shell commands. All numeric inputs are decimal.

| Tools | Use |
| --- | --- |
| `status`, `screen` | Inspect registers and checksums or capture the current PNG |
| `save`, `restore`, `reset` | Snapshot the console, revisit a branch or press reset |
| `history`, `rewind` | Retain a rolling window and undo committed frames |
| `sample` | Advance and record watched memory on each frame |
| `predict`, `run` | Compare input paths and commit a choice |
| `read`, `ram_diff` | Peek CPU bytes or find changes relative to a saved slot |
| `cpu` | Stop before a program counter or after a memory condition |
| `dmc_trace` | Predict sample channel activity without advancing the session |
| `sprites`, `tiles`, `palette` | Inspect OAM, physical nametable rows and palette bytes |

The native JSON request `{"op":"pcm","frames":5}` and Python
`nes.pcm(5)` preview 1–30 frames with inputs held. The result contains
signed 16-bit mono samples at 48 kHz. The preview leaves the live
machine and rewind history untouched. Headless play skips the output
filter, so allow a short settling interval when measuring levels.

To debug sample playback, call `dmc_trace` with `{"steps":50000,"limit":256}`.
The native JSON protocol takes the same fields with `"op":"dmc_trace"`.
The first event shows the current state. Following events record changes
to the DAC output, rate register, byte count, fetch address, sample buffer
occupancy, silence or IRQ flag. Each includes the absolute CPU cycle,
next PC, remaining bits and timer countdown. Sampling at instruction
boundaries can combine several changes into one event. The trace stops
at a CPU halt, the step budget (1 to 1,000,000) or the first omitted event
(`truncated`). The limit includes the initial event and ranges from 1 to
1,024. It defaults to 64 over MCP and 256 over native JSON.

Try saving slot 0, holding Right for 12 frames, and asking for increased
bytes in `ram_diff`. Restore slot 0 and use those addresses in `watch`
when predicting Left and Right. This can help identify player coordinates
without a game-specific memory map. Example `predict` arguments follow.

```json
{
  "paths": [
    [{"frames": 12, "p1": "Left"}],
    [{"frames": 12, "p1": "Right+A", "p2": "B"}]
  ],
  "watch": [0, 1, 2],
  "until": {"address": 1}
}
```

Omit `until` for fixed-duration runs. Add `value` to stop on equality.
Run `uv run tests/mcp_stdio.py` to exercise the tools with two clients
and a generated input probe.

## Explore a library with bots

Use a local directory of your own cartridges and a fresh output path for
each run. No game files or saves are written. Reports contain cartridge
hashes, inputs, registers and checksums. Keep them private.

```sh
mkdir -p .cache
python3 tests/explore.py "$GAMES" --output .cache/movies.jsonl
python3 tests/explore.py "$GAMES" --retry-review .cache/movies.jsonl --rounds 30 --frames 45 --output .cache/longer.jsonl
python3 tests/explore.py "$LIGHT_GUN_GAME" --device zapper --start-taps 2 --rounds 40 --frames 45 --output .cache/gun.jsonl
python3 tests/explore.py "$GAMES" --replay .cache/movies.jsonl --exe bin/bloodnes --output .cache/replayed.jsonl
```

Pass one ZIP, one NES file or a directory. Choose `--device pad` (default),
`two-pads`, `four-score`, `paddle`, `zapper` or `mat` during exploration. The Zapper policy samples
a sprite, center screen and random aim. The mat policy tries holds and
alternating footsteps. Use `--start-taps 2` to stop sending Start after
two attempts, which helps avoid pausing a game in progress. Try
`--warmup 510` to wait out a longer opening animation. Replays use the recorded controller data.

By default the bot waits 150 frames, then compares four paths per round for 12
rounds of 24 frames. It prioritizes reproducing CPU halts, periodically
taps Start, and explores outcomes that differ from waiting. It checks
each chosen prediction against live execution. It has no knowledge of
the game's goals. `EXPLORED` does not imply a level was reached.

* `REVIEW_SOLID` flags three consecutive single-color screens.
  `REVIEW_STATIC` means the last six sampled images matched.
  `REVIEW_NO_EFFECT` means no sampled choice changed the image or internal
  RAM relative to idle. Menus and unsupported controllers can cause either.
* `HALT` means the emulated CPU jammed. Verify the cartridge before
  diagnosing the emulator. `PREDICTION_MISMATCH` signals a reproducibility
  problem. Errors, timeouts, halts and divergent or missing replays return
  a nonzero exit code. Review flags alone do not.
* Replay sends the recorded inputs from power-on. It compares frame,
  cycles, PC, image and RAM checksums and halt state at each segment
  group. `first_difference` is the zero-based index of the first differing
  group. Use the same CPU model and an executable supporting Bloodnes
  JSON commands. A difference needs independent verification on hardware,
  a trusted reference, or a diagnostic before labeling it a regression.

If you have input movies from an earlier version, use `--rerecord` to
measure a specific reference build with exactly those inputs. It writes
fresh expectations to a separate file without checking the old scores.
The second command tests the candidate against those expectations.

```sh
python3 tests/explore.py "$GAMES" --exe "$OLD_BINARY" --rerecord .cache/movies.jsonl --output .cache/reference.jsonl
python3 tests/explore.py "$GAMES" --replay .cache/reference.jsonl --output .cache/candidate.jsonl
```

For deeper testing, use game-specific progress checks, record successful
paths and fork new searches from checkpoints. Run fixed movies again
after changes. Rerunning the search can choose a different path.

## Check a cartridge library for changes

Run a fixed input sequence before and after changing the emulator. These
commands use two video checkpoints and record final RAM and PC. Each
report uses SHA-256 keys so it can stay independent of local filenames.

```sh
python3 tests/cartridges.py "$GAMES" --frames 1800 --start --require-all
python3 tests/cartridges.py "$GAMES" --frames 240 --start --output .cache/before.json
python3 tests/cartridges.py "$GAMES" --frames 240 --start --compare .cache/before.json \
  --output .cache/after.json --differences .cache/changes.json
```

The longer run requires every cartridge to reach frame 3,602. This catches
late startup halts even without a baseline. The changes file for the
shorter comparison contains only differing fields, each with a pair of
old and new values. The video values are lists of image checksums in
checkpoint order. An empty object means all reports matched. The default
comparison fails on lost runs, missing files and execution errors.
Add `--exact` to fail on any difference. Use that mode for performance
work. For timing changes, review the affected games and compare against
independent evidence before accepting a new baseline.

For changes that should preserve behavior, run a deeper comparison with
a saved executable from the same state schema.

```sh
python3 tests/states.py "$GAMES" --reference "$OLD_BINARY"
```

This compares complete serialized states after a movie from power-on,
after CPU stepping, and after transferring a checkpoint between builds
and replaying a second input sequence. Audio delivery buffers are excluded.

## Headless performance comparison

See the [performance experiments](docs/performance.md) for the 12-game
measurements, opcode pair profiles, and the tradeoffs between
superinstructions, lookahead and a native JIT. Run
`python3 tests/dispatch.py "$GAME_A" "$GAME_B"` to profile your own
cartridges after building.

`bin/bloodnes bench GAME.nes inputs.bin` runs one frame per pair of
controller bytes, produces desktop RGB and 48 kHz PCM without opening a
window, and reports a sampled video checksum and audio frame count.
Compare release builds with the same `bench` command. This checks
for matching benchmark reports, including the sampled image hash and
audio sample count. For audio regressions, add `--check-pcm` when
comparing Bloodnes builds from `86c4b56` onward. This also compares
a rolling checksum of every signed sample, in playback order. Leave it
off for timing runs and comparisons with external cores.

```sh
python3 tests/compare.py "$ZELDA" "$MEGAMAN" --reference "$OLD_BINARY" --trials 6
```

Add a pair to run the same two controller scripts on two more cartridges.
Add `--variant FILE` for each extra Bloodnes build. All Bloodnes reports
must agree. Use a multiple of the number of builds for `--trials` so
each binary runs first equally often.
The report gives the geometric mean of the per-game medians. The optional
JSON file contains the individual rates, checksums and aggregate results
in invocation order, without cartridge filenames.

```sh
python3 tests/compare.py "$ZELDA" "$MEGAMAN" --pair "$SMB3" "$MEGAMAN3" \
  --reference "$OLD_BINARY" --trials 5 --output .cache/speed.json
```

Use the optional [Libretro API](https://docs.libretro.com/development/cores/developing-cores/)
frontend to benchmark locally supplied cores. Provide the directory
containing `libretro.h` and a trusted native library for each core.
The harness links and runs native code. Use only libraries you trust.
It applies the default values registered with the Libretro v1 and v2
core options APIs. This matters for cores that rely on the frontend
to initialize their palette.

```sh
python3 tests/compare.py "$ZELDA" "$MEGAMAN" --include "$HEADERS" \
  --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM" --trials 4 --native-video
```

The `--native-video` flag disables NTSC filtering and overscan cropping
on the tested Mesen2, Nestopia and FCEUmm cores. It checks for 256×240
output on each run. Omit it to benchmark each core with its defaults.
You can combine `--reference` and `--core` in the same run.
The script extracts each private cartridge into a temporary directory.
It alternates execution order, checks frame counts and within-core
repeatability, and compares each script to an idle run for tests of at
least 600 frames. Process startup and teardown are timed. Different
renderers, sound mixers, power-on states and default options affect the
measurements. The script checks throughput, not identical game progress.

### Compare bot movies across cores

Replay a local JSONL movie set created by `tests/explore.py`. The
comparison uses the same controller bytes on every core. Supply one
or two trusted libraries as for the speed test.

```sh
uv run tests/differential.py "$GAMES" "$MOVIES" --include "$HEADERS" \
  --core "$NESTOPIA" --core "$FCEUMM" --output .cache/edges.jsonl
```

The first, middle and last segment boundaries are sampled. Each
256×240 screen becomes a map of horizontal and vertical color changes.
This ignores palette substitutions that preserve pixel equality.
For each external core the runner chooses the closest map within two
frames, reporting the offset and the number of differing edges divided
by the union. Set `--window 0` for strict frame alignment. Two solid
pictures are inconclusive. Accessory movies are listed separately.

For a closer look, use `--every-step` to check all segment boundaries or
`--scan 619 738` to check frames 619 through 738 inclusive. A scan can
cover up to 120 frames. Each selected movie must reach the last frame.
The runner keeps all original input, including the frames following the
scan, so that the comparison window still has the same inputs. Scan
reports are for diagnosis and are excluded from catalog scores.

With two references, `REVIEW` marks samples where their edge maps
match exactly and each differs from Bloodnes by over 15%. Investigate
input timing, startup state and board selection before drawing conclusions.
JSONL results contain cartridge hashes and measurements. Raw captures
are temporary. Run the metric checks with
`uv run --with numpy --with pillow tests/differential_checks.py`.
