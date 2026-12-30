# Bloodnes handoff

Continue the independent Blood implementation on main. Commit and push
small, verified changes. Keep all cartridges, captures, saves and private
game paths out of Git. The hardware core is under src. The C host handles
SDL3. The Python client speaks to the native Blood process.

## Restart here

Run from the project root with Blood 0.0.25, SDL3, pkg-config and Python 3.9+.
The dev wrapper also looks for a local compiler in .blood/toolchain.

```sh
git status -sb
./dev build && ./dev check && ./dev lint && ./dev test
tests/cpu.sh
python3 tests/protocol.py
python3 tests/diagnostics.py
BLOODNES_LXA=FF python3 tests/diagnostics.py
python3 tests/diagnostics.py --extended >.cache/extended.log 2>.cache/extended.err
python3 tests/library.py --output .cache/current.json --compare .cache/baseline.json
```

The default and extended diagnostics commands exit nonzero on known
failures. The library comparison uses a local, ignored baseline. Omit
`--compare` to generate your first baseline on a new machine.
`BLOODNES_ROMS` points at the NES library containing Diagnostics and
CATALOG.tsv. The diagnostic runner can fetch its pinned subset on its own.
The separate library runner uses the existing catalog. It never scans
unrelated personal games. RAN only means the CPU ran for the allotted
frames, REJECT covers unsupported cartridge headers, and PENDING means
the test did not finish. Singles overlap with the aggregate AccuracyCoin
test and the different suites should not be added together as a score.

## Current work

The latest interrupt changes defer OAM DMA until a read, poll a taken
same-page branch early and delay late NMI edges through one handler
instruction. The first version hung at AccuracyCoin test 82. The DMC
sample fetch must update the data bus, and a page-crossing branch must
retain an IRQ observed at either poll. Keep both fixes when tuning DMA.

The CPU harness substitutes a trace bus with supplied read values and
checks register outcomes, access order, addresses and writes. The nestest
comparison also checks PPU coordinates. Default LXA uses EE to match the
CPU vectors. FF matches the alternative behavior expected by the blargg
immediate instruction ROMs. Keep these results separate.

## Next experiments

1. Extend the time limit for pending singles. Compare with the same limits
   on both builds. Check the aggregate result in .cache/accuracy.png.
2. Fix APU half-frame ordering in src/audio.blood. The 2005 length halt
   and reload tests fail at $03 and $04. Check a reload concurrent with
   a length tick for both empty and nonempty counters. Then investigate
   DMC/OAM bus contention, controller strobe phase and sprite timing.
3. Add tests for more cartridge boards. Current IDs are 0, 1, 2, 3, 4, 7,
   11, 66 and 71. PAL, some board variants and peripheral hardware remain
   incomplete. Desktop smoke tests used dummy SDL drivers. Check physical
   audio and controllers.
4. Benchmark release throughput with deterministic inputs and repeated
   trials. No performance ranking is established. Add an MCP stdio adapter
   over tools/agent.py with tests for isolation and invalid arguments.

For private gameplay checks use
`python3 tests/gameplay.py "$ZELDA" "$MEGAMAN" .cache/gameplay` with
local ZIP paths. Earlier visual checks reached the overworld and a stage.
These are smoke tests, not full playthroughs.

## Last verified baseline

On the release build at the preceding CPU commit, the 2,560,000 CPU
vectors, all 8,991 nestest checkpoints and native agent tests passed.
All five individual CPU interrupt ROMs passed. AccuracyCoin improved
from 103/147 to 111/147. The extended suite had 143 passes, 10 failures,
13 unscored and one separate aggregate score. At 300 frames, the external
catalog had 108 passing singles, 32 failing and 3 pending. Other entries
had 16 passes, 5 failures, 140 run-only and 72 rejected. See the ignored
.cache/baseline.json, .cache/extended.log and .cache/extended.err locally.
