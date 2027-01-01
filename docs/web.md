# Bloodnes in a browser

[Build and play](../README.md#build-and-play) · [Agent API](agents.md) · [Test methods](testing.md)

The browser player uses the same Blood CPU, cartridge, graphics, sound and
agent code as the desktop version. A [small Blood entry point](../web/main.blood)
exports the core to WebAssembly. JavaScript handles files, controls, Canvas
and Web Audio. The player reads local cartridges in memory. It has no upload
endpoint and needs no ROMs on the server.

## Build and run

Use Blood 0.0.25 and a compiler with a wasm32 target plus wasm-ld.
On macOS you can install the [Blood toolchain prerequisites](https://github.com/anomalyco/blood/blob/v0.0.25/docs/targets.md)
with `brew install llvm lld`. The build tested here used Zig 0.15.2 as
the Clang and linker driver. To use that setup from the repository root,
run `uv pip install --target .cache/web/compiler ziglang==0.15.2`.
You can also set `BLOOD_ZIG` to an absolute path to the Zig executable.

```sh
./dev web
python3 -m http.server 4179 --bind 127.0.0.1 --directory bin/web
```

Open [the local player](http://127.0.0.1:4179/) in a recent browser.
Use localhost or HTTPS for the browser storage key. The entire static
site is in `bin/web/`. Serve only this directory. The browser build does
not require SDL, Swift or a running native emulator.

Drop a .nes or single-game .zip file up to 8 MiB onto the player.
Use Arrow keys, X, Z, Enter and Shift, or a standard gamepad. Space
pauses and period advances one frame while paused. Select **Save state**
to store one checkpoint for the exact file in this browser. **Load state**
returns to that frame and pauses. Clearing site data removes checkpoints.
A repacked ZIP uses a different storage key. Save manually before leaving
the page. The browser player does not write battery saves to disk or sync
the Mac library.

## Control a game from JavaScript

The ES module also works without the player UI. Given a local File named
`file`, try three moves from one frame and run the first choice.

```js
import {Bloodnes} from './core.mjs';

const module = await WebAssembly.compileStreaming(fetch('./bloodnes.wasm'));
const nes = new Bloodnes(module, new Uint8Array(await file.arrayBuffer()));
const paths = [[[30, 128, 0]], [[30, 129, 0]], [[30, 0, 0]]];
const watch = [0, 1, 2];
const choices = nes.request({op: 'predict', paths, watch});
const actual = nes.request({op: 'run', moves: paths[0], watch});
console.log(choices[0].watched, actual.watched);
nes.close();
```

The optional constructor setting `lxa` selects the CPU behavior for opcode
`$AB`. With `'auto'` (the default), a snapshot can restore either CPU model.
An explicit `'EE'` or `'FF'` rejects snapshots saved under the other model.

Each move is `[frames, player1, player2]`. The [agent guide](agents.md)
covers button masks, RAM watches, breakpoints, prediction and checkpoints.
The browser API is synchronous. Use a worker for long searches. Check the
response for an `error` property. The response buffer is 1 MiB.

For real-time use, `nes.frame(p1 | (p2 << 8))` returns the number of
samples in `nes.pcm`, a signed 16-bit mono buffer at 48 kHz. Read
`nes.pixels` for the 256×240 RGBA frame. Copy these views if retaining
them across calls. `nes.ram().slice()` copies the 2 KiB internal RAM.
`nes.movie(bytes)` plays a recording with one pad pair per controller latch.
Rewind, restored slots and states exported while it plays bring back its position.
Loading a movie starts it from the first pair with a new rewind history, so in
a new session call `nes.movie` before you import a state.
Each instance has its own memory and console. See the [player](../web/player.mjs)
and [Chrome test](../tests/wasm_browser.py) for working examples.

## Verification

The initial Apple M5 Max run used Chrome 159 and Node 24.24.0. The same
Wasm module ran in both. The library and diagnostic sweeps ran in Node.
Chrome exercised the actual player controls and replayed the two Mario
movies through the browser module with video and audio generation.
The library totals include a follow-up Node run for three more US cartridges.

| Check | Result |
| --- | --- |
| [Super Mario Bros. recordings](top-ten.md) in Chrome | Warpless rescue in 67,566 frames across 32 stages and warp rescue in 18,317 frames. Both matched the full eight-byte-per-frame RAM trace and final reference checksums. |
| [Reviewed endings](../tests/endings.json) | 33/33 matched, including the maximum-score Mario rescue |
| [Native comparison](../tests/wasm_library.py) | 1,308 matching 360-frame runs and nine shared rejections across 1,317 local files |
| Game library startup | 738/738 reached 3,602 frames |
| Checkpoint migration and replay | 738/738 games across 23 mapper IDs, plus 42 generated board fixtures |
| [Licensed cartridge configurations](compatibility.md) | 652 NTSC and 22 PAL cases replayed. 453 catalog cases were unavailable. |
| Regional gameplay | 25/25 PAL and 4/4 NTSC action checks |
| AccuracyCoin | 147/147, plus 143/143 standalone tests |
| Cartridge memory and Konami chips | 35/35 Holy Mapperel and 9/9 VRC tests |
| CPU and diagnostics | 8,991 matching nestest boundaries, 162 extended passes and four DMC probes |

The 360-frame comparison checks the PC, cycle count, RAM and picture
checksums, PNG output, test status and halt flag. Both builds rejected
three VRC7 audio probes and six MMC5 RAM-size probes. Three MMC3 revision
tests require the same explicit board selection as the native runner.
The split and combined diagnostic counts overlap. A short run, or agreement
with native Bloodnes, does not establish full-game or physical-console accuracy.

## Speed

We tested the same [50 games](speed.md) as the native benchmark in
headless Chrome 159 on an Apple M5 Max connected to AC power. Each FPS
figure is the geometric mean of 50 per-game medians.

| Emulator | Chrome FPS | Games with higher FPS |
| --- | ---: | ---: |
| Bloodnes WebAssembly | **6,071** | **36/50** |
| JSNES 3.1.0 | 4,939 | 14/50 |

Bloodnes delivered **23% more FPS** overall. Its largest lead came on
*Castlevania III* (2,886 vs. 204 FPS). JSNES had its largest relative
lead on *Gradius* (6,948 vs. 4,340 FPS). Bloodnes improved on all 50
games compared with the [previous build](speed.md#before-and-after),
rising from 2,890 to 6,071 FPS. Both cores repeated the same video
checksums and audio sample counts as in their previous runs.

The [Chrome benchmark](../tests/browser_bench.py) uses a new page per game,
two warmups and four timed runs of 1,500 frames per core. It alternates
order, takes the median for each game and starts each run from a new instance.
Both cores generate 256×240 video and 48 kHz sound from the same controller
bytes. After timing, an idle run checks that the scripted input changed the
sampled video on each core. The benchmark also checks for repeatable video
checksums and audio sample counts across all six scripted runs.
Timings exclude module compilation, disk access, Canvas painting and
speaker playback. The players can reach different game states and use different
audio channels. These are throughput measurements on a single machine.
The [raw Chrome results](browser-rates.json) list each core's results in
the same order as the game names. The two cores use different pixel formats.

A separate [12-game run](wasm.csv) used the
[performance suite](performance.md) with six alternating trials and included
process startup. Native Bloodnes averaged **4,223 FPS** and Wasm in Node
averaged **2,474 FPS** by geometric mean of game medians. Every game matched
on the sampled RGB hash, sample count and a separate rolling hash of all PCM
samples. The browser and command-line runs use different timing methods.

## Reproduce the runs

Build both targets, install Node and Chrome, and use the local diagnostics
and controller recordings described in the [testing guide](testing.md).
Use absolute paths for `GAMES` (game folder) and `BLOODNES_ROMS`
(parent directory containing the diagnostic sets). Staged test runners
use a temporary directory and leave the native executable alone.

```sh
./dev build
./dev web
uv run tests/wasm_browser.py "$GAMES"
python3 tests/wasm_library.py "$BLOODNES_ROMS"
python3 tests/cartridges.py "$GAMES" --frames 1800 --start --require-all --exe tests/wasm.mjs
python3 tests/states.py "$GAMES" --reference tests/wasm.mjs
python3 tests/wasm_suite.py compatibility.py "$GAMES" --output "$PWD/.cache/web-cases.json"
python3 tests/wasm_suite.py protocol.py
python3 tests/wasm_suite.py states.py "$GAMES"
python3 tests/wasm_suite.py diagnostics.py --extended
python3 tests/wasm_suite.py library.py --retry-frames 3600
python3 tests/wasm_suite.py mapperel.py
python3 tests/wasm_suite.py vrc.py
python3 tests/wasm_suite.py pal_play.py "$GAMES"
python3 tests/wasm_suite.py pal_play.py "$GAMES" --region ntsc
python3 tests/wasm_suite.py endings.py "$GAMES"
```

Use the [JSNES setup](jsnes.md#reproduce-the-comparison) and point `GAMES`
at your local [50-game suite](testing.md#readme-comparison).

```sh
uv run tests/browser_bench.py "$JSNES" --suite "$GAMES" --output .cache/browser-rates.json
```

To repeat the separate Node comparison, set the [game variables](testing.md#readme-comparison).
The last eight variables follow the order in [the 12-game results](wasm.csv).

```sh
set -- "$ZELDA" "$MEGAMAN" --pair "$SMB3" "$MEGAMAN3" --pair "$SMB" "$CONTRA" \
  --pair "$CASTLEVANIA" "$METROID" --pair "$BATTLETOADS" "$KIRBY" --pair "$GAIDEN" "$GRADIUS" \
  --frames 1500 --native-video --reference tests/wasm.mjs
python3 tests/compare.py "$@" --check-pcm --trials 1
python3 tests/compare.py "$@" --trials 6 --output .cache/wasm-rates.json
```
