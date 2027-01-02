# Testing and benchmarking

[Bloodnes](../README.md) · [All guides](README.md)

[Accuracy](#accuracy-checks) · [Regression tests](#check-a-cartridge-library-for-changes) · [Optimized builds](#profile-guided-builds) · [Benchmarks](#headless-performance-comparison)

Run these commands from the repository root after [building Bloodnes](playing.md#build-and-play).
Start with the native tests and the agent protocol tests. Both run without a game library.

```sh
./dev test
python3 tests/protocol.py
python3 tests/outer_banks.py
python3 tests/fds.py
```

Tests that build an instrumented copy of the player, and `./dev web`, ignore
`BLOOD_DB`. You can set it to keep a compiler store for this checkout.

For game tests, set `GAMES` to the directory containing your cartridges.
The [hardware guide](hardware.md#cpu-and-power-on-settings) covers CPU test
vectors, power-on settings and differences between recordings.

## Desktop features

On macOS, build the app and check the library model, player and video
exporter with generated cartridges. The desktop test uses two virtual
gamepads. Disconnect physical controllers for this test. The recording
test needs FFmpeg and ffprobe on PATH.

```sh
./dev app
codesign --verify --deep --strict bin/Bloodnes.app
swiftc -parse-as-library -D LIBRARY_TEST host/mac/*.swift tests/library_checks.swift -o .cache/test-library
.cache/test-library
python3 tests/slots.py
python3 tests/settings.py
python3 tests/desktop.py
python3 tests/recording.py
python3 tests/app_bundle.py
```

The checks exercise slot compatibility and previews, resume failures,
remapping, filtering, volume, speed and race pacing. The virtual pads
send all 256 masks and change inputs during playback to verify isolation.
The export test checks NTSC and PAL frame counts, codecs and stream
durations, then forces an encoder failure and a full disk and retries from
the saved inputs.

## Accuracy checks

Bloodnes passed all 147 tests in the pinned [AccuracyCoin](https://github.com/100thCoin/AccuracyCoin)
suite in both CPU modes. The first command uses the default FF model.
The second uses EE. The runner downloads the pinned test if it is missing.

```sh
python3 tests/diagnostics.py --accuracycoin
BLOODNES_LXA=EE python3 tests/diagnostics.py --accuracycoin
```

GitHub Actions runs every pinned diagnostic in the FF model and AccuracyCoin in both
on Ubuntu for each pull request, after the native, protocol and replay tests.
See the [workflow](../.github/workflows/linux.yml) for the exact commands.

The runner verifies the ROM checksum and checks the displayed score
against the individual results in emulated RAM. It saves the result
screen to `.cache/accuracy.png` and exits nonzero on an incomplete run
or any missed test. The [validation notes](../RESUME.md) cover other suites,
known failures, game checks and benchmark conditions.

To compare the same pinned test against locally installed Libretro cores,
use the host described in the [benchmarking section](#headless-performance-comparison). Pass one `--core`
per native library.

```sh
python3 tests/coin_compare.py --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM"
```

The runner reads the 147 result slots from system RAM and skips six
unused addresses. It retries an incomplete external run with three times
the frame budget. A core without exposed RAM is marked unavailable.
The Bloodnes check also verifies the score on screen.

## Frame-by-frame game checks

Run the [50 pinned cartridges](../tests/speed_games.csv) plus Duck Hunt
to include the [ten best sellers](top-ten.md). The scripts send controller
input for 1,500 frames. Duck Hunt uses a standard controller in this
comparison. Its separate [light gun check](top-ten.md) exercises aiming.

```sh
python3 tests/game_timing.py "$GAMES" --extra "$GAMES/Duck Hunt.zip" \
  --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM" \
  --output .cache/game-timing.json
```

Without the optional core arguments this checks Bloodnes against its own
single-instruction, single-dot execution. It compares serialized state
and audio at every frame and at an intermediate instruction on alternating
frames. A difference fails the run. The two paths share hardware logic,
so both can agree on the same emulation bug.

The external comparison records a 64-bit fingerprint of horizontal and
vertical color boundaries for every picture. It ignores palette differences
that preserve those boundaries. Each frame can match a different core.
The report includes individual core counts and one-based frame numbers
for unresolved pictures. A disagreement is a lead for investigation.
The command fails on timing regressions and tool errors, and reports
external disagreements separately.

The first 51-game run after fixing the startup backdrop checked 76,500
frames and 38,250 intermediate states. All 51 matched single-dot execution.
These are short input scripts, so the numbers say little about later levels.

| Comparison against Mesen 2, Nestopia and FCEUmm | Frames |
| --- | ---: |
| Same frame as at least one core | 71,162 |
| Match only within one or two frames | 595 |
| Solid picture, inconclusive | 3,651 |
| No match within two frames | 1,092 |

Twenty games had at least one unmatched frame. Excitebike (332), Mega Man III
(233), Kirby's Adventure (159), Rad Racer (150) and Life Force (140) account
for 1,014 of them. In Rad Racer all 2 KiB of CPU RAM matched both Mesen 2
and Nestopia at all 1,500 frame boundaries. Several differences appear near
the right edge on scanlines with mid-line scroll changes.

### Five games with the most unmatched frames

Use repeated `--game` arguments to run a subset. The JSON includes exact
2 KiB CPU RAM matches per core in command-line order. It also lists two
overlapping groups of unmatched pictures. One group has identical RAM to
at least one reference on the same frame. In the other group, all the
references agree on the same nonblank picture boundaries at that frame.

```sh
python3 tests/game_timing.py "$GAMES" --frames 10000 \
  --game Excitebike --game "Mega Man III" --game "Kirby's Adventure" \
  --game "Rad Racer" --game "Life Force" \
  --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM" \
  --output .cache/five-games.json
```

Here are the first 1,500 frames per game with the default startup settings.

| Game | Unmatched pictures | Unmatched with identical RAM | Unmatched with all references agreeing |
| --- | ---: | ---: | ---: |
| Excitebike | 332 | 0 | 0 |
| Mega Man III | 233 | 85 | 1 |
| Kirby's Adventure | 159 | 0 | 3 |
| Rad Racer | 150 | 150 | 26 |
| Life Force | 140 | 1 | 1 |

The 31 pictures where the three references agreed differed by 5 to 34
horizontal or vertical color boundaries each. For example, in Life Force
at frame 335 the five differences were along the left edge. The other
983 pictures remain unresolved. Reference agreement alone cannot tell us
what an NES would show.

Over 10,000 frames per game, the optimized and single-dot paths matched
on all 50,000 frames and 25,000 intermediate checks. The scripts release
the controls by frame 1,551. Rad Racer and Mega Man III had no further
unmatched pictures after frames 610 and 1,249 respectively. In Excitebike
the paths diverged continuously from frame 1,173 through 10,000. Counting
each divergent picture separately can magnify a single earlier difference.

For sensitivity checks, use `--dot` and `--odd` to change only Bloodnes's
NTSC startup. With `--odd` alone, Life Force went from 140 unmatched
pictures to 11 in the short run, while Excitebike went from 332 to 445.
The [six-race recording](top-ten.md) uses dot 26 and odd parity. The
default remains dot 21 and even parity.

### Long recordings for the same five games

The [Excitebike test](top-ten.md) checks the six results individually.
The other four games had five archived routes with 321 checkpoints over
546,903 frames. Bloodnes reproduced every saved checkpoint, including
the four runs that had previously missed their goals.

| Recording | Result | Matching checkpoints with Mesen 2 | Nestopia | FCEUmm |
| --- | --- | ---: | ---: | ---: |
| Rad Racer `legacy16` | The End at frame 77,601 | Poll input | Poll input | Poll input |
| Life Force `sub4008` | Continue | 53/58 | 53/58 | 49/58 |
| Life Force `sub627` | Continue | 54/58 | 52/58 | 47/58 |
| Mega Man III `tas871` | Green corridor | 2/83 | 1/83 | 1/83 |
| Kirby's Adventure `tas3226` | First area | 0/75 | 2/75 | 0/75 |

These are nonblank picture boundary matches within one frame using
`--same-inputs`. The [comparison host](playthroughs.md#compare-independent-cores)
uses two pads even for the two recordings with an empty second port.
Rad Racer uses controller polls and needs a separate replay. All three
references matched both Life Force Continue screens on the exact final
frame. Kirby resets on frame 5. Its recording identifies the original US
release, while the available cartridge is US Rev 1.

In the Mega Man III recording, the number of CPU RAM bytes differing
from Mesen 2, Nestopia and FCEUmm jumped from 11, 8 and 13 on frame
2,046 to 260, 264 and 261 on frame 2,047. Testing startup dots 11–39
with both parities found three alignments that matched FCEUmm's entire
RAM at frame 3,600. Two of those, dots 15 and 33 with even parity,
ended at Continue when replayed through frame 142,615. The recording
remains unresolved.

```sh
python3 tests/playthroughs.py "$GAMES" --route legacy16 --route sub4008 \
  --route sub627 --route tas871 --route tas3226 --output .cache/five-routes
uv run tests/route_compare.py "$GAMES" .cache/five-routes --same-inputs \
  --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM" \
  --output .cache/five-references.jsonl
```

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

## Profile-guided builds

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

## README comparison

The separate [JSNES comparison](jsnes.md) measures fresh and warmed-up Node
runs, hardware diagnostics and licensed NTSC cartridge checks.

The [native table](../README.md#speed-and-compatibility) and
[Chrome comparison](web.md#speed) use the same [50 NES games](../tests/speed_games.csv)
and [controller inputs](../tests/gameplay.py). The selection spans eight
mapper IDs. We used the standard release builds from
[`f60cf1a`](https://github.com/AZHenley/bloodnes/tree/f60cf1a) with
Blood 0.0.25 on an Apple M5 Max connected to AC power. We ran the
five-engine comparison, the two-engine checks and Chrome one at a time.

Each native engine gets a 120-frame warmup per game. The
[2,500 timed trials](head-to-head.csv) each start a fresh process and
include startup, 1,500 frames of 256×240 video and audio, and teardown.
We rotate launch order, then reverse the rotation. Each engine runs twice
in each position. The [first two-engine check](lemurs-rates.csv) uses eight
trials per game. The [second](lemurs-3b5ccdc.csv) uses 20 with a newer
Lemurs build. We count a speed win by comparing each game's median
FPS. The geometric mean gives each game equal weight in the overall rate.

To verify the published FPS and win counts without any ROMs, run the
[report reader](../tests/speed_report.py). It checks every trial against
the recorded median and the 50-game manifest. A tie awards no win.

```sh
python3 tests/speed_report.py
python3 tests/speed_report.py docs/lemurs-rates.csv
python3 tests/speed_report.py docs/lemurs-3b5ccdc.csv
```

The harness checks that each engine repeats its video checksum and audio
sample count. It also checks that the same game with idle controllers
produces a different video checksum. Engines can use different audio rates,
palettes and power-on state, and reach different scenes on the same inputs.
See [game coverage](compatibility.md) for the separate catalog tests.

Set `GAMES` to the directory containing your cartridges. The native and
Chrome runners match the SHA-256 of each uncompressed `.nes` file,
including its header. They accept individual files and single-game ZIPs
and stop if any revision is missing. See the [host setup](#headless-performance-comparison)
for the Libretro core paths and header directory.

Use a clean [Lemurs](speed.md#lemurs) checkout at
`051f0105085eb445321cb342c2a954993594a7bf` for `LEMURS`.
The optional [build script](../tests/build_lemurs.py) uses `rustc` and
`cc` to compile the native accelerator and its checked-in generated
kernels. It leaves the checkout unchanged.

```sh
./dev build
python3 tests/build_lemurs.py "$LEMURS"
set -- --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM" \
  --lemurs .cache/lemurs-host
python3 tests/speed_suite.py "$GAMES" "$@" --rounds 2 \
  --revision "$(git rev-parse --short HEAD)" --output .cache/head-to-head.csv
python3 tests/speed_suite.py "$GAMES" --lemurs .cache/lemurs-host --rounds 4 \
  --revision "$(git rev-parse --short HEAD)" --output .cache/lemurs-rates.csv
```

The three [diagnostic runs](head-to-head-diagnostics.txt) check
[hardware behavior](#accuracy-checks),
[cartridge detection and memory](../RESUME.md#holy-mapperel) and
[Konami VRC2/VRC4 wiring and interrupts](../RESUME.md#vrc2-and-vrc4).
The log includes the hashes of the comparison binaries. Set
`HOLY_MAPPEREL` and `VRC_TESTS` to the directories with the
[pinned memory tests](../tests/mapperel.sha256) and
[pinned Konami tests](../tests/vrctest.sha256). Run the following in the
same shell to reuse the core paths.

```sh
python3 tests/coin_compare.py "$@"
python3 tests/mapperel.py --dir "$HOLY_MAPPEREL" "$@"
python3 tests/vrc.py --dir "$VRC_TESTS" "$@"
```

To reproduce the [second head-to-head run](speed.md#lemurs), use a clean
checkout of Lemurs `3b5ccdcb905fac226c13f4fc3bfe5642526020d6` for
`LEMURS`. Rebuild the host and repeat the two-engine command with
`--rounds 10` and a fresh output path. Repeat the diagnostics with
`--lemurs .cache/lemurs-host` in place of `"$@"`.

FCEUmm's AccuracyCoin run still had 66 unresolved checks after 16,200
frames, with 75 passes and six failures. We mark that run incomplete.
The table counts passes. A perfect diagnostic score alone cannot establish
correctness throughout an entire game.

For the separate Node and command-line examples, set `ZELDA`, `MEGAMAN`,
`SMB3` and `MEGAMAN3` to the paths of The Legend of Zelda, Mega Man,
Super Mario Bros. 3 and Mega Man III, respectively.

### Verify an optimization

Keep a copy of each build before editing the core. Use the same Blood
toolchain and Node version for both builds. From the repository root,
after building both targets, save the references in a fresh directory.

```sh
mkdir -p .cache
BASE=$(mktemp -d "$PWD/.cache/speed-base.XXXXXX")
cp bin/bloodnes bin/web/bloodnes.wasm "$BASE/"
```

After the change, rebuild and compare all 50 games in the same shell.

```sh
./dev build
./dev web
python3 tests/speed_verify.py "$GAMES" --reference "$BASE/bloodnes" \
  --wasm-reference "$BASE/bloodnes.wasm"
```

The [verification runner](../tests/speed_verify.py) compares sampled RGB
and full PCM checksums from both native builds and the new WebAssembly
build. For the two Wasm builds it also compares [every output byte](../tests/speed_verify.mjs)
for all 1,500 frames of each game and the serialized state every 300 frames.
These checks test for changes relative to a known build. Run them separately
from speed measurements to avoid CPU contention.

## Headless performance comparison

See the [performance experiments](performance.md) for the 12-game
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

Replay a local JSONL movie set created by the [bot runner](agents.md#explore-a-library-with-bots). The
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
