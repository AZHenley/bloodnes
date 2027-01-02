# Super Mario Bros. timing checks

Build with `./dev build` and point the runner at a directory containing
the NTSC World cartridge, either loose or in a single-game ZIP. The
runner selects by cartridge SHA-256. It never downloads a game. The first
command downloads missing controller recordings and verifies their hashes.
Omit `--fetch` to run offline.

```sh
python3 tests/speedrun.py "$GAMES" --fetch
uv run tests/speedrun.py "$GAMES" --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA"
```

The second command adds Libretro comparisons. Use trusted local libraries
and the directory containing libretro.h. Each core starts from power-on.
The comparison checks every horizontal and vertical color boundary at
the same frame number. A solid picture is inconclusive and fails the
check. Color values, sound and display latency need separate tests.

## Standard D-pad

| Experiment | Expected result | Frames compared per core |
| --- | --- | ---: |
| World 1-1, first enemy | Jump on 437–443 to stomp, 444–451 to clear, 452–458 to die | 22 × 91 |
| World 1-1, flagpole glitch | Left+A on 1,297 succeeds and either neighbor misses | 3 × 111 |

The first experiment starts from one snapshot, predicts all 22 outcomes,
checks that prediction left the state intact and executes each branch.
The second adapts HappyLee's [tool-assisted warp route](https://tasvideos.org/1715M).
Two accelerations use Right+B and short Left taps to reach the required
position without opposing directions. A one-frame Left+A input replaces
the button mask at the selected frame. Only the middle case enters 1-2
on frame 1,943. All 2,335 edge maps matched each of Mesen2 and Nestopia
with zero frames of tolerance. These are scripted controller tests.

## Tool-assisted routes

The [warp route](https://tasvideos.org/1715M) and HappyLee and Mars608's
[warpless route](https://tasvideos.org/3728M) exercise 24 intermediate
states. Checks cover both warps, the World 8-2 and 5-1 flag finishes,
the 6-2 vine teleport, and both approaches to the final axe. Each check
includes coordinates, game state and a picture checksum. On the warp
route, moving the two-frame A press from frame 16,163 to either neighbor
makes Mario miss the 8-4 wall jump and fall below the pipe. Directions
remain unchanged in that experiment.

Frame numbers count completed Bloodnes frames after the existing one
neutral frame adjustment for each FM2 file. The raw routes include
opposing directions. They run through the agent and finish at the reviewed
rescue screens after 18,317 and 67,566 frames, including neutral tails.

The third test uses the [front-loader replay archive](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48)
and consumes one pair of controller samples per latch from power-on.
The [maximum score run](https://www.youtube.com/watch?v=ONA-rQgxt58)
by HappyLee, DaSmileKat, Kzwbz, Asumeh and Kosmic reaches the rescue
screen with a wrapped score of 000000 and 92 coins. Bloodnes consumes
poll 68,465 on frame 68,498. The archive reports hardware replay.
The last CPU cycle, RAM and image hashes in the test are local regression
values. We have no per-cycle hardware trace for these runs.

Passing these cases establishes repeatable outcomes on this cartridge.
Leaderboard eligibility is a separate decision for each community.

## Desktop race mode

```sh
bin/bloodnes race "$ROM"
python3 tools/race.py "$ROM" --output .cache/attempt.bin
python3 tools/race.py "$ROM" --dummy --frames 300
```

Race mode lights up both players' buttons below the picture after
cancelling opposing directions. It accepts the ordinary keyboard and
gamepad bindings, mute, fullscreen and quit. It leaves pause to the game
and disables rewind, frame advance, fast-forward, save states and
accessory switching. The direct command uses the same battery saves as
ordinary play. It prints the final frame count and checksums on exit.

The Python recorder starts with fresh battery RAM and leaves existing
saves untouched. Escape ends the attempt. The recorder immediately
runs the same input headlessly, compares the final cycle count, PC,
RAM and picture checksums and checks for a CPU halt. On success it
writes the two controller bytes per frame to a new file. A path that it
can't create is refused before the race starts. Use the same
cartridge, region and startup settings when playing it back with `run`.
This checks the final state and cannot authenticate a competitive run.

The dummy benchmark compares normal play and race mode with software
rendering. It uses the same timing instrumentation as the recorder.
`BLOODNES_TIMING=1` enables a line on stderr for each presentation.
After `bloodnes-timing` the fields are the SDL sample start, time before
presentation, time after presentation, scheduled sample time, frame
period (all in nanoseconds), packed controller mask (P1 low byte),
fast-forward flag and presentation success. Instrumentation is off by
default. Synchronous logging adds work after the timestamp.

Frame deadlines accumulate fractional nanoseconds and follow the
[NTSC short frame](https://www.nesdev.org/wiki/PPU_frame_timing)
when rendering actually skipped a dot. A deadline miss means SDL
returned after the next sample was due. Controller transport, waiting
for the next sample, game logic that defers a response, display buffering
and panel scanout all affect real input latency. The sample-to-present
numbers alone cannot measure button-to-photon time.

## Virtual gamepads

After building and fetching the controller inputs, disconnect physical
gamepads for this test. It builds a temporary player with two virtual
SDL gamepads, injects shortcut attempts and compares the resulting mask
on every frame. The installed player stays unchanged.

```sh
python3 tests/desktop.py
python3 tests/desktop.py --roms "$GAMES"
```

The synthetic cartridge reads both ports for all 256 masks on each
controller in NTSC and PAL. The optional Mario case sends the standard
pad flagpole route through SDL for 1,943 frames. A local dummy run
reached 1-2 and matched a headless replay with no missed deadlines.
Median sample to SDL presentation return was 0.48 ms and the 95th
percentile was 1.91 ms on this run. Host load and the video driver
can change these measurements.

## CPU memory at frame boundaries

Add `--ram` to the two-core command to read the full 2 KiB of CPU
RAM after every frame from power-on on the 25 standard-pad paths.
The runner requires the nine watched bytes to agree, covering world,
level, horizontal position, vertical position, routine, motion, game
mode and one score digit. It counts **all** other differences and prints
the first one. Use `--strict-ram` to fail on any difference anywhere.

| Core | Full RAM identical | Byte differences | Watched differences |
| --- | ---: | ---: | ---: |
| Nestopia | 16,829 / 16,829 | 0 | 0 |
| Mesen2 | 16,804 / 16,829 | 28 | 0 |

Each jump case runs 500 frames. Each flagpole case runs 1,943. The
counts include repeated prefixes. The Mesen2 differences were confined
to $022C in all 25 cases and $0230 in the three flagpole cases, one
frame after pressing Start. Both references and Bloodnes agreed again
at the next frame boundary. The strict check therefore fails on Mesen2.

As a separate diagnostic, we stepped Bloodnes instruction by instruction
with the pad released after the first Start frame. The full Mesen2 RAM
sample for frame 42 on the flagpole approach occurred in Bloodnes on
scanline 239, dot 153, after $0234 changed. The jump case sample at
frame 152 occurred on scanline 240, dot 34, after $0230 changed.
Bloodnes normally returns at vblank on line 241. This is consistent with
a difference in sampling time. The original comparison keeps both
disagreements and makes no timing adjustment.

## Super Mario Bros. 3 polling

```sh
python3 tests/smb3_polls.py "$GAMES" --fetch
```

This experiment compares the [front-loader archive's](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48)
frame-based BK2 and poll-based R08 warp recordings. It checks both
input hashes and starts with striped CPU RAM. The game can sample the
controllers several times per frame. A DMC sample fetch can cause an
extra shift, changing whether the game retries its read.

| Second port | Polls captured from BK2 | First difference from R08 | Local capture reaches rescue | Archive reaches same endpoint |
| --- | ---: | ---: | --- | --- |
| Standard pad | 145,774 | 1,217 | Yes | No |
| Disconnected | 145,101 | 1,729 | Yes | No |

The R08 contains 145,056 polls. After collapsing consecutive repeats,
all three traces contain the same sequence of button combinations.
Both local recordings reached the expected RAM and picture hashes on
frame 38,123, including 600 neutral frames. The original R08 still
desynchronizes. Add `--require-archive` to make this a failing check.
Keep controller topology, clock phase, cartridge revision and the replay
device's handling of repeated reads in mind when comparing hardware.

After caching both recordings with the previous command, run the
startup experiment with the same cartridge and compiler as the player.

```sh
python3 tests/smb3_phase.py "$GAMES" --jobs 8
```

The experiment builds a temporary recorder with port two disconnected.
It varies the initial countdown of the audio sample channel (DMC) from
1 to 428 and the bits remaining from 1 to 8. It stops each trial at the
first mismatching block of polls. None of the 3,424 combinations produced
the archived stream. Eight matched through poll 6,909 and differed at
6,910. This narrows the search under the current DMA model. It does
not exhaust possible hardware startup states or prove that each tested
combination occurs on a console.

A 2A03 [leaves reset outside that range](hardware.md#cpu-and-power-on-settings),
1,012 cycles before the timer's first output clock, and so does Bloodnes.
Both headers name the first cartridge revision. On that cartridge, with
`BLOODNES_POWER_DOT=26` and `BLOODNES_POWER_ODD=1`, the BK2 gives the
R08's first 131,320 polls except for 12 extra or missing polls in three
places. The R08 itself then plays from World 1 to World 8.

Use `--dot N` to advance the picture clock by 0 through 5 dots at
startup in the temporary build. Across all six offsets and 3,424 DMC
states per offset, none of the 20,544 generated streams exactly matched
the R08. The best prefix length for each offset was 6,909, 2,158, 0,
2,474, 9,644 and 17,784 polls respectively. A different startup can move
the first button press relative to the first latch. The sweep preserves
the same frame-based input throughout. It compares streams and does not
replay the R08 to completion under every possible alignment.

The [ten-game suite](top-ten.md) adds a comparison of the BK2 with
the original 3922M publication, a trace of every world and area change,
and a check of the final lives counter. Both headers name an earlier
cartridge revision than the one used here.
