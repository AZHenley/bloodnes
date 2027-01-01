# Reproducible emulator fuzzing

## Instruction and frame timing

`tests/timing_fuzz.py` builds a temporary copy of Bloodnes and generates
two small original 6502 programs per seed. The mixed program varies
rendering, interrupts, object and sample transfers, register reads, wait
loops and expansion sound on 13 mapper IDs. The interrupt program moves the
IRQ line next to taken branches, `$4015` reads and sample fetches. It runs
on every board in `tests/protocol.py` except mapper 96, and every cartridge
counter takes part. The runner also lines up the frame IRQ with a sample
fetch and shortens the 375 second NES-EVENT timer, because short programs
rarely reach either. A failing cartridge may therefore pass when you run it
alone. Mapper 96 latches a CHR bank from nametable addresses. Ordinary clocks
skip those of sprite fetches, so its latch differs from the per-dot reference.

The test runs each program with both normal frame execution and a reference
path that steps instructions and clocks the hardware individually. It checks
the complete serialized machine state, audio samples and intermediate
boundaries. It also restores the first frame into a freshly initialized
machine to expose derived state that was never serialized.

```sh
python3 tests/timing_fuzz.py --cases 10000 --frames 5 --jobs 6
python3 tests/timing_fuzz.py --seed 100000 --cases 1000 --frames 65 --jobs 5
python3 tests/timing_fuzz.py --seed 50000 --cases 2048 --frames 6 --jobs 3 --pal
python3 tests/timing_fuzz.py --seed 200000 --cases 1024 --frames 8 --jobs 3
python3 tests/timing_fuzz.py --seed 201024 --cases 1024 --frames 8 --jobs 3 --pal
```

The first three campaigns compared 127,288 frames from 13,048 programs
across 13 mapper IDs. The final two campaigns added 16,384 frame checks
on the release sources, for 143,672 comparisons across 15,096 programs.
All passed. An isolated negative control changed a pulse divider.
Seed zero detected a state and PCM difference on the first frame. Both
execution paths share device logic and instruction semantics, so they can
agree on a hardware error. Repeat a failing seed with `--cases 1`, retaining
the original frame count and region.

Those counts predate the interrupt programs. A seed still generates the same
mixed program. These four runs compared 329,728 frames from 34,816 programs,
half of each kind. All passed.

```sh
python3 tests/timing_fuzz.py --seed 230000 --cases 8192 --frames 6 --jobs 5
python3 tests/timing_fuzz.py --seed 240000 --cases 8192 --frames 6 --jobs 5 --pal
python3 tests/timing_fuzz.py --seed 250000 --cases 512 --frames 65 --jobs 5
python3 tests/timing_fuzz.py --seed 251000 --cases 512 --frames 65 --jobs 5 --pal
```

The interrupt programs cover two planned spans that outlived a change of the
IRQ line. A taken branch put back an older sample, and a `$4015` read stalled
by a sample fetch left the span running. Before those fixes the first 1,024
seeds failed 53 interrupt programs on NTSC and 21 on PAL, at six frames each.
No mixed program failed.

## Gameplay, snapshots and rewind

`tests/play_fuzz.py` uses local games selected by a [catalog report](compatibility.md).
Each archive, region and mapper gets its own random sequence. Shuffling
the library or changing thread counts preserves that sequence. The test
starts and stops within frames, hot-swaps controllers, previews PCM, and
checks predictions with different preceding branches. It compares runs
with different input batching and verifies byte-for-byte state after a
rewind through a circular history buffer and after importing a mid-frame
snapshot. The frame count reports the original path once.

```sh
python3 tests/play_fuzz.py "$GAMES" --cases "$D/base.json" --seed 65536 \
  --rounds 32 --dpad --output "$D/dpad.jsonl"
python3 tests/play_fuzz_test.py
```

The December 31 physical D-pad run passed 20,512 trials over 641
cartridge configurations. The test can still switch between devices on
successive frames. It measures emulator consistency. It does not try to complete a game.

Omit `--dpad` to exercise every button mask, including simultaneous opposite
directions. Keep the returned case key, base seed, executable, Python
version and CPU options. A failed command exits nonzero and leaves a JSONL
record. Use the following to reduce a raw-input halt. The reducer deletes
chunks of commands, then individual actions and button bits. It verifies
the remaining sequence from power-on. It can find a different halt and
does not guarantee the shortest possible input.

```sh
python3 tests/play_fuzz.py "$GAMES" --cases "$D/base.json" --seed 65536 \
  --rounds 32 --case "$CASE" --reduce --output "$D/repro.jsonl"
```

## Championship Pool

Seed 65536 reproduced a CPU halt in the US game when raw inputs were
allowed. This shorter reproducer requires no reset, save state or accessory.
It holds Left and Right on one controller, then the other.

```json
{"op":"run","moves":[[8,0,0],[8,192,0],[1,0,192],[183,0,0]]}
```

Bloodnes halted on frame 19. With opposing directions explicitly enabled,
Mesen 2 and FCEUmm also stopped changing sampled CPU RAM from frame 70
through 200. We did not observe their CPU halt flags. Replacing the two
192 masks with 64 let Bloodnes reach frame 200 and both references kept
updating RAM. Desktop input now cancels each opposed axis independently.
The low-level interface preserves all 256 values for debugging and replay.

## Focus on one cartridge board

The optional `--mapper` flag fixes the board while retaining seed-based program
generation. It accepts every board listed above. The original mixed-board seed
schedule stays unchanged. For G-101
even seeds select normal wiring and odd seeds select the Major League variant.
Both boards run from a fixed final program bank, with independent data in
switchable banks. The generated code includes writes to bank registers during
rendering and DMA activity.

```sh
python3 tests/timing_fuzz.py --mapper 32 --cases 512 --seed 212000 --frames 10
python3 tests/timing_fuzz.py --mapper 75 --cases 512 --seed 212000 --frames 10
```

Both runs passed on December 31, adding 10,240 frame comparisons and 1,024
restores into newly initialized machines. To replay a single failure, use
its seed, the same mapper and frame count, and `--cases 1`.
Programs for `--mapper 69` write random Sunsoft 5B sound registers.

The four newly identified NES files also ran through the gameplay fuzzer.
Use a report containing only their six replayed cases to reproduce the counts.
Seed 81037 with `--dpad` and seed 81047 with unrestricted inputs each ran
384 rounds per configuration. All 4,608 rounds passed across 62,516 frames.
