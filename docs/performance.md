# Bloodnes performance experiments

The [50-game comparison](speed.md) includes per-game native and Chrome
timings [before and after optimization](speed.md#before-and-after). The
standard builds use the same Blood source for both targets. We kept
profile-guided optimization off for these runs.

## Running to the next device event

The [Lemurs comparison](https://github.com/alkemdotdev/lemurs/pull/97)
prompted a look at how FCEUmm handles
[instruction deadlines](https://github.com/libretro/libretro-fceumm/blob/dac51b8e48afffb0532190972b94e4a5aea7d6f1/src/x6502.c#L785-L837),
[repeated loops](https://github.com/libretro/libretro-fceumm/blob/dac51b8e48afffb0532190972b94e4a5aea7d6f1/src/x6502.c#L352-L375)
and [background tiles](https://github.com/libretro/libretro-fceumm/blob/dac51b8e48afffb0532190972b94e4a5aea7d6f1/src/ppu.c#L650-L697).
Bloodnes applies these ideas to the CPU and video scheduler.

- The [CPU](../src/span.blood) keeps registers local while direct accesses,
  including discarded reads, stay in ROM or passive RAM. It looks up the
  mapped 4 KiB page again when a jump or branch leaves the current page.
  A branch crossing a 256-byte boundary still spends the extra cycle
  reading from the old page. Instructions whose bytes straddle a 4 KiB
  boundary use the regular bus. The scheduler has already checked
  for interrupts, DMA and other device events up to a deadline. A backward
  branch returning to the same PC and register values with no intervening
  writes can retire whole repetitions before that deadline. Single stepping
  still runs the bus one cycle at a time.
- Like [FCEUmm’s handling of RAM updates](https://github.com/libretro/libretro-fceumm/blob/dac51b8e48afffb0532190972b94e4a5aea7d6f1/src/x6502.c#L622-L630),
  the CPU can update a RAM byte directly. An increment writes the original
  byte and then the new value. Both clocks count. Only the second write
  changes internal RAM. Device registers still see both physical writes.
  Calls and returns use the same fast path when their stack and return
  address accesses are safe.
- A read of the PPU status register can finish a run during a visible
  scanline. Bloodnes advances to the read clock and reads the actual port,
  then reuses the device deadline. In *Gradius*, the CPU repeatedly checks
  whether sprite zero has overlapped the background. When only that bit
  decides the branch, Bloodnes can run whole iterations up to the earliest
  possible hit. A final read restores the actual flags and bus value.
- The [renderer](../src/video.blood) computes the pattern row and attribute
  row once for adjacent tiles. It updates the nametable page at a horizontal
  wrap. MMC2, MMC4 and MMC5 keep individual tile fetches.
- On MMC3, fetching background patterns from the upper table can toggle
  the cartridge's A12 line twice per tile. After the first rise, four dots
  low between fetches are too few to clock the interrupt counter again.
  The [scheduler](../src/bus.blood) computes the latest falling edge and
  final level directly. A rise just after the CPU's interrupt poll still
  needs a fresh poll before batching can resume. During sprite fetches,
  the scheduler looks ahead through the eight sprite slots. For 8×16
  sprites, a tile number can switch the pattern table. The run stops
  before the first fetch that would change the address sequence.

Two details matter when running across memory regions. Like
[FCEUmm](https://github.com/libretro/libretro-fceumm/blob/dac51b8e48afffb0532190972b94e4a5aea7d6f1/src/x6502.c#L84-L121)
and [Lemurs](https://github.com/alkemdotdev/lemurs/blob/67eac2b623e78584ebd124d7573349315bdfecd1/Lemurs/NES/crates/accelerator/src/cpu/calm.rs),
Bloodnes distinguishes ordinary memory from addresses that can affect a
device. On mappers 0–4, direct cartridge RAM accesses still honor memory
protection and the value left on the data bus. On MMC5 the CPU enters
the fast loop only if all four program banks map ROM. It exits before
reading either NMI vector byte because the mapper sees those reads.

The [regression tests](../src/span_tests.blood) compare all 256 opcodes
with single stepping, exercise polling loops with and without writes, and
place an MMC3 interrupt at each of the three dots within a CPU clock.

## Extending CPU runs across scanlines

The biggest single change in [Lemurs PR 97](https://github.com/alkemdotdev/lemurs/pull/97)
was letting devices wait until the CPU could observe them. Bloodnes already
ran instructions between events, but reaching the end of a row still sent
the CPU back to individual clocks. The [longer runs](../src/span.blood) now
cross visible scanlines on NTSC mappers 0–3 and 7, and on standard MMC3
when no new mapper interrupt can fire. The PPU catches up at scroll reloads
and line boundaries. MMC3 still receives the pattern address transitions
that determine the next counter value.

The [interrupt calculation in Lemurs](https://github.com/alkemdotdev/lemurs/blob/67eac2b623e78584ebd124d7573349315bdfecd1/Lemurs/NES/crates/accelerator/src/ppu/horizon.rs)
inspired a conservative bound for the standard MMC3 counter. With fixed
pattern tables, Bloodnes allows for a first edge left over from an earlier
access and one qualifying edge per scanline. With 8×16 sprites, it budgets
all eight sprite slots and both background runs. Within that interval, it
can process a full line at once and still record the final falling edge.

Three other ideas from the [Lemurs accelerator](https://github.com/alkemdotdev/lemurs/blob/67eac2b623e78584ebd124d7573349315bdfecd1/Lemurs/NES/crates/accelerator/README.md)
and [color conversion](https://github.com/alkemdotdev/lemurs/pull/86) help
at different points in a frame.

- During NTSC blanking, [sprite DMA](../src/bus.blood) moves pairs of
  reads and writes from internal RAM together. A pending audio fetch,
  a register conflict or a scanline boundary can split the transfer.
- [Sprite evaluation](../src/row.blood) tracks each sprite's first and
  last row in a 64-bit mask. After eight matches the NES can mistake a tile
  number, attribute or X coordinate for another sprite's Y position.
  Bloodnes follows that diagonal scan starting immediately after the eighth
  match. A nonzero starting OAM address still requires byte-by-byte
  evaluation. Save states omit the derived masks.
- The [native renderer](../host/raster.h) accepts a mask of identical
  rows from the PPU. For other rows it compares the indexed pixels and
  emphasis values with the last converted image. On Arm, it converts
  16 ordinary pixels at a time with NEON table lookups. A palette change
  invalidates the whole image. The SDL display, video packets and native speed test
  all use the same conversion. External frontends that accept indexed
  pixels and do their own conversion bypass this optimization.

## How the 50-game build saves work

- **Keep the cartridge signals on time.** The [video scheduler](../src/bus.blood)
  still checks address transitions at the CPU's interrupt sampling point.
  It queues the sprite setup and background fetches between visible rows.
  MMC2 and MMC4 can change graphics banks during a tile. Bloodnes reads the
  triggering byte from the old bank and switches before the next tile.
  On MMC5 it waits until a pattern fetch has broken the series of repeated
  addresses that can raise a scanline interrupt.
- **Keep tiles intact during polling.** In the benchmark, *Gradius* reads
  the PPU status register about 2,000 times per frame. The renderer finishes
  a partial tile immediately when the remaining pixels could change either
  sprite flag. Otherwise it leaves those pixels queued for the next full tile.
- **Reuse a row only when its inputs agree.** On mappers 0–4 and 7, a
  [complete scanline](../src/row.blood) can retain the preceding frame's
  pixels. The key includes the scroll and shifter state, rendering controls,
  tile banks, mirroring, revisions of mutable picture data and an exact
  comparison of the sprite pixels. Sprite evaluation for the next row
  has its own checks. CPU accesses, interrupt polls and audio still run.
  A partial row breaks reuse, and loading a state discards the cache.
  A separate decoded background lets fine scrolling, palette edits and
  moving sprites reuse tile fetches. This costs a 60 KiB sprite buffer,
  63.75 KiB of background indices and 240 records per active console.
  Scenes with frequent changes have fewer opportunities for reuse.
- **Separate audio output from CPU events.** The [mixer](../src/audio_span.blood)
  emits each internal sample at its original clock inside a longer run of
  cycles. Interrupts, sample DMA and expansion audio retain their deadlines.
  When the sample channel is empty and silent, the timer and shift register
  can advance through several ticks at once. Following the idea behind
  [Lemurs's audio scheduler](https://github.com/alkemdotdev/lemurs/blob/67eac2b623e78584ebd124d7573349315bdfecd1/Lemurs/NES/crates/accelerator/src/apu/audio/stretch.rs),
  Bloodnes computes the mix once while channel levels hold steady and
  applies the filter to each sample.
- **Convert the palette once.**
  The [browser](../web/main.blood) converts 64 palette entries to RGBA once
  per ordinary NTSC frame. PAL cropping and color emphasis have a separate path.

The [verification run](testing.md#verify-an-optimization) compared
`1bbb0a9` with both its parent `5d3fe75` and the pre-optimization build
`e05c276` over 75,000 frames and 59,898,106
audio samples. All 50 native runs matched the old
sampled RGB and full PCM checksums. All three Wasm versions matched every
RGBA and PCM byte and all 250 intermediate states. The native build also
passed all 147 AccuracyCoin checks and 25,088 generated timing programs.
All 738 cartridge reports from 240-frame startup runs matched the
`e05c276` baseline. These are regression tests against selected
workloads. They do not establish full-game accuracy.

## Cartridge writes and controller reads

A typical MMC1 bank switch takes five writes. Only the fifth bit can
commit new graphics banks or mirroring. The [CPU](../src/span.blood)
can stay in its instruction loop for the earlier bits and for a final
program-only switch. It passes each write's exact clock to the
[mapper](../src/board.blood), so a write on the immediately following
cycle can still be ignored. On UxROM, the data on the old ROM bank can
affect the bank selected. The next instruction fetch sees the new bank.

The controller port samples its strobe on an even CPU clock. A store and
a following two-clock register instruction can run together if both fit
before the next event. That guarantees the edge has arrived before the
next input read. The CPU still steps through a short budget, a pending
transfer or a movie latch on the bus.

For [`f60cf1a`](https://github.com/AZHenley/bloodnes/tree/f60cf1a) we
compared the release against [`2ef82f1`](https://github.com/AZHenley/bloodnes/tree/2ef82f1)
on the 50 speed scripts. Native frame and audio streams matched over
75,000 frames. WebAssembly matched every pixel and all 59,898,106 audio
samples, plus 250 intermediate states. We also compared the fast scheduler
with single-dot execution on those games, first for 3,000 frames and then
for 10,000 with a different power-on phase. All 650,000 frame checks
passed. The scripts release the buttons by frame 1,550. These tests check
for timing regressions and share the underlying emulation code.

```sh
python3 tests/game_timing.py "$GAMES" --frames 3000
python3 tests/game_timing.py "$GAMES" --frames 10000 --odd --dot 165
```

We also replayed [215 archived recordings](playthroughs.md#rechecking-the-recordings)
across 158 games on both builds. All 9,273 checkpoints matched across
15,451,296 frames, including CPU timing, controller polls, RAM, video
and cumulative audio checksums. The longest recording cleared 999 mazes
in Pac-Man. The checkpoints sample game state at intervals.

## Earlier 12-game study

The standard release gained **5.3%** across 12 games by keeping partial
scanline edges in the tile renderer. Profile-guided optimization (PGO)
added **13.7%** on top of that, for **19.7%** total. The eight games
excluded from the final training run gained **20.1%**. The biggest
remaining CPU opportunity appears to be short, frequently repeated
loops. Fusing runs of index updates lost 0.5% in a pilot.

## Results

FPS on an Apple M5 Max, Blood 0.0.25, full LTO, optimization level 3.
Each cell is the median of six launches of the same 1,500-frame script.
The harness rotates launch order so each build occupies each position
twice. Each game has a separate 120-frame warmup per build. Times
include process startup, 256×240 video conversion and 48 kHz audio.
Aggregate rows use geometric means. [Individual trials](performance.csv)
include checksums from a separate PCM verification pass.

| Game | Baseline 57e35d8 | Scanline change 11a784c | Scanline + PGO | Total gain |
| --- | ---: | ---: | ---: | ---: |
| Zelda | 4,843.4 | 5,085.2 | 5,816.7 | +20.1% |
| Mega Man | 4,843.3 | 5,130.7 | 5,807.0 | +19.9% |
| Super Mario Bros. 3 | 4,267.2 | 4,467.9 | 5,062.6 | +18.6% |
| Mega Man III | 3,747.6 | 3,935.3 | 4,365.6 | +16.5% |
| Super Mario Bros. | 5,367.2 | 5,714.3 | 6,619.0 | +23.3% |
| Contra | 3,763.5 | 3,949.0 | 4,437.4 | +17.9% |
| Castlevania | 3,685.9 | 3,877.3 | 4,379.2 | +18.8% |
| Metroid | 4,087.0 | 4,311.1 | 4,778.8 | +16.9% |
| Battletoads | 4,171.7 | 4,410.0 | 4,955.3 | +18.8% |
| Kirby’s Adventure | 3,719.2 | 3,877.1 | 4,311.9 | +15.9% |
| Ninja Gaiden | 4,120.0 | 4,351.2 | 5,139.3 | +24.7% |
| Gradius | 3,626.8 | 3,799.4 | 4,551.4 | +25.5% |
| Training games | 4,207.5 | 4,432.0 | 5,005.1 | +19.0% |
| Held-out games | 4,128.7 | 4,343.9 | 4,958.5 | +20.1% |
| All 12 | 4,154.8 | 4,373.0 | 4,974.0 | +19.7% |
| Original four | 4,400.9 | 4,628.0 | 5,227.1 | +18.8% |

The final training set used Super Mario Bros., Contra, Battletoads
and Kirby’s Adventure in that order. The original four are the first
four rows. Earlier exploratory profiles included other games from this
set. Held-out here means excluded from the final compiler profile.
These numbers apply to the scripted workloads and this host. They
do not rank emulators or estimate speed during a whole playthrough.

Both new builds reproduced the previous 706 cartridge startup reports,
706 state and replay comparisons, 793 scripted bot replays and 15
reviewed endpoints. All 12 benchmark games matched across the three
builds on sampled RGB, sample count and a rolling checksum over every
PCM sample. AccuracyCoin scored 147/147 with both LXA settings. The
extended suite passed all 162 checks on FF, which became the console
default after these benchmarks. See [validation details](../RESUME.md#test-results).

## What the CPU spends time on

A four-second macOS sample of the baseline with symbols and repeated
controller scripts put 780 of 3,251 main-thread samples in
`sync_video` on Zelda and 612 of 3,412 on Mega Man III. These are
top-of-stack samples, including code inlined into the function.
The combined `frame` and `rd` counts went from 377 on Zelda to
1,086 on Mega Man III. Zelda spends much of its time waiting for an
interrupt. Mega Man III actively computes through that interval.

The [dispatch profiler](../tests/dispatch.py) counted 117,691,231 calls
to the ordinary CPU step on the new scanline build. The existing
[wait detector](../src/wait.blood) advanced another 179,648,988 CPU
cycles. Counts are pooled, so active games contribute more observations.

| CPU cycles left before an existing event deadline | Share of step entries |
| --- | ---: |
| At least 4 | 62.0% |
| At least 8 | 49.1% |
| At least 16 | 28.3% |
| At least 24 | 14.2% |
| At least 32 | 4.1% |

These are cumulative counts. A deadline is an upper bound. An I/O
access, page crossing, DMA or mapper write can shorten a useful run.
60.6% of all steps began in ROM and completed with the same deadline
still valid. Adjacent ROM instructions that both fit the same deadline
accounted for 48.6 pairs per 100 steps. Pairs overlap. They cannot
all be fused, and these percentages do not measure CPU time.

## What worked

**Batch across CPU cycle boundaries.** Three video dots elapse per
CPU clock. That grouping rarely lines up with eight-pixel tiles.
Previously a clock straddling a row boundary could force most of a
tile through the per-dot renderer. Now the scheduler queues the
visible portion of that clock. It still samples the interrupt on
the first dot, pulls mapper A12 low on dot 1 during rendering, flushes
before the horizontal reload on dot 257 and uses the ordinary path
for delayed port operations. This extends the [NESdev catch-up
technique](https://www.nesdev.org/wiki/Catch-up) to the edges of a
batch. A new test flushes a clone on every clock around both edges
and compares full state to individual dots, including MMC3 and scroll
wrap. See [clock_devices](../src/bus.blood) and [the tests](../src/video_tests.blood).

**Optimize the emulator at build time.** The [Blood performance
guide](https://github.com/anomalyco/blood/blob/dev/docs/guide/perf.md)
describes collecting execution profiles and merging them via LLVM.
The new [build command](../tools/pgo.py) trains on actual rendering,
CPU and audio activity. It checks the trained binary against a fresh
ordinary build before installing it. No cartridge, profile or
per-game decision table ships in the source. Rebuild the profile
after source changes. The compiler reported zero stale functions and
283 unprofiled live functions, so there is room to train on additional
workloads such as branching agents, saves and expansion chips.

## What failed

**Fusing repeated index operations.** [Ertl and Gregg](https://doi.org/10.1145/780822.781162)
describe reducing interpreter dispatch with superinstructions.
The most common adjacent pair here was INX followed by INX, appearing
4.21 times per 100 dispatches. Only 2.60 pairs per 100 fit an existing
stable window. On Mega Man III the corresponding figures were 25.37
and 15.58.

The prototype reused the implied instruction’s dummy read of the next
ROM byte. If it matched INX, INY, DEX or DEY just executed, the CPU
combined repeated copies up to the current deadline, preserving the
last bus byte and final flags. It checked for interrupts and stopped
at address wrap. Across three trials per game the geometric mean went
from 4,163.1 to 4,141.2 fps. Mega Man III gained only 0.7%. That small
loss could be noise, but there was no evidence to keep the extra check
on every instruction. This pilot used the baseline as its starting
point. The prototype is excluded from the release.

## Earlier proposals and follow-up

1. **Compile short loops into Blood handlers.** Start at a frequently
   taken backward branch or JMP. Decode its target once and cache a
   description keyed by physical PRG mapping and PC. A likely first
   case is DEX/BNE. It occurred 17.76 times per 100 steps in Battletoads,
   with 11.90 pairs inside a single deadline. For a same-page two-byte
   branch back to DEX, each taken iteration costs five cycles. Skip
   at most the smaller of the available five-cycle slots and the number
   of iterations before X reaches one, treating initial zero as 256.
   Leave the terminal iteration and any event-crossing instruction to
   the ordinary CPU. Reproduce N/Z, PC and the branch dummy-read byte.
   Reject pending interrupts, mutable code and observable fetches.
   Check every initial X, page boundary and event phase. Charge lookup
   cost only to candidate back edges.
2. **Look ahead to the next observable event.** The 50-game build now
   defers the background fetches on dots 321–336. It handles A12 edges
   at their original times and flushes before changes to graphics memory
   or mapping. The [dot comparisons](../src/video_tests.blood) exercise
   all three CPU alignments.
3. **Measure a predecoded block cache before native JIT.** Use physical
   ROM pages, split at bank boundaries and discard cached links on
   mapping changes or state import. Record cumulative CPU cycles for
   every instruction prefix. Select the longest prefix fitting the
   current deadline. A block that cannot fit returns directly to the
   interpreter. Use runtime guards for indexed address crossings and
   memory-mapped accesses. The 8-cycle and 16-cycle rows above explain
   why compiling only long blocks would waste many opportunities.
   [QEMU’s block chaining](https://www.qemu.org/docs/master/devel/tcg.html)
   and [instruction budgeting](https://www.qemu.org/docs/master/devel/tcg-icount.html)
   are useful precedents. Bloodnes needs bus-cycle budgets and exact
   interrupt polls for each exit.
4. **Consider a native JIT if dispatch remains expensive.** The
   [beebjit 6502 implementation](https://scarybeastsecurity.blogspot.com/2020/04/clocking-6502-to-15ghz.html)
   illustrates flag elimination and code invalidation. A
   [copy-and-patch compiler](https://fredrikbk.com/copy-and-patch.html)
   could assemble precompiled fragments for proven hot prefixes.
   Account for [Apple silicon JIT memory protections](https://developer.apple.com/documentation/apple-silicon/porting-just-in-time-compilers-to-apple-silicon),
   compilation time, cache size and invalidation in benchmarks.
   Preserve interpreter execution for instruction stepping, traces,
   RAM code and unsupported boards. Measure cold agent launches and
   long sessions separately. No native JIT was benchmarked here.

## Reproduce

Keep a release of `57e35d8` at `$BASELINE`. Run from the repository
root with local ROM or ZIP paths. The scripts alternate in table order.

```sh
./dev build
cp bin/bloodnes .cache/ordinary
./dev pgo "$SMB" "$CONTRA" "$BATTLETOADS" "$KIRBY"
python3 tests/dispatch.py "$ZELDA" "$MEGAMAN" "$SMB3" "$MEGAMAN3" \
  "$SMB" "$CONTRA" "$CASTLEVANIA" "$METROID" "$BATTLETOADS" "$KIRBY" "$NINJA" "$GRADIUS"

set -- "$ZELDA" "$MEGAMAN" --pair "$SMB3" "$MEGAMAN3" \
  --pair "$SMB" "$CONTRA" --pair "$CASTLEVANIA" "$METROID" \
  --pair "$BATTLETOADS" "$KIRBY" --pair "$NINJA" "$GRADIUS" \
  --reference "$BASELINE" --variant .cache/ordinary --native-video
python3 tests/compare.py "$@" --trials 1 --check-pcm
python3 tests/compare.py "$@" --trials 6 --output .cache/performance.json
```

The dispatch profiler builds an instrumented copy in a temporary
directory and verifies its reports against the installed binary.
It steps each instruction that the release runs in a batch, and stops
if any CPU cycle went uncounted.
Its counters are absent from the timed builds. The `pairs` line counts
adjacent opcodes fetched at $8000 or above (assumed ROM here) and `inside` restricts those pairs to an unchanged
clock deadline. Interrupts, waits and non-ROM execution break a pair.
