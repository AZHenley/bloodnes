# Bloodnes validation and handoff

See the latest validation scope below. Continue on main with small,
tested commits. Keep cartridge images, private paths, saves and captures
out of Git. Build the hardware independently from references and tests.

## Repeat the checks

Use Blood 0.0.25, SDL3, pkg-config and Python 3.9+. The optional MCP
integration test uses uv and its own pinned Python SDK environment.
The dev wrapper also checks .blood/toolchain for a local compiler.

```sh
git status -sb
./dev check && ./dev lint && ./dev build && ./dev test
tests/cpu.sh
python3 tests/protocol.py
uv run tests/mcp_stdio.py
python3 tests/diagnostics.py
BLOODNES_LXA=FF python3 tests/diagnostics.py
python3 tests/diagnostics.py --extended
BLOODNES_LXA=FF python3 tests/diagnostics.py --extended
```

The default and extended runs exit nonzero for known failures. The
diagnostic runner downloads missing pinned tests with checksum validation.
Set `BLOODNES_ROMS` to an external NES library containing Diagnostics
and CATALOG.tsv. Without an override, it looks for a populated
`~/Dropbox/ROMs/NES/Diagnostics` and falls back to .cache/library.

## Latest validation scope

Release build `f27691d` passed the following replay and device tests.
Run them with local copies of the named standalone games.

```sh
python3 tools/state_codec.py --check
python3 tests/states.py "$GAMES"
python3 tests/explore_checks.py
python3 tests/lightgun.py "$DUCK_HUNT"
python3 tests/power_pad.py "$ATHLETIC_WORLD" "$DANCE_AEROBICS" "$TRACK_MEET"
```

All 706 cartridges matched after migration to a second process and replay,
including the halted cartridge. State tests cover three previous BNS2 layouts,
including the one before the sprite shifts and mask latch were saved.
New trailing fields start at zero on import. BNS1 files must be recreated.
A Zapper agent completed Game A round one with 10 hits, testing each aimed shot against an off-screen
control. Three Power Pad games responded to sensor sequences, confirmed
by comparing against idle branches and inspecting the resulting screens.
Native tests exhaust the 4,096 sensor combinations. Mapper 47 currently
has synthetic coverage only. The available two-game archive contains
half the payload size of the [documented board](https://nesdir.github.io/407D6FFD_USA.html)
and declares mapper 4. Do not override it without a verified dump.

The first bot pass explored 618 games, flagged 87 and found one CPU halt.
The longer review pass cleared 76 flags. One of the 11 remaining cases had
scrambled graphics. Both chip checksums matched [a CNROM cartridge](https://nesdir.github.io/02CC3973_USA.html).
Replaying the same 1500 frames after correcting copier header detection
reached a clear gameplay screen. Replaying all 706 initial movies on
`46181a8` produced 704 matches, the same halt and just this expected
change. The short exploration runs cannot establish game completion.

Use the agent's `--device`, `--start-taps` and `--warmup` options to investigate
flagged movies. The last 11 flagged games were retested with extra inputs.
All five light gun and mat games produced responsive, changing screens.
Longer warmup helped a two-pad bot reach the basketball court. One sports
game still needed manual menu choices and a two-game archive halted on
frame 170 when both players pressed Start. The same input also halted
on the previous build. This is a different case from the single halt
in the fixed 482-frame smoke test. Preserve the two failures separately.

Replaying on the older `98a2b16` build produced two timing differences
associated with cancelled DMC reads and delayed reloads. Verify against
hardware before drawing conclusions about those games.

## Test results

| Test | Result |
| --- | --- |
| Native tests | 59 passed, zero lint findings |
| [NES6502 vectors](https://github.com/SingleStepTests/65x02/tree/main/nes6502) | 2,560,000 passed with the default CPU model |
| [nestest](https://github.com/christopherpow/nes-test-roms/tree/master/other) | 8,991 instruction boundaries matched |
| Native agent | 256 pad masks, branching, restores, breakpoints, 23 mapper IDs |
| MCP | 15 tools exercised by two concurrent isolated clients |
| Core diagnostic ROMs | 53/54 default, 54/54 with FF |
| Extended ROMs including core | 153 passed, 7 failed, 6 unscored with default settings |
| Extended with FF | 158 passed, 2 failed, 6 unscored |
| [AccuracyCoin](https://github.com/100thCoin/AccuracyCoin) | 144/147 in both modes, up from 133/147 at the prior handoff |

The CPU driver supplies trace read values and checks final registers,
access order, read/write addresses and write values. The independent
nestest comparison includes opcode, registers, PC, cycles and PPU position.
The extended runner reports AccuracyCoin separately and saves the result
screen in `.cache/accuracy.png`. Suites overlap, so avoid combining counts.

The unstable opcode $AB uses mask EE by default to match the individual
CPU vectors. FF resolves five ROM failures in instruction suites. Both
settings retain failures for power-up palette RAM and the legacy 6-MMC6
IRQ test. Two DMA read tests show checksums without an explicit verdict
and four older DMC probes have no automated result yet. The score runner
now reads additional screen verdicts, which surfaced one more failing
CPU suite. The two revision-specific MMC3 tests use temporary NES 2.0
4.4 headers for [NEC MMC3](https://www.nesdev.org/wiki/Submapper).
[MMC6](https://www.nesdev.org/wiki/MMC6) uses 4.1 and its own RAM rules.

## External catalog and private benchmarks

The local catalog has 544 distinct diagnostic cartridges. The separate
library runner checks the 376 outside the pinned Diagnostics folder.
It only runs listed files after verifying their checksums. Use the
same frame budgets for comparisons. A retry starts again at power-on.

```sh
python3 tests/library.py --retry-frames 3600 --output .cache/current.json
python3 tests/library.py --retry-frames 3600 --compare .cache/current.json --output .cache/next.json
python3 tests/cartridges.py "$GAMES" --frames 240 --start --output .cache/games.json
python3 tests/cartridges.py "$GAMES" --frames 240 --start --compare .cache/games.json --exact
python3 tests/gameplay.py "$ZELDA" "$MEGAMAN" .cache/gameplay
python3 tests/bench.py "$ZELDA" "$MEGAMAN" --reference "$OLD_BINARY"
```

The split AccuracyCoin build returned 140 passes and 3 failures,
gaining seven passes with none lost. Both versions of the suite still
fail the $2007 stress test, ALE + Read, and Hybrid Addresses. These
exercise PPU address and data bus timing during rendering. The separate
aggregate ROM has a different test count.
Other diagnostics returned 34 zero result codes, 1 failure, 173 run-only
and 25 rejected headers. Audio probes still require listening checks.
The private smoke test applies 240 neutral frames, 2 Start frames and
240 neutral frames. 705 of 706 archives completed, one halted and none
were rejected. This only measures execution. Both scripted gameplay checks
also reached playable scenes, verified visually. Physical controllers and
speaker output remain unverified. The SDL loop was tested with dummy drivers.

The earlier 482-frame check of `634b78d` against `7fe5893` matched all
706 final PCs, RAM checksums and execution statuses. Six games differed
in video checksums. Micro Machines lost a stray horizontal line. Rolling
Thunder lost visible sprite pixels on the title and menu screens, while
a later gameplay sample matched. Keep this open for a hardware comparison.
Three other titles changed by a single row at one checkpoint. A fourth
showed a vertical shift in the copyright text. Use `--differences` with
`tests/cartridges.py --compare` to isolate the affected hashes and fields.

### Batch rendering validation

The frame runner postpones visible pixels until a CPU access or a scanline
boundary requires them. Whole tiles with stable mapping use one fetch
sequence per eight pixels. Partial tiles and left clipping use individual
dots. MMC3 A12 transitions still run at their original interrupt polling
phase. Instruction stepping and MMC2, MMC4 and MMC5 use the original
visible-dot path. No pending pixels survive a frame call.

Against `a305b63`, all 706 cartridge reports matched exactly at 240 and
482 frames, including the existing halt. All 706 also matched serialized
states after 242 requested frames, 173 CPU steps and a checkpoint
transfer with a second input sequence. The catalog of 376 additional
diagnostics produced identical JSON. The image differences described
above predate these changes.

Using `--rerecord` on the reference build and `--replay` on this build
preserved all 11,863 input checkpoints in 706 initial and 87 longer
movies. The two runs covered the same 439,295 emulated frames each.
One initial movie still halted. The bot checks compare CPU position,
cycle count, halt state and image and RAM checksums at segment boundaries.
They cannot establish hardware accuracy or full-game compatibility.

```sh
python3 tests/states.py "$GAMES" --reference "$OLD_BINARY"
python3 tests/compare.py "$ZELDA" "$MEGAMAN" --reference "$OLD_BINARY" --trials 6
```

### Release throughput

Apple M5 Max, five alternating timed trials per build and script after
warm-up. Each run includes process startup, ZIP loading, 1,500 scripted
frames and one PNG write. Headless mode clocks the APU with no PCM output.

| Script | a305b63 median fps | f27691d median fps | Change |
| --- | ---: | ---: | ---: |
| Zelda | 1,463.3 | 2,556.1 | +74.7% |
| Mega Man | 1,358.0 | 2,372.5 | +74.7% |

Both scripts produced identical final video and RAM checksums, CPU cycles
and PCs on both builds.

### Headless video and audio benchmark

`tests/compare.py` ran five rotating trials on the same Mac, with a
120-frame warmup followed by 1,500-frame scripts. Each process loaded
the same unpacked cartridge and controller sequence, generated 256×240
video and PCM, and exited. Bloodnes generates mono samples. The Libretro
frontend counts stereo sample frames. Timings include process startup.
The host discards the output after sampling video and counting audio frames.
Each core gave repeatable results and a different video checksum with
neutral input. See the README for the command.

| Build | Zelda median fps | Mega Man median fps |
| --- | ---: | ---: |
| Bloodnes a305b63 | 1,410.6 | 1,307.9 |
| Bloodnes f27691d | 2,356.3 | 2,244.4 |
| Mesen 0.9.9 Libretro | 1,307.7 | 1,081.1 |
| Nestopia 2.0.0 f7f5868 Libretro | 5,009.0 | 4,595.5 |
| FCEUmm SVN dac51b8 Libretro | 17,283.4 | 20,354.7 |

Bloodnes improved 67.0% and 71.6% respectively. The sampled video
hash and the number of audio samples matched between builds on each
script. These checks do not establish audio waveform equality.

The comparison used native arm64 cores from the
[Libretro build server](https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/).
Mesen 2 was outside this test. Default core settings, startup states,
audio processing and rendering vary. Identical inputs can lead to
different scenes. These measurements cover two workloads and cannot
establish an overall speed or accuracy ranking.

## Next experiments

1. Trace PPU address latching across PPUDATA reads during rendering.
   Check Rolling Thunder against hardware before changing OAM behavior. Keep
   the three-dot scheduler differential test and pixel-plane test intact.
2. Verify [DMC abort timing](https://www.nesdev.org/wiki/DMA) against
   CPU revisions and score remaining DMC probes. Preserve the separate DMA and CPU
   bus latches and the overlapping sprite/sample transfers.
3. Improve [MMC5](https://www.nesdev.org/wiki/MMC5) scanline detection,
   split mode, RAM size selection and expansion audio. Check
   [RAMBO-1](https://www.nesdev.org/wiki/RAMBO-1) IRQ latency against
   hardware. The current timer is an approximation.
4. Profile the APU dividers inside `finish`. In four-second samples
   of repeated Zelda and Mega Man scripts, `finish` accounted for roughly
   26% and 27% of samples after batching. That includes CPU cycle,
   controller and mapper work as well as audio. Verify exact PCM and
   DMC timing before changing how frequently the APU runs. Use --exact on
   private smoke tests for speed-only changes. Check renderer and audio
   output on a real desktop before making broader compatibility claims.
