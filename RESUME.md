# Bloodnes validation log

[Guides](docs/README.md) · [Compatibility](docs/compatibility.md) · [Playthroughs](docs/top-ten.md) · [Game endings](#reviewed-game-endings) · [Run the checks](docs/testing.md)

This log records individual experiments and the work that remains. Earlier
entries describe the builds, cartridge sets and test limits at the time of
each run. Use the linked reports for current coverage and reproduction steps.

## PAL timing and cartridge checks on January 1, 2027

The PAL scheduler now uses the 2A07 audio deadlines and batches pixels
up to the next rendering boundary. Every fifth CPU clock still delivers
its fourth video dot after interrupt sampling. The reference path agreed
for 4,608 PAL and 2,048 NTSC programs over 60,416 frames. Reproduce with
[the timing fuzzer](docs/fuzzing.md) using seeds 0 and 226000 for PAL
(512 × 6 and 4096 × 10) and seed 226000 for NTSC (2048 × 8).

Across the 22 [regional gameplay](docs/pal-play.md) PAL cartridges,
4fa9e6a and ea3f87e averaged 741 and 2,745 FPS. These are geometric
means of three-run medians using 900 frames per run, alternating build
order. The benchmark took the first two pad bytes from the first case
per payload and padded with neutral input. All sampled video and full
PCM hashes agreed. Background playthrough workers were active throughout.
This comparison measures local throughput under load.

The [MMC5 split tests](docs/hardware.md) check both sides of the screen,
the first two prefetched tiles, vertical wrap, attributes and state
restoration. Eight local MMC5 cartridges retained their video and PCM
hashes across 1,250 frames each after the split change. These short runs
do not reach the Bandit Kings ending. The native suite passed 170 tests,
15 MMC5 RAM reports, the 42-board agent and replay checks, and all
25 PAL and four NTSC regional gameplay checks.

## Full-length recording campaign on December 31, 2026

See the [playthrough tracker](docs/playthroughs.md) for commands, current
totals and individual findings. All 369 selected recordings reproduced
13,243 checkpoints over 21,550,990 frames. The [independent comparison](docs/route-comparisons.csv)
covers 132 of them. Run `python3 tests/playthrough_report.py` for counts
by game. Keep unsuccessful routes in the suite and run
`tests/playthroughs.py` with `--require-goals` to check recorded outcomes.

For breadth, start with the [US checklist](docs/playthrough-coverage.csv).
373 available US titles still need input routes and 29 have no matching
local image. For depth, prioritize first divergences in the comparison
log and the Treasure Master halt. Include startup settings and observe
the lead-up to the last input as well as the neutral tail. Count a
different recording for the same game as extra depth only.

## Ten best-selling games and MMC5 on December 31, 2026

Use [the playthrough report](docs/top-ten.md) for the commands,
source records, startup assumptions, missing cartridge revisions and
per-frame comparison results. The native `sample` operation records up
to 128 watched bytes after each frame. Python exposes `nes.sample`
and the MCP tool returns a row per frame. The new tool passed the
two-client suite with all 17 tools.

The 34d6421 player passed 154 native tests and all 33 reviewed endings.
The [MMC5 detector](docs/compatibility.md#mmc5-interrupts) changes two
prior extended signatures. Keep the pre-change comparison and the new
`.cache/top10/catalog.json` separate. The new report has no references.
For the next new build, use it with `--soak --compare` for signatures.
The independent MMC5 results are in `.cache/top10/m5-*.jsonl`.
The physical timing checks for this change remain open.

Start further timing work at Zelda 4715M frame 28,126 and 4767M frame
40,295. Link's Y position differs from FCEUmm at both. The new
`tests/record_trace.py` catches transient differences that slipped
between the earlier 120-frame samples. The [SMB3 sweep](docs/speedrunning.md#super-mario-bros-3-polling)
now covers 20,544 starts. Repeat with a matching PRG0 before drawing
conclusions about the DMC model. Keep the six games with unresolved
recordings separate from reviewed endpoints.

## Controller polling on December 31, 2026

Production source e315586 adds `latches` and disconnected port two.
The [SMB3 comparison](docs/speedrunning.md#super-mario-bros-3-polling)
checks the archive and two newly captured streams. Only the two local
streams reproduce the BK2 ending. Keep the R08 discrepancy visible.
The Python client, native API and MCP all support unplugging port two
per segment. Movie capture is transient and the state schema is unchanged.

The build passed 150 native tests, the replay and protocol tests,
19 Python tests, two isolated MCP clients, 147 AccuracyCoin checks,
and save-state comparison against the previous binary for all 729 files.
All 30 reviewed endings and the desktop race tests passed again.
Fresh two-core captures and 665 extended replays reproduced every
previous case, including 462 missing entries in the full catalog.
All nine review cases and 27 static cases reproduced the earlier
follow-up results. Use `.cache/race-suite/current/results.json` with
`--compare` and `--soak`. The same folder holds `checklist.csv`,
`followup.json`, the movies and reference results.

The isolated SMB3 experiment exhausted 3,424 initial DMC counter
combinations with port two unplugged. Eight first differ from R08 at
poll 6,910. Trace controller retries and DMA events on those paths.
The [Demon Sword experiment](docs/compatibility.md#demon-sword-timing-experiment)
isolates a vblank race at $DC85 on entry to frame 192. Compare against
a hardware trace before changing the default alignment. Both probes use
temporary builds and require the normal build prerequisites.

## Race mode and expanded NES coverage on December 31, 2026

The player was built from 3b26cc0. The [race checks](docs/speedrunning.md)
cover two virtual controllers, verified headless recording, 25 standard
pad paths and three complete tool-assisted Mario routes. The 25 paths
matched 2,335 picture edge maps against each of Mesen2 and Nestopia.
Nestopia matched all 16,829 CPU RAM samples. The two Mesen2 addresses
that differed just after Start are documented in the race checks.

The same player passed 149 native tests, 42 protocol fixtures, 729
save-state migrations, 816 input movies, 30 reviewed endings, 136
synthetic boards and 3,990 gameplay fuzz rounds. The [licensed
benchmark](docs/compatibility.md) reached 665 NES cases including
640 of 675 US retail labels. See [remaining games](docs/cartridge-search.md).
Demon Sword matched just one checkpoint in the extended comparison.
Investigate its first divergence before attributing this to the core.

Local results live under `.cache/race-suite/`. Use `stable/results.json`
with `--compare --soak`, `stable/checklist.csv` and `stable/followup.json`.
Keep `stable/wheel.jsonl` with the six primary reference reports. The
older of two archives of the same Wheel of Fortune Family Edition
cartridge preserves the original input movie for regression testing.
The 729 short inputs are in `movies.jsonl`, with 87 longer recordings in
`.cache/fuzz/release/new-long.jsonl`. Repeat the physical D-pad fuzz
run with `--seed 17153728 --rounds 6 --dpad` against `base.json`.

## Regional cartridges and Famicom boards on December 31, 2026

The previous production source was 5140d20. The optimized binary passed 147
native tests, 42 protocol and save-state fixtures, 710 file migrations,
136 synthetic NES board geometries and 797 input movies. The new Irem
G-101 and VRC1 hardware paths passed three original 6502 diagnostics and
1,024 timing programs. All 12 associated Famicom cases still lack local
game data. Major League wiring needs hardware confirmation.

Use `.cache/four/extended-final.json` with `--compare --soak` on NES and
`current-jp.json` for Famicom. The previous binary's two-core benchmark
is `results.json` with `coverage.csv` and `followup.json`. Every NES
startup, input and extended replay result agreed on the new build.
Refresh the reference runs when changing binaries. Use `all-short.jsonl`
and `.cache/fuzz/release/new-long.jsonl` for the movie checks.

The latest run replayed 647 of 1,127 NES cases and 26 of 922 Famicom
cases. Baseball, Popeye Rev A and the two multicarts account for the
six new NES cases. There are 53 outstanding US retail labels. See
[cartridge search](docs/cartridge-search.md) and `.cache/four/remaining.csv`.
[Regional gameplay tests](docs/pal-play.md) now cover all selections on
both multicarts. Investigate the PAL Popeye opponent direction at frame
679 of its extended path and the PAL World Cup kickoff around frame 1150.
Use `--scan` for a consecutive frame range. Keep these results separate
from primary scoring.

## Fuzzing and regional coverage on December 31, 2026

The earlier optimized binary was built from the production sources in
b3af38a. Use [the catalog report](docs/compatibility.md) and
[fuzzing instructions](docs/fuzzing.md). Local outputs are under
`.cache/fuzz/release/`. Use `native/results.json` with `--compare --soak`,
`native/coverage.csv` for the per-case scores and `native/followup.json` for
independent checks on flagged or static games. The baseline inputs are
`new-short.jsonl` and `new-long.jsonl`. Both replayed exactly. The two
short recordings that changed after the Japanese wiring corrections were
Tag Team Pro-Wrestling and Terra Cresta. Mesen 2 matched both changed frames.

Of 1,127 licensed NES cases, 641 completed extended replay and comparison.
The missing 486 cases cover 484 distinct payloads. Use `missing.csv` for
the list of 58 untested US labels, followed by other revisions and markets.
`boards.json` maps the synthetic checks to the missing releases. Japan has
a separate `japan.json` and `japan.csv` with 26 tested Famicom configurations,
19 sharing a payload with NES. All 20 PAL gameplay checks passed. See
`pal-play.log`, `pal-review/` and [the input goals](docs/pal-play.md).

The raw-input Championship Pool halt reproduces with seed 65536.
`.cache/fuzz/repro.jsonl` includes the reduced commands. Use `--dpad` for
desktop-style controls. The first 32-round D-pad campaign passed 641
cases. Its log is `.cache/fuzz/dpad.log`. The final build passed a fresh
four-round run, both timing fuzz runs in `fresh.log`, 144 native tests,
all 706 save-state migrations and 29 reviewed endpoints.

The remaining gaps include the absent game revisions, hardware traces
for input and startup alignment, the special boards discussed in the
report and untested gameplay beyond the reviewed paths. Do not count
shared chips or diagnostic cartridges as games.

## Earlier licensed NES coverage on December 31, 2026

The previous run covered 638 of 1,127 cases.
Use `.cache/hill/native/results.json` with `--compare --soak` and all six
reference files listed in the report. Filter `.cache/hill/native/coverage.csv` for missing cases. The current input sets are
`.cache/hill/new-short.jsonl` and `.cache/hill/new-long.jsonl`.
Use `.cache/hill/native/followup.json` for the separate review and static
checks. Earlier runs in `.cache/hill/` captured reference overlays. The
strict catalog run repeated byte for byte and failed for 489 missing
cases. The later extended run completed all 638 locally available cases.
The remaining 88 unmatched files received no catalog credit.

The combined build passed 139 native tests, 40 synthetic board fixtures,
35 Mapperel and nine VRC checks, 706 save-state migrations, 793 updated
input movies and 29 reviewed endpoints. The 2,560,000 instruction vectors
used the EE model. The normal FF model passed 162 scored extended checks
and 147/147 AccuracyCoin. EE retains five known immediate-opcode failures.
See `.cache/hill/verify.log` and `.cache/hill/regression.log`.

For physical verification prioritize controller reads during audio DMA.
Thunder & Lightning should hold a continuous read on the matching address
lines. Muppet Adventure should still shift on a separate read. Check
the startup phase on hardware before changing either expectation.

```sh
python3 tests/pad_dma.py "$GAMES/Thunder & Lightning.zip" --frame 187 --pc 0x868e --skip-reads 21 --expect-fetch 0xebf6 --expect-mask 0
python3 tests/pad_dma.py "$GAMES/Muppet Adventure - Chaos at the Carnival.zip" --frame 122 --pc 0xebba --expect-fetch 0xc20a --expect-mask 0x80
python3 tests/paddle.py "$GAMES/Arkanoid.zip"
```

The next missing evidence includes 487 distinct cartridge payloads,
physical Vaus conversion timing, input traces for the disputed games,
and full-play recordings outside the reviewed set. Earlier baselines below
are historical.

## Licensed NES coverage on December 30, 2026

See the [coverage report and reproduction steps](docs/compatibility.md).
The tested Blood core was c6022b5. The local baseline is in
`.cache/licensed/release/`. Use `licensed.json` with the compatibility
runner and filter `checklist.csv` by status for missing cases. The
successful reference files are `refs.jsonl` and `pal-verified.jsonl`.
The earlier `pal-refs.jsonl` contains failed Mesen initialization attempts.
Use `new-short.jsonl` and `new-long.jsonl` for future fixed input checks.
Four short movies changed after correcting the board wiring. Both new
movie sets replayed exactly. A second full catalog run reproduced the
first report byte for byte. The strict check returned 1 for the missing
497 cases. No covered case failed the replay checks.

Next prioritize physical timing traces for the four flagged games and
more cartridge revisions, especially PAL-only releases and mappers 37,
47 and 105. The earlier NTSC-only counts below are historical.

## Repeat the checks

Use Blood 0.0.25, SDL3, pkg-config and Python 3.9+. The optional MCP
integration test uses uv and its own pinned Python SDK environment.
The dev wrapper also checks .blood/toolchain for a local compiler.

```sh
git status -sb
./dev check && ./dev lint && ./dev build && ./dev test
tests/cpu.sh
python3 tests/protocol.py
python3 tests/expansion.py
python3 tests/mmc5_ram.py
uv run tests/mcp_stdio.py
python3 tests/diagnostics.py --accuracycoin
BLOODNES_LXA=EE python3 tests/diagnostics.py --accuracycoin
python3 tests/diagnostics.py
BLOODNES_LXA=EE python3 tests/diagnostics.py
python3 tests/diagnostic_checks.py
python3 tests/diagnostics.py --extended
python3 tests/diagnostics.py --extended --as-dumped
BLOODNES_LXA=EE python3 tests/diagnostics.py --extended --as-dumped
BLOODNES_LXA=EE python3 tests/diagnostics.py --extended
```

The optional EE and as-dumped extended runs exit nonzero for the differences described below. The
diagnostic runner downloads missing pinned tests with checksum validation.
Set `BLOODNES_ROMS` to an external NES library containing Diagnostics
and CATALOG.tsv. Without an override, it looks for a populated
`~/Dropbox/ROMs/NES/Diagnostics` and falls back to .cache/library.

## Latest validation scope

Console startup now defaults to FF. All five previously failing CPU
ROMs pass without overrides, including the combined and individual
immediate instruction checks. Across the 706 local games, loading
snapshots from `1127861` retained the original EE state byte for byte
after 173 CPU steps and replay. Fresh startup states after 242 frames
differed only in the CPU model byte and checksum. The saved model is
restored unless the session has an explicit environment override.

The 37-mapper build matches `ab52a63` on all 706 local games across
20 mapper IDs for serialized states after 242 frames, 173 additional
CPU steps and replay. All 706 startup reports, 793 bot replays, 15
reviewed endpoints and four benchmark PCM hashes matched. The new
mapper IDs have diagnostic and synthetic coverage. The 706-game set
contains no mapper 19, 24 or 26 games.

The local [audio probes](https://github.com/bbbradsmith/nes-audio-tests/tree/99ef107f3f3ffe19f72937507ca0820a4f5c34cd)
produced 440.39 Hz on VRC6a and VRC6b, with identical PCM, and
440.03 Hz on Namco 163. The test checks the APU reference pulse,
a silent gap, cartridge pitch and amplitude, preview isolation and
replay from an imported state. These are digital measurements.
Gain, aliasing, oscillator startup and mid-song timing still need
comparison with physical boards. VRC6 and Namco states append the
chip state under distinct schema IDs. Existing IDs are unchanged.

The [MMC5 RAM diagnostic](https://github.com/perilsensitive/nes_test_roms/tree/3eab7a917dda3638ee851021917f6395a0fb949c/mmc5ramsize)
displays 128 bank selections per ROM. All 15 supported variants matched
the expected aliases and undriven reads, including ETROM (banks 0–3
and 4–7 select separate chips). Six further images request 256 KiB
to 1 MiB. The mapper exposes only four bank bits, so Bloodnes still
rejects those images. The new battery tests cover internal Namco RAM,
both ETROM chips in snapshots and migration of the old combined save.

The frame optimizations matched the previous build (`3214707`) on
serialized states after startup, instruction stepping and replay across
all 706 local games. The four 1,500-frame benchmark scripts also
matched the sampled video hash, sample count and rolling hash of
every PCM sample. The hardware capture still measured a −42.25 ppm
difference in average frame time. The numbers below cover specific
checks and recordings. Most games have no verified ending here.

The 34-mapper build matched all 706 cartridge startup reports across
20 mappers, all 793 bot replays and 15 reviewed endpoints. Cross-process
save and restore passed for all 706 games. Comparing raw power-on
snapshots after 242 frames against `f51bcd6` showed one difference.
Stadium Events declares no PRG RAM. Its old snapshot stored a write
to $6000 in the unused work buffer. That byte and the snapshot checksum
changed. Both builds imported each other's Stadium Events snapshot
and the 100 m race still passed. Agent and Power Pad checks passed.
Duck Hunt passed the ten-target test. The earlier `569983a` run also covered Allpads r8.
Run the checks with local copies of the named standalone games.

```sh
python3 tools/state_codec.py --check
python3 tools/emphasis.py --check
python3 tests/emphasis.py
python3 tests/states.py "$GAMES"
python3 tests/replay.py
python3 tests/explore_checks.py
python3 tests/lightgun.py "$DUCK_HUNT"
python3 tests/four_score.py "$ALLPADS"
python3 tests/power_pad.py "$ATHLETIC_WORLD" "$DANCE_AEROBICS" "$TRACK_MEET" --stadium-events "$STADIUM_EVENTS"
```

State tests cover five previous BNS2 layouts,
including the one before the delayed PPU operations were saved.
New trailing fields start at zero on import. BNS1 files must be recreated.
A Zapper agent completed Game A round one with 10 hits, testing each aimed shot against an off-screen
control. Three Power Pad games responded to sensor sequences, confirmed
by comparing against idle branches and inspecting the resulting screens.
The fourth test checks a full 100 m race, compares with a stationary
control, checks the finish screen and replays from a saved start.
Native tests exhaust the 4,096 sensor combinations.
The Four Score tests cover independent serial clocks, signatures,
mid-read restoration, and player indicators in Allpads r8. A 30-round
four-player exploration of Gauntlet II produced 27 sampled screens and
replayed exactly. Mapper 47 currently
has synthetic coverage only. The available two-game archive contains
half the payload size of the [documented board](https://nesdir.github.io/407D6FFD_USA.html)
and declares mapper 4. Do not override it without a verified dump.

Before the replacement, the first bot pass explored 618 games, flagged 87 and found one CPU halt.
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
on the previous build. This separate two-player halt remains open. The damaged cartridge
that halted in the fixed 482-frame smoke test has been replaced.

Replaying on the older `98a2b16` build produced two timing differences
associated with cancelled DMC reads and delayed reloads. Verify against
hardware before drawing conclusions about those games.

## Holy Mapperel

The separate [Holy Mapperel suite](https://github.com/pinobatch/holy-mapperel/tree/4e48b59432b5f1d3c011ac830e40ddf7ed5bbc61)
checks board detection, memory sizes and the four detailed result digits
for work RAM, PRG, IRQ and CHR. The driver coverage varies by mapper.
The runner verifies SHA-256 hashes, saves after 20 frames, reads the
results at frame 450, then repeats the remaining 430 frames and compares
the full serialized state. The two NROM CHR RAM builds both expose 8 KiB
because NROM has no bank switch for the larger chip.

| Build | Correct reports and replays |
| --- | ---: |
| `f51bcd6` with 34 mapper IDs | 13/35 |
| `159c1c4` with work RAM fixes | 30/35 |
| Banked CHR RAM and extended MMC3 | 35/35 |

Run `python3 tests/mapperel.py` with the local HolyMapperel folder under
the NES library, or build in a scratch directory outside this repo.
Use Python 3 with Pillow and put ca65 and ld65 on PATH. The local build
used [cc65](https://github.com/cc65/cc65/tree/568b49d4794efd9e65b376452a2ea2883dde4363).
The Git tag and short commit ID are embedded in the diagnostic.

```sh
git clone https://github.com/pinobatch/holy-mapperel.git "$SCRATCH/holy-mapperel"
(
  cd "$SCRATCH/holy-mapperel" || exit 1
  git checkout 4e48b59432b5f1d3c011ac830e40ddf7ed5bbc61
  make mapperel-primary.nes
  cd tools && python3 make_roms.py
)
python3 tests/mapperel.py --dir "$SCRATCH/holy-mapperel/testroms"
```

The Libretro comparison reads the [diagnostic variables](https://github.com/pinobatch/holy-mapperel/tree/4e48b59432b5f1d3c011ac830e40ddf7ed5bbc61#displayed-result)
at $15–$20 after 450 neutral frames. It checks the same mapper number,
memory types and sizes, memory test flags and detailed codes on every
core. Only Bloodnes also checks the displayed text and save-state replay.
A missing report counts as a miss. Reference misses are printed and only
Bloodnes failures set the exit status.

```sh
python3 tests/mapperel.py --include "$HEADERS" \
  --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM"
```

| Local core | Matching reports |
| --- | ---: |
| Bloodnes `52489fc` | 35/35 |
| Mesen2 2.0.0 | 35/35 |
| Nestopia 2.0.0 `f7f5868` | 26/35 |
| FCEUmm `dac51b8` | 21/35 |

These probes favor extended memory configurations. The scores only
describe this set and the tested core revisions.

The older HolyDiverBatman builds in the catalog remain separate.
Both FME-7 builds show `0010` (IRQ). Their first IRQ wait initializes Y
to −27. The [new driver](https://github.com/pinobatch/holy-mapperel/blob/4e48b59432b5f1d3c011ac830e40ddf7ed5bbc61/src/mmc3drivers.s#L534-L592)
uses −28 and checks for a second IRQ after counter wrap. At 450 frames
the older probes counted one IRQ in Bloodnes, Mesen2 and Nestopia and
two in FCEUmm. The new probes return `0000` with unchanged FME-7 timing.
This disagreement still needs a hardware comparison.

## VRC2 and VRC4

The nine [board probes](https://github.com/perilsensitive/nes_test_roms/tree/3eab7a917dda3638ee851021917f6395a0fb949c/vrctest)
previously failed to load. The runner verifies their hashes and checks
all nine bytes at $80–$88 after 120 neutral frames against the diagnostic's
wiring table, ASIC type, feature flags and board index. An early or late
IRQ fails even if board identification succeeds.

```sh
python3 tests/vrc.py --dir "$VRC_TESTS"
python3 tests/vrc.py --dir "$VRC_TESTS" --include "$HEADERS" \
  --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM"
```

Bloodnes, Mesen2 and FCEUmm each matched 9/9. Nestopia matched 1/9
with the builds in the accuracy table. Its other runs reported late
interrupts, and some also identified different boards. The catalog
runner now scores these diagnostics. The separate mapper 22 CHR
bank demo runs without a verdict.

[VRC IRQ timing](https://www.nesdev.org/wiki/VRC_IRQ) uses CPU clocks
or a 114, 114, 113 clock prescaler. Tests cover snapshots just before
an interrupt, PRG swap mode, 9-bit CHR banks, RAM and the one-bit port.
Unspecified 23 and 25 headers expose the VRC2 latch while VRC4 RAM is
disabled. This is a compatibility assumption. The board tests do not
cover a retail game playthrough.

## Mapper 4 compatibility

The 3,602-frame library check exposed a CPU halt in StarTropics at
frame 1,705. Its legacy iNES header selected MMC3. Both US cartridge
payloads match documented MMC6B boards
([StarTropics](https://nesdir.github.io/889129CB_USA.html) and
[Zoda's Revenge](https://nesdir.github.io/D054FFB0_USA.html)).
For these exact PRG+CHR CRCs the loader now selects submapper 1 on
legacy headers. Explicit NES 2.0 metadata takes precedence. Previous
MMC3 checkpoints for these payloads are rejected because RAM mapping
changed. No game file is rewritten.

```sh
python3 tests/hkrom.py "$STARTROPICS" "$ZODAS_REVENGE"
python3 tests/cartridges.py "$GAMES" --frames 1800 --start --require-all
```

The two legacy inputs now match explicit MMC6 controls through 3,602
frames, including the complete serialized payload. The controls change
only the headers in temporary copies. The pre-fix executable failed the
strict check for StarTropics. All 706 local games now ran to frame 3,602,
with neutral input except for Start on frames 1,801 and 1,802. Only the
two identified boards changed in both this run and the original 482-frame
check. Of 793 bot recordings, 791 matched the previous results. Both
changed HKROM recordings repeated exactly after updating their expected
states. These runs check execution and repeatability, not completion.

## Reviewed game endings

Run `python3 tests/endings.py "$GAMES" --fetch` after building. All 33
recordings across 24 games reproduced reviewed end scenes over 1,792,228
frames. These are selected regression cases. The expected checksums
come from Bloodnes after visual inspection. They establish repeatability,
without certifying every frame or alternative path.

The [Mario timing suite](docs/speedrunning.md) adds a maximum score
controller recording. On the last latch, frame 68,498, the rescue
screen shows 92 coins and a wrapped score of 000000.

The first eleven latch-based controller streams come from the
[front-loader replay archive](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48).
They cover Mighty Bomb Jack, Adventure Island, both Double Dragon games,
8 Eyes, IronSword, Strider, two Bionic Commando routes, StarTropics and a
completed Archon match (dark side wins). The archive reports console playback.
Bloodnes uses one pair per latch from power-on. Of 35 initial candidates,
34 exhausted the input in the initial budget but only ten had confirmed
endpoints here. Castlevania and Super Mario Bros. 3 still showed early
stages. The Bugs Bunny Birthday Blowout run exceeded 50,000 frames.
Revision, startup conditions, recording alignment and emulator errors
all need investigation before attributing a desync to the core.

StarTropics was tested separately after the MMC6 correction. Bloodnes
reached the final boss at poll 882,800, consumed poll 882,980 on frame
221,541, and entered the ending slideshow. The fixture checks frame
222,441. Extending the neutral tail to 10,500 frames reached the Nintendo
closing screen. The archive supplies the button sequence. The recorded
CPU cycle of the final poll is a Bloodnes regression value.

Thirteen more latch-based recordings reached visually reviewed endpoints.
Eight use the archive's alternating groups of four zero and four $FF
bytes in CPU RAM. They cover the ultimate race in Marble Madness, the
ending screens in Rad Racer and Silver Surfer, the princess rescue on
both Wizards & Warriors routes, and Monopoly results for two players,
four players and a player against seven CPUs.

Five more use zero RAM. Both Solar Jetman recordings reach Rare's credits.
The best-ending Mighty Bomb Jack route reaches King Pamera's reunion.
Bugs Bunny Birthday Blowout reaches the birthday congratulations at
frame 98,351. Mike Tyson's Punch-Out!! reaches the 14–0 end screen with
14 knockouts at frame 69,376.

The archive's [Super Mario Bros. 3 BK2 recording](https://github.com/alyosha-tas/NES_replay_files/blob/841749f770847cbcb5d3af38c3bb72cec46f2b48/bk2_files/lordtom%2Cmaru%2Ctompav2-smb3-warps.fm2.bk2)
reaches the princess at frame 38,123 with striped RAM. This route uses
the original single-pad frame stream from power-on. The separate R08
latch-based recording still desynchronizes. BK2 support in the runner
is restricted to the pinned NTSC one-pad format without resets.

Four frame-based inputs come from TASVideos
[Super Mario Bros.](https://tasvideos.org/1715M),
[the warpless route](https://tasvideos.org/3728M),
[Zelda II](https://tasvideos.org/3254M) and
[Double Dragon II](https://tasvideos.org/2481M).
The Mario recordings omit the first neutral frame to align startup.
The manifest pins each input payload and the cartridge bytes after
the 16-byte header, plus the neutral tail length and final state checks.
No cartridge or screenshot is included.

## Test results

| Test | Result |
| --- | --- |
| Native tests | 124 passed, zero lint findings |
| [NES6502 vectors](https://github.com/SingleStepTests/65x02/tree/main/nes6502) | 2,560,000 passed with EE, 4,422 disagreements with FF |
| [nestest](https://github.com/christopherpow/nes-test-roms/tree/master/other) | 8,991 instruction boundaries matched |
| Native agent | 256 pad masks, branching, restores, breakpoints, 37 mapper IDs |
| MCP | 16 tools exercised by two concurrent isolated clients |
| Core diagnostic ROMs | 54/54 default, 53/54 with EE |
| Extended with EE (trace model) | 157 passed, 5 failed, 4 behavioral probes matched |
| Extended including core, FF (default) | 162 passed, 0 failed, 4 behavioral probes matched |
| [AccuracyCoin](https://github.com/100thCoin/AccuracyCoin) | 147/147 in both modes |

The CPU driver supplies trace read values and checks final registers,
access order, read/write addresses and write values. The independent
nestest comparison includes opcode, registers, PC, cycles and PPU position.
The extended runner reports AccuracyCoin separately and saves the result
screen in `.cache/accuracy.png`. The standalone check requires the score
and individual result codes to agree. On the earlier build it correctly
returned a failure with results at $048E, $0491 and $0492. Suites overlap,
so avoid combining counts.

The five instruction ROMs all exercise immediate LAX ($AB). In the
default FF model both registers receive the operand. The EE variant
uses `(A | $EE) & operand`. With A initially zero and operand $11, the
two variants produce $11 and $00 respectively. The [hardware discussion](https://www.nesdev.org/wiki/Talk%3AProgramming_with_unofficial_opcodes)
reports FF and cautions that chips can vary. The native suite exercises
all 65,536 accumulator and operand pairs, flags, cycles and the final
bus byte under the console default. No ROM identity selects the model.

The single-step harness selects EE explicitly for the entire external
trace corpus. `BLOODNES_LXA=FF tests/cpu.sh` compares the console
model directly against the same corpus and returns nonzero for 4,422
of the 10,000 $AB vectors. The other 255 opcode files match in full.

The extended counts above include three revision-specific tests run
with temporary NES 2.0 mapper 4.4 headers for
[NEC MMC3](https://www.nesdev.org/wiki/Submapper). The runner also prints
the original header results separately. The temporary headers explicitly
preserve the 8 KiB iNES work RAM for diagnostics that report through
$6000. An unscored result fails the pinned diagnostic run. With `--as-dumped` those three
become failures, giving 154 passes and 8 failures on EE, 159 passes and
3 failures on FF. The [older 6-MMC6 test](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/mmc3_test/source/6-MMC6.s)
checks the alternate IRQ behavior, as does its
[renamed successor](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/mmc3_test_2/source/6-MMC3_alt.s).
[MMC6](https://www.nesdev.org/wiki/MMC6) uses 4.1 and its own RAM rules.
The emulator has no filename-based chip selection.

The startup palette now uses a reproducible measurement. Blanking reads
of PPUDATA use the same delayed refill pipeline as rendering reads.
Adjacent reads see the old buffer, while an indexed store completes its
dummy read before writing the next address. The runner checks the
published [double read](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/dmc_dma_during_read4/source/double_2007_read.s)
and [DMA read](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/dmc_dma_during_read4/source/dma_2007_read.s)
checksums. Double read changed from D84F6815 to the accepted 85CFD627.
DMA read retained 5E3DF9C4.

Four older DMC tests have no built-in verdict. Their separate `PROBE`
results check [sample channel behavior](https://www.nesdev.org/wiki/DMC)
at CPU instruction boundaries. The checks cover a buffered byte surviving
disable, playback starting at four different timer phases, the status
poll and interrupt response to the final fetch, and two trailing output
bytes. They cannot verify within-instruction transitions or analog output.
`tests/diagnostic_checks.py` exercises malformed checksums and a deliberate
fault in each trace. A failed probe makes the suite exit nonzero.

The eleven `test_apu_2` programs on the NESdev
[test ROM list](https://www.nesdev.org/wiki/Emulator_tests) write $4017 around
a half-frame step and count length clocks. From power-on, all eleven now print
`TEST PASSED`. Programs 1, 2, 5, 6 and 11 failed while a write taking effect
on the cycle after a step counted as a second clock. After Reset, 2 and 6 pass
or fail depending on the CPU phase. On an
[NES](https://forums.nesdev.org/viewtopic.php?t=11174) they also did both, and
1, 3, 4, 5 and 7 to 10 passed. The thread has no result for 11.

## Cross-core accuracy

`tests/coin_compare.py` used the same pinned AccuracyCoin, two neutral
controllers, a one-frame Start pulse on frame 90 and 5,400 total frames.
Each external core ran in a separate process. System RAM was available
from every tested core. The external results use RAM only. Bloodnes
also checks the on-screen total.

| Build | Result |
| --- | --- |
| Bloodnes | 147/147 |
| Nestopia 2.0.0 f7f5868 | 147/147 |
| Mesen2 2.0.0 Libretro | 143/147 |
| Mesen 0.9.9 Libretro | 110/147 |
| FCEUmm SVN dac51b8 | Incomplete, 75 passes, 6 failures and 66 unresolved |

The FCEUmm result block was unchanged after 16,200 frames. The Mesen2
failures were at $0491, $0492, $0493 and $0497. Results apply to these
specific core builds and settings. The suite does not rank cartridge
support, regional timing, audio fidelity or full-game compatibility.

## NTSC color emphasis

The display table uses [terminated voltage measurements and color phases](https://www.nesdev.org/wiki/NTSC_video)
to estimate how emphasis changes each base RGB color. It applies a shared
attenuator during 6, 10 or 12 phases for one, two or three selected bits.
The model omits analog filtering, phase distortion and interactions between
neighboring pixels. It is an approximation of a composite display.

```sh
python3 tools/emphasis.py --check
python3 tests/emphasis.py
python3 tests/emphasis.py --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM"
```

The fixture writes PPUMASK every six CPU clocks plus a three-clock loop
jump. It checks 18- and 27-pixel stripes, PNG color values, the desktop
raster checksum and cross-process state restoration. The optional
comparison initializes the backdrop after two vblanks. On frame ten,
Bloodnes and Mesen2 produced 3,200 horizontal color transitions each,
Nestopia 3,201 and FCEUmm zero. This metric checks within-line changes.
It cannot establish the exact phase or the best color calibration.

At least one sampled frame used emphasis in 26 of 706 local games at
frames 60, 240, 540 and 1,140 with neutral input. The Airwolf title at
frame 240 visibly darkened. All 706 original 482-frame reports retained
their raw palette, RAM and CPU results. All 15 ending fixtures passed.
Frames using emphasis carry an optional 61,440-byte plane in snapshots.
Prior states load without tint data for already drawn pixels.

## NTSC frame cadence

Build Bloodnes and use the second capture from the section below.

```sh
uv run tests/frame_timing.py "2a03 apu2 nonlinear DAC.sr"
```

The test ROM advances the sweep once per NMI. Fitting the times of
2,030 large triangle transitions over 32,736 frames gave 16,639.96657 µs
per frame at the recorder's nominal 1 MHz, with 113.1 µs maximum fit
residual. At the nominal NTSC CPU frequency, Bloodnes measured
16,639.26349 µs rendered (−42.25 ppm relative to the capture) and
16,639.35663 µs blank. The 100 ppm limit catches gross cadence drift.
Oscillator and recorder calibration are unknown. This comparison cannot
resolve individual cycles or distinguish the odd-frame dot skip.

Separately the synthetic ROM checks [PPU frame timing](https://www.nesdev.org/wiki/PPU_frame_timing)
over the same span with rendering on and off. It expects 341 × 262 dots
per frame minus one on alternating rendered frames, allowing up to eight
dots total for the endpoints of a three-cycle CPU loop.

The extended run also passed all seven
[hardware-tested VBL/NMI ROMs](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/vbl_nmi_timing/readme.txt)
and ten [PPU timing singles](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/ppu_vbl_nmi/readme.txt).
Their single-dot checks cover a documented CPU/PPU phase relationship.
Actual power-on alignment can differ.

## Static audio levels on a real chip

The test uses the [1 MHz oscilloscope capture](https://forums.nesdev.org/viewtopic.php?t=24164)
from the [NROM DAC test](https://github.com/Gumball2415/nes-scribbles/tree/be407bd22d4a0265f8e1440d0947f58bd6ac0b75/nrom-dac-test).
Extract the two Sigrok files from the linked
[measurement archive](https://drive.google.com/file/d/1VSDURbjAoWYW9I1yJ8P5t3A0GmUJ-E3z/view)
and supply them in pin order. The runner verifies their hashes.

```sh
uv run tests/dac.py "2a03 apu1 nonlinear DAC.sr" "2a03 apu2 nonlinear DAC.sr"
```

The harness compiles the actual Blood mixer and measures its first
PCM word after clearing the DC filter for each input. Each static DAC
level lasts about 16,640 samples in the capture. The test averages
10,240 interior samples, excluding the transitions. Each pin's measured
and simulated sweep is scaled independently from zero to one.

| Output | Combinations | RMS error, full scale | Peak error, full scale |
| --- | ---: | ---: | ---: |
| Pulse 1 and 2 | 256 | 0.602% | 1.341% |
| Triangle, noise and DMC | 32,768 | 0.418% | 1.267% |

The 0.8% RMS and 2% peak limits are regression thresholds chosen for
this capture. They do not establish a tolerance for all consoles.
This measures static nonlinearity on one chip. Relative gain between
pins, filtering, resampling, transitions and speaker output need
separate checks.

### Sweeps stop with the length counter

A pulse sweep changes the period only while the length counter is nonzero.
The [2A03 technical reference](https://www.nesdev.org/2A03%20technical%20reference.txt)
lists that condition and
[schematic notes from the die](https://github.com/emu-russia/breaks/blob/master/BreakingNESWiki_DeepL/APU/square.md)
show the signal. Silent channels used to keep sweeping, so a note restarted
through $4003 alone played at the wrong pitch. Mesen 2.2.1, Nestopia, FCEUmm
and QuickNES still sweep them. NESdev's
[pulse page](https://www.nesdev.org/wiki/APU_Pulse) does not list the
condition, and none of the test ROMs run here covers it.

## Bot movies against other cores

The `tests/differential.py` run used the Nestopia and FCEUmm builds
above, with uncropped video, the default two-frame alignment window
and three samples per movie. 705 of the 706 short movies used standard
pads. The Power Pad race has its own test. The 87 longer movies revisit
games from the short set. The comparison checks the exact locations
of changes between neighboring colors. It cannot establish correct
colors or distinguish all different scenes.

| Sample set | Samples | Exact vs Nestopia | Exact vs FCEUmm | Exact between references |
| --- | ---: | ---: | ---: | ---: |
| Short | 2,115 | 1,834 | 1,735 | 1,714 |
| Longer | 261 | 209 | 195 | 195 |

The table includes solid scenes in the denominators. Two solid
screens never score an exact match. Six games met the review rule
in the short run. One of those games also met it twice in the longer
run. The independent cores agreed on edge locations at those samples
and Bloodnes differed from each by more than 15% of the combined
edge count. A five-frame alignment window retained all eight flags.
On rechecking those movies with Nestopia and Mesen2, the rule
flagged three games. Review startup timing and inputs before treating
these differences as emulator faults.

### Reproducing a controller timing difference

On the US Muppet Adventure cartridge the logo appears on frame 40
in both Bloodnes and Nestopia. On neutral input the image goes blank
at frame 125 in Bloodnes, while Nestopia still displays the logo at
150. Run this probe against a local copy.

```sh
python3 tests/pad_dma.py "$MUPPET" --frame 122 --pc 0xebba
```

The fourth controller read starting at CPU cycle 3,602,718 took
eight clocks during an audio sample fetch. The other seven took four.
With all buttons released the last bit was one, yielding $80 (Right).
An experimental build that suppressed the extra read retained the logo
at frame 150. The released build preserves the documented
[NTSC controller clock behavior](https://www.nesdev.org/wiki/Controller_Reading).
A native test covers 4,096 combinations of port, input mask and
collision position. The exact overlap frame on hardware is unknown.
The edge maps at 825 and 1,500 also appeared in Nestopia 36 and 33
frames later, respectively, in a separate 60-frame search.

## CPU wait loops

During frame execution Bloodnes recognizes two forms of wait in
program ROM. A JMP to itself takes three cycles. A zero-page LDA,
LDX, LDY or BIT followed by a taken same-page branch back to the
read takes six. Bloodnes checks that the read would preserve all
registers and flags and that the branch would still be taken. It
retains the data bus value after either instruction, including BIT
where the memory byte can differ from the accumulator. This excludes
polling a hardware register.
Boards with fetch-sensitive translation (MMC2, MMC4, MMC5, VRC6 and Namco 163) keep
the ordinary path. Stepping, breakpoints and traces see every opcode.

The fast path advances only whole instructions within each stable
clock span. The next event still clocks the devices in order. A
same-page branch samples interrupts before the last read. Both that
sample and the last value on the data bus must survive leaving a
loop. A pending DMA or an imminent audio event that could initiate
a DMA returns control to the ordinary CPU read path. A write that
arms sprite DMA invalidates the span, even if another write follows.

The tests in `src/wait_tests.blood` compare CPU state, video, mapper
state and audio samples with ordinary single-instruction execution.
They vary the phase of vblank, IRQ and sample fetches relative to the
instructions. One IRQ handler changes the zero-page byte to end the
wait. The DMA tests cover scheduled requests inside a visible line
and a write between arming sprite DMA and the first stalled read.

## Current speed comparison

The [12-game performance study](docs/performance.md) compares
`57e35d8`, scanline batching in `11a784c` and a profile-guided build.
Geometric means were 4,155, 4,373 and 4,974 fps. The PGO binary is
installed locally. Use `./dev build` for the ordinary release.
Both versions matched all 706 startup and cross-build snapshot
comparisons, 793 bot replays, 15 reviewed endpoints and all 12
benchmark PCM checks. Repeated index operations alone did not yield
a general speedup. Start with short loops or background fetches for
the next experiment. The new dispatch profiler runs separately from
timing measurements.

### Earlier comparison with external cores

Build `52489fc` improved throughput by **12.0%** over `3214707` on the
Apple M5 Max. The two builds ran in the same benchmark. The changes
were +16.2% on Zelda, +17.9% on Mega Man, +15.9% on Super Mario Bros. 3
and -0.8% on Mega Man III. The first three scripts repeatedly reach
the supported wait loops. The fourth spends time in active code.

Bloodnes averaged 16.2% higher throughput than Nestopia over this set.
FCEUmm averaged 3.80 times Bloodnes's throughput. This comparison
uses the native video profile and each core's default audio settings.
The cores differ in rendering, startup state and audio processing.

| Median fps | Bloodnes | 3214707 | Mesen2 | Nestopia | FCEUmm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zelda | 4,911.5 | 4,227.7 | 930.9 | 4,937.8 | 17,126.2 |
| Mega Man | 4,896.7 | 4,152.9 | 872.1 | 4,543.8 | 20,124.3 |
| Super Mario Bros. 3 | 4,299.1 | 3,710.4 | 844.6 | 3,200.3 | 16,881.8 |
| Mega Man III | 3,762.7 | 3,791.2 | 879.8 | 2,971.3 | 13,927.8 |
| Geometric mean | 4,441 | 3,964 | 881 | 3,822 | 16,872 |

The run used the same four scripts, five trials and native video settings
as the previous comparison. Each Bloodnes pair matched the sampled video
hash, audio sample count and a separate hash of all PCM samples on each
script. Repeat the measurements with local ROMs and trusted cores.

```sh
python3 tests/compare.py "$ZELDA" "$MEGAMAN" --pair "$SMB3" "$MEGAMAN3" \
  --native-video --reference "$OLD_BINARY" --trials 5 --include "$HEADERS" \
  --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM" --output .cache/speed.json
```

### Eight additional games

A separate three-trial comparison used the same 1,500-frame scripts
on these eight games paired in table order. Inputs affected the sampled
video for all eight. The two builds produced identical reports for each
script. Timings include process startup.

The first pass on `19e0376` showed a 1.5% slowdown on Ninja Gaiden.
A nine-trial repeat measured a 1.6% slowdown. The game frequently uses
BIT and LDX to poll a flag in internal RAM. That observation motivated
the extended wait detection in the build below.

| Median fps | 52489fc | 3214707 | Change |
| --- | ---: | ---: | ---: |
| Super Mario Bros. | 5,394.4 | 4,567.4 | +18.1% |
| Contra | 3,765.0 | 3,763.6 | 0.0% |
| Castlevania | 3,678.1 | 3,678.5 | 0.0% |
| Metroid | 4,114.9 | 4,101.7 | +0.3% |
| Battletoads | 4,176.5 | 4,114.8 | +1.5% |
| Kirby’s Adventure | 3,730.9 | 3,389.1 | +10.1% |
| Ninja Gaiden | 4,169.6 | 3,706.9 | +12.5% |
| Gradius | 3,635.0 | 3,528.7 | +3.0% |
| Geometric mean | 4,051.5 | 3,840.3 | +5.5% |

## Previous speed comparison

On an Apple M5 Max, `0d40385` averaged **10.0% more frames per second**
than `75aa4f6` across these four scripts. The bus now reuses interrupt
samples between known hardware events and skips idle clocks during
blanking. Background tiles use a lookup table for pixel plane expansion.

| Median fps | Bloodnes | Previous | Mesen2 | Nestopia | FCEUmm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zelda | 4,224.0 | 3,742.0 | 970.5 | 5,067.6 | 17,631.7 |
| Mega Man | 4,041.1 | 3,615.1 | 905.6 | 4,574.8 | 20,497.5 |
| Super Mario Bros. 3 | 3,634.4 | 3,400.7 | 854.6 | 3,222.4 | 17,041.2 |
| Mega Man III | 3,691.5 | 3,398.1 | 903.7 | 3,005.4 | 14,110.1 |
| Geometric mean | 3,890.1 | 3,536.0 | 907.7 | 3,870.9 | 17,169.4 |

`tests/compare.py --native-video --reference "$OLD_BINARY" --trials 5`
used the three newer external cores from the accuracy table. Each
program ran a 120-frame warmup and five rotating 1,500-frame trials
with 256×240 video and audio. Zelda and Super Mario Bros. 3 used script
0. The other two used script 1. The 0.5% aggregate gap with Nestopia
is small relative to run variation. Nestopia was faster on the first
two games. FCEUmm was fastest in all four.

The Bloodnes builds matched sampled video and, in separate PCM runs,
rolling hashes of 1,197,962 samples per script. All 706 smoke reports
matched. The final blanking change also retained exact states and
replays across all 706 games and 20 mappers compared with `9c0d231`.
All 793 recorded movies matched across 11,875 checkpoints over
439,728 frames. The games are a private sample. Many are only tested
through startup.

## Earlier speed comparison

Build `d8bf2b0` shares page selection between tile and attribute reads,
skips off-screen sprites in groups of four and avoids redundant controller
latch work. The geometric mean of the four median frame rates increased
**12.9%** against `d571af5` in five rotating trials.

| Game | Previous fps | Current fps | Gain |
| --- | ---: | ---: | ---: |
| Zelda | 3,276.3 | 3,685.6 | 12.5% |
| Mega Man | 3,159.4 | 3,577.0 | 13.2% |
| Super Mario Bros. 3 | 3,039.2 | 3,389.0 | 11.5% |
| Mega Man III | 2,972.5 | 3,398.1 | 14.3% |

In this run Nestopia's defaults produced filtered 602×224 video.
Mesen2 and FCEUmm produced 256×224. Bloodnes produced 256×240.
A separate run with `tests/compare.py --native-video --trials 4`
disabled cropping and NTSC filters and required 256×240 across
all four cores. Median fps in this second run are shown below.

| Game | Bloodnes | Mesen2 | Nestopia | FCEUmm |
| --- | ---: | ---: | ---: | ---: |
| Zelda | 3,874.4 | 1,009.0 | 5,138.5 | 18,035.6 |
| Mega Man | 3,712.8 | 922.9 | 4,688.2 | 21,041.3 |
| Super Mario Bros. 3 | 3,471.6 | 894.0 | 3,314.2 | 17,222.1 |
| Mega Man III | 3,454.0 | 908.2 | 3,064.1 | 14,447.8 |
| Geometric mean | 3,624.0 | 932.5 | 3,954.9 | 17,529.6 |

Nestopia averaged 9.1% more frames per second than Bloodnes, with
its lead concentrated on the first two games. FCEUmm averaged 4.84
times Bloodnes throughput. Bloodnes averaged 3.89 times Mesen2 throughput.
These comparisons use the Libretro builds listed above.

Both runs used an Apple M5 Max, a separate 120-frame warmup per
program and game, then 1,500 frames per trial with video and PCM.
The first and third games used input script 0, the others script 1.
Order rotated each trial. Timings include startup and shutdown.
Every core gave repeatable results and a different sampled video
hash with neutral input. Equal dimensions and controller inputs
still allow different scenes, sound processing and emulation settings.

The two Bloodnes builds matched sampled video and, in separate
`--check-pcm` trials, rolling hashes over 1,197,962 samples per game.
All 706 smoke reports, serialized state comparisons across 20 mappers
and 376 additional diagnostic reports matched. The initial replay
set retained 705 prior movies and used a recording from `d571af5`
for the verified replacement cartridge. All 706 initial and 87 longer
movies matched over 11,875 checkpoints and 439,728 frames.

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

The split AccuracyCoin build returned 143 passes, up from 140. The
combined ROM has four more tests. Both versions now pass the $2007
stress test, ALE + Read and Hybrid Addresses. The read buffer samples
rendering fetches four dots after a CPU read. Reads and writes step both
scroll fields on that dot, once even if a tile increment falls on it, and
keep the AND of both addresses if a copy from t does. A delayed PPUADDR reload
preserves the low byte already on the address latch. For a simultaneous
read and latch enable the emulator uses the preceding data byte. This
deterministic choice cannot reproduce all analog feedback outcomes.
Three unscored raster and color demos also changed their image hashes.
With the default FF model, other catalog diagnostics yield 44 passes
(including nine VRC reports), 180 run-only results and nine rejected
headers. Three are VRC7 audio probes and
six request more than 128 KiB of MMC5 work RAM. The 35 Holy Mapperel
probes above are outside this catalog. Audio probes still require
listening checks.
The private smoke test applies 240 neutral frames, 2 Start frames and
240 neutral frames. All 706 archives completed after a damaged image
was replaced with a [verified dump](https://nesdir.github.io/FCE71311_USA.html). The previous build also completed
706 with the corrected library. This only measures execution. Both scripted gameplay checks
also reached playable scenes, verified visually. Physical controllers and
speaker output remain unverified. The SDL loop was tested with dummy drivers.

Compared with `648fb09`, all 706 smoke tests retained final CPU positions,
RAM checksums and execution status. Two changed video checksums matched
the old ones with `BLOODNES_POWER_PALETTE=zero`. In the initial bot replay, only image checksums
changed at 12 checkpoints across the same two movies. The 704 other initial movies and 87 longer movies
matched. All 376 additional diagnostic statuses stayed the same. Fifteen
run-only image hashes changed. With the old palette the entire catalog
report matched byte for byte.

The earlier 482-frame check of `634b78d` against `7fe5893` matched all
706 final PCs, RAM checksums and execution statuses. Six games differed
in video checksums. Micro Machines lost a stray horizontal line. Rolling
Thunder lost visible sprite pixels on the title and menu screens, while
a later gameplay sample matched. Keep this open for a hardware comparison.
Three other titles changed by a single row at one checkpoint. A fourth
showed a vertical shift in the copyright text. Use `--differences` with
`tests/cartridges.py --compare` to isolate the affected hashes and fields.

### Video timing checks

The 482-frame comparison of `de19a9d` with `3dc4fc1` preserved execution
status and final PC for all 706 cartridges. Eight had changed video
checksums, seven confined to a single row at the sampled checkpoint.
Kick Master changed across part of its title logo and matched later.
Mendel Palace had a RAM difference with matching video. Comparing
the intermediate address reload build with the final build yielded
identical smoke reports, isolating these changes to the address reload.

Replaying all 706 initial and 87 longer input movies produced 101 changed
image checksums and six changed RAM checksums across 11,863 checkpoints.
All PCs, cycle counts and halt flags matched. Sixteen initial and two
longer movies had differences during replay. Eleven initial movies still
had a different image at the last checkpoint. The largest sampled image
change was in Klax, where the edge of the playfield moved horizontally.
These are comparison results pending hardware checks.

The strict video benchmark flagged a Zelda difference. Checking each
of the 1,500 frames isolated it to row 64 in 37 frames during scrolling
between frames 1,142 and 1,190. Mega Man video matched on all 1,500 frames.
CPU cycles, PC, RAM checksums and halt state matched for every frame of
both scripts. Confirm the Zelda split against hardware.

### MMC3 sprite fetch timing

Build `bd0895d` handles the address transitions used for MMC3 interrupts
separately from fetching the sprite bytes. At most one address phase
occurs per three-dot CPU cycle. Its position relative to the interrupt
poll matters, even on empty sprite slots. The new tests compare 1,920
three-dot groups against single-dot execution on mappers 4, 64, 118 and
119. These include both sprite sizes, dummy fetches, shifted OAM reads
and the A12 low-time threshold.

On the same Mac, `tests/compare.py` ran alternating 1,500-frame scripts
with video and PCM enabled against the previous release. The first two
cartridges use MMC3. The last two check performance on other boards.
These are throughput tests with scripted inputs, with no game completion
requirement. Audio checksums on the MMC3 pair matched in a separate
two-trial `--check-pcm` run.

| Script | Trials | 6f1db8a median fps | bd0895d median fps | Change |
| --- | ---: | ---: | ---: | ---: |
| Super Mario Bros. 3 | 6 | 2,780.8 | 3,027.9 | +8.9% |
| Mega Man III | 6 | 2,720.3 | 2,995.6 | +10.1% |
| Zelda | 4 | 3,427.0 | 3,330.2 | -2.8% |
| Mega Man | 4 | 3,269.3 | 3,212.4 | -1.7% |

All 706 smoke reports, serialized state comparisons and 376 additional
diagnostic reports matched. AccuracyCoin held at 147/147 in both modes.
These historical measurements used the earlier EE default.

### CPU bus, video and audio performance checks

Build `6fbe528` advances the audio dividers in groups between sequencer,
DMC and output events. The boundary clock still runs through `audio_tick`.
Register accesses, sample transfers and frame completion flush pending
clocks. Single instruction stepping retains the original per-cycle path.
The scheduler needs no new save fields. Native tests compare every span
length from 1 through 427 on both CPU parities and check exact PCM, IRQ,
DMA and serialized audio state over 180,000 operations in each audio mode.

The CPU bus keeps ordinary reads separate from DMA. Video rendering
handles the clipped left edge as a whole tile and skips sprite priority
work on empty tiles. Sprite fetch groups can skip unobserved address
phases on boards without A12 IRQs. The tests compare 2,304 tile cases
and 1,500 sprite fetch groups with individual video dots.

With `86c4b56` as the reference, serialized states and replay results
matched across all 706 cartridges and 20 mappers. All 706 smoke reports
and 376 additional diagnostic reports matched their prior baselines.
All 11,863 recorded checkpoints over 439,295 frames matched, including
the historical halt. Its cartridge program checksum differed from the
published dump. The newer results use the verified cartridge.

### Earlier batch rendering validation

The frame runner postpones visible pixels until a CPU access or a scanline
boundary requires them. Whole tiles with stable mapping use one fetch
sequence per eight pixels. Partial tiles use individual dots. MMC3 A12 transitions still run at their original interrupt polling
phase. Instruction stepping and MMC2, MMC4, MMC5, VRC6 and Namco 163 use the original
visible-dot path. No pending pixels survive a frame call.

On `f27691d` against `a305b63`, all 706 cartridge reports matched exactly at 240 and
482 frames, including the existing halt. All 706 also matched serialized
states after 242 requested frames, 173 CPU steps and a checkpoint
transfer with a second input sequence. The catalog of 376 additional
diagnostics produced identical JSON in that comparison.

Using `--rerecord` on `a305b63` and `--replay` on `f27691d`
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

Apple M5 Max, seven alternating timed trials per build and script after
warm-up. Each run includes process startup, ZIP loading, 1,500 scripted
frames and one PNG write. Headless mode clocks the APU with no PCM output.

| Script | a4e9581 median fps | 6fbe528 median fps | Change |
| --- | ---: | ---: | ---: |
| Zelda | 2,534.3 | 3,730.7 | +47.2% |
| Mega Man | 2,358.8 | 3,611.6 | +53.1% |

Both scripts produced identical final video and RAM checksums, CPU cycles
and PCs on both builds. A separate `--check-pcm` run against `86c4b56`
matched the video and signed audio checksums over 1,197,962 samples per
script. The timing runs omit this optional audio checksum.

```sh
python3 tests/compare.py "$ZELDA" "$MEGAMAN" --reference "$PCM_REFERENCE" --check-pcm --trials 2
```

### Earlier headless video and audio benchmark

This older host ignored v1 and v2 core options. Compare these numbers
only within this table. The newer host applies the registered defaults
and supports explicit 256×240 output.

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
| Bloodnes 6fbe528 | 3,422.5 | 3,326.1 |
| Bloodnes a4e9581 | 2,412.1 | 2,283.3 |
| Mesen 0.9.9 Libretro | 1,332.8 | 1,089.2 |
| Nestopia 2.0.0 f7f5868 Libretro | 5,057.5 | 4,637.8 |
| FCEUmm SVN dac51b8 Libretro | 17,560.0 | 20,577.1 |

Bloodnes improved by 41.9% on Zelda and 45.7% on Mega Man.
Both builds returned the same benchmark reports for each script.
The comparison used native arm64 cores from the
[Libretro build server](https://buildbot.libretro.com/nightly/apple/osx/arm64/latest/).
Mesen 2 was outside this test. Default core settings, startup states,
audio processing and rendering vary. Identical inputs can lead to
different scenes. These measurements cover two workloads and cannot
establish an overall speed or accuracy ranking.

## Next experiments

Add mapper 85 with VRC7 FM audio and verify the three remaining
expansion sound probes. Test mapper 19, 24 and 26 games against
independent recordings with matching inputs, particularly IRQ splits,
audio channel transitions and battery saves. The nametable preview
in the agent shows physical RAM, so use the rendered image to check
CHR-backed nametables.

1. Compare mid-frame scroll changes with hardware, especially the
   Zelda split, Klax and the earlier Rolling Thunder issue. Keep
   the three-dot scheduler differential test and pixel-plane test intact.
2. Verify [DMC abort timing](https://www.nesdev.org/wiki/DMA) against
   CPU revisions. Preserve the separate DMA and CPU
   bus latches and the overlapping sprite/sample transfers.
3. Improve [MMC5](https://www.nesdev.org/wiki/MMC5) scanline detection,
   split mode and expansion audio. Replay the RAMBO-1 games, including
   both Rolling Thunder recordings. Their [IRQ timer](docs/hardware.md#rambo-1-interrupts)
   now follows chip measurements but has only run test ROMs.
4. Compare sprites and IRQ timing against hardware during mid-scanline
   rendering changes, including 8x16 sprites on MMC3 games. Profile
   the two slower scripts against Nestopia at 256×240. Keep the
   per-dot and per-clock comparisons, check PCM with `--check-pcm` and
   run the cartridge suite with `--exact` for speed changes.
