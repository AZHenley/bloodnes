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

The full library run preceded the final CNROM header recovery and BNS2
mapper check. The final build passed the native, protocol, MCP and synthetic
state suites. Run `python3 tools/state_codec.py --check`,
`python3 tests/states.py "$GAMES"` and `python3 tests/explore_checks.py`.
The prior state format replayed byte-for-byte across processes on all 706
cartridges. Earlier BNS1 files must be recreated.

The first bot pass explored 618 games, flagged 87 and found one CPU halt.
The longer review pass cleared 76 flags. One of the 11 remaining cases had
scrambled graphics. Both chip checksums matched [a CNROM cartridge](https://nesdir.github.io/02CC3973_USA.html).
Replaying the same 1500 frames after correcting copier header detection
reached a clear gameplay screen. Recheck the other flags with suitable
peripherals and verified cartridge dumps. See README for bot commands.
These are short exploration runs, not automated game completions.

The starting build matched 703 recorded movies, reproduced the halt and
diverged on two. Isolating the changes implicated cancelled DMC reads
and delayed reloads. Verify against hardware. The new build measured
1443.7 and 1320.7 fps on the two scripts before the final header change,
within 1.3% of the starting build in five alternating trials.

## Test results

| Test | Result |
| --- | --- |
| Native tests | 39 passed, zero lint findings |
| [NES6502 vectors](https://github.com/SingleStepTests/65x02/tree/main/nes6502) | 2,560,000 passed with the default CPU model |
| [nestest](https://github.com/christopherpow/nes-test-roms/tree/master/other) | 8,991 instruction boundaries matched |
| Native agent | 256 pad masks, branching, restores, breakpoints, 22 mapper IDs |
| MCP | 15 tools exercised by two concurrent isolated clients |
| Core diagnostic ROMs | 53/54 default, 54/54 with FF |
| Extended ROMs including core | 153 passed, 7 failed, 6 unscored with default settings |
| Extended with FF | 158 passed, 2 failed, 6 unscored |
| [AccuracyCoin](https://github.com/100thCoin/AccuracyCoin) | 133/147 in both modes, up from 129/147 at the prior handoff |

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

Two runs of the catalog produced identical reports for all 376 inputs.
The split AccuracyCoin build returned 133 passes and 10 failures.
Other diagnostics returned 34 zero result codes, 1 failure, 173 run-only
and 25 rejected headers. Audio probes still require listening checks.
The private smoke test applies 240 neutral frames, 2 Start frames and
240 neutral frames. 705 of 706 archives completed, one halted and none
were rejected. This only measures execution. Both scripted gameplay checks
also reached playable scenes, verified visually. Physical controllers and
speaker output remain unverified. The SDL loop was tested with dummy drivers.

### Release throughput

Apple M5 Max, five alternating timed trials per build and script after
warm-up. Each run includes process startup, ZIP loading, 1,500 scripted
frames and one PNG write. Headless mode clocks the APU with no PCM output.

| Script | 5f7955e median fps | bdda8c1 median fps | Change |
| --- | ---: | ---: | ---: |
| Zelda | 1,362.3 | 1,462.9 | +7.4% |
| Mega Man | 1,336.7 | 1,337.8 | +0.1% |

Both scripts produced identical final video and RAM checksums, CPU cycles
and PCs on both builds. Mega Man was effectively unchanged. Earlier
benchmarks before MMC5 integration were faster. Recheck both scripts
before accepting any further hot-path changes. No cross-emulator speed or
compatibility ranking has been established.

## Next experiments

1. Compare the remaining video tests against hardware traces, especially
   PPUDATA, OAM corruption, stale shift registers and split fetches. Keep
   the three-dot scheduler differential test and pixel-plane test intact.
2. Verify [DMC abort timing](https://www.nesdev.org/wiki/DMA) against
   CPU revisions and score remaining DMC probes. Preserve the separate DMA and CPU
   bus latches and the overlapping sprite/sample transfers.
3. Improve [MMC5](https://www.nesdev.org/wiki/MMC5) scanline detection,
   split mode, RAM size selection and expansion audio. Check
   [RAMBO-1](https://www.nesdev.org/wiki/RAMBO-1) IRQ latency against
   hardware. The current timer is an approximation.
4. Profile common PPU fetches after mapper additions. Use --exact on
   private smoke tests for speed-only changes. Check renderer and audio
   output on a real desktop before making broader compatibility claims.
