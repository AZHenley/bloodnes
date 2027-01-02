<h1 align="center"><img src="docs/assets/bloodnes.svg" alt="Bloodnes" width="960"></h1>

<p align="center">
  <strong>An NES emulator written in <a href="https://github.com/anomalyco/blood">Blood</a> for players, speedrunners and AI agents.</strong>
</p>

<p align="center">
  <a href="#build-and-play">Play</a> ·
  <a href="#try-three-moves-from-one-frame">Try the agent demo</a> ·
  <a href="docs/agents.md#connect-an-mcp-client">Connect via MCP</a> ·
  <a href="#speed-and-compatibility">Head-to-head</a> ·
  <a href="docs/compatibility.md">Game coverage</a> ·
  <a href="docs/README.md">All guides</a>
</p>

Play with a keyboard or gamepad, rewind a missed jump, or record a run in
[race mode](docs/playing.md#race-mode). With Python or MCP, you can pause at
the same jump, try up to 64 input sequences, inspect the results and play
the one that lands.

Bloodnes implements the CPU, graphics, audio and cartridge hardware from
scratch in Blood. A [small C layer](host/desktop.c) connects the desktop
player to SDL3. The optional [Mac game library](host/mac/) uses SwiftUI.

## Speed and compatibility

Bloodnes was fastest on **31 of 50 games** and averaged **63,238 FPS**.
That's **18.9% more FPS than Lemurs** and **3.44× the FPS of FCEUmm**.
Bloodnes and Lemurs both passed **all 191 hardware and cartridge checks**.

| Emulator | Headless FPS | [Speed wins](docs/speed.md) | [AccuracyCoin](docs/testing.md#accuracy-checks) | [Cartridge memory](RESUME.md#holy-mapperel) | [Konami chips](RESUME.md#vrc2-and-vrc4) |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Bloodnes** | **63,238** | **31/50** | **147/147** | **35/35** | **9/9** |
| [Lemurs](docs/speed.md#lemurs) | 53,179 | 19/50 | **147/147** | **35/35** | **9/9** |
| FCEUmm | 18,388 | 0/50 | 75/147 | 21/35 | **9/9** |
| Nestopia | 4,448 | 0/50 | **147/147** | 26/35 | 1/9 |
| Mesen 2 | 920 | 0/50 | 143/147 | **35/35** | **9/9** |

In [headless Chrome](docs/web.md#speed), Bloodnes WebAssembly averaged
**28,812 FPS** against JSNES at **4,758 FPS** (6.06×), winning **50 of 50 games**.

We tested on an Apple M5 Max with video and audio enabled. Each speed win
goes to the highest median FPS for that game. We report the geometric mean
of those medians across [50 games](docs/speed.md), with ten native trials
and four browser trials of 1,500 frames per game.
All 31 native wins held up in [two further runs against Lemurs](docs/speed.md#lemurs).

**All 666 US retail games we tested** loaded and passed save-state replay
on desktop and WebAssembly. That covers [666 of 675 titles in our catalog](docs/cartridge-search.md).
In our [earlier playthroughs across 493 games](docs/playthroughs.md),
**114 games reached a reviewed ending** and **44 more met a match, race or score goal**.

[Builds and test method](docs/testing.md#readme-comparison) · [Results by game](docs/speed.md) · [Game replay coverage](docs/compatibility.md)

## Build and play

Tested on **macOS with Apple silicon**. Install the Xcode command line tools,
[Homebrew](https://brew.sh/) and [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25).
Make sure `blood` is on your `PATH`.

```sh
git clone https://github.com/AZHenley/bloodnes.git
cd bloodnes
brew install sdl3 pkg-config
./dev build
bin/bloodnes play "/path/to/game.nes"
```

Supply your own `.nes` file or [single-game ZIP](docs/playing.md#build-and-play).
On Mac, run `./dev library "/path/to/roms"` to open the [game library](docs/playing.md#game-library).
Browse favorites, resume any of ten save slots, configure both controllers,
adjust video, audio and speed, or [record a run and export MP4](docs/playing.md#recordings).

Use **arrows** to move, **X / Z** for A / B and **Return** for Start.
Press **Space** to pause, then **period** to step one frame. Hold **Backspace** to rewind.
Press **I** to toggle the [info panel](docs/playing.md#info-panel) with live FPS, playback state and controller inputs.
Press **C** to [search RAM, edit values and freeze cheats](docs/playing.md#memory-search-and-cheats).

[All controls and saves](docs/playing.md#controls) · [Supported hardware](docs/hardware.md) · [Headless commands](docs/playing.md#headless-commands)

### Play in a browser

The [WebAssembly player](docs/web.md) runs the same Blood core locally with
keyboard, gamepad, sound and save states. Run `./dev web` and serve `bin/web/`.

## Try three moves from one frame

After building, run the [Python demo](examples/branches.py). It creates its own test cartridge that copies controller buttons into RAM.

```sh
python3 examples/branches.py
```

```text
Left     RAM[$01] = 0x40
Right    RAM[$01] = 0x80
Right+A  RAM[$01] = 0x81
Played Right+A for 12 frames. Prediction matched.
```

The demo checks that `predict` leaves the emulator untouched, then runs the
input that sets both button bits. [Try it on your own game](docs/agents.md#agent-control)
or [explore a library with bots](docs/agents.md#explore-a-library-with-bots).

## What we've tested

| Check | Recorded result |
| --- | --- |
| [AccuracyCoin](docs/testing.md#accuracy-checks) | **147/147** hardware diagnostics passed in both CPU modes |
| [Licensed NES catalog](docs/compatibility.md) | All **674 tested** cartridge configurations completed extended replay (1,127 cataloged) |
| [Long playthroughs](docs/playthroughs.md) | **888 recordings** reproduced 33,524 checkpoints over 54.95 million frames, including known misses |
| [Optimization checks](docs/testing.md#verify-an-optimization) | WebAssembly matched the previous build on **75,000 frames**, **59,898,106 audio samples** and **250 save states** |

The [playthrough report](docs/top-ten.md) covers all 32 stages of a warpless
*Super Mario Bros.* run, 990 hits in *Duck Hunt* and recordings that still
fall out of sync. The catalog run lacked **453 cartridge configurations**. [Physical console timing](docs/speedrunning.md) needs further testing.

[Run the tests](docs/testing.md) · [Read the validation log](RESUME.md) · [Development plan](PLAN.md)
