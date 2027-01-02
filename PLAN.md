# Bloodnes development plan

[Getting started](README.md#build-and-play) · [Guides](docs/README.md) · [Validation log](RESUME.md)

Bloodnes implements NES hardware independently in Blood. Use published
hardware behavior, test cartridges and repeatable input recordings to check
changes. Keep other emulators as independent comparisons.

## Where to start

| Area | Files |
| --- | --- |
| CPU, bus and timing | [cpu.blood](src/cpu.blood), [bus.blood](src/bus.blood), [wait.blood](src/wait.blood) |
| Graphics and sound | [video.blood](src/video.blood), [display.blood](src/display.blood), [audio.blood](src/audio.blood) |
| Cartridges | [board.blood](src/board.blood) and individual mapper files in [src](src/) |
| Desktop | [desktop.blood](src/desktop.blood), [SDL3 host](host/desktop.c), [Mac library](host/mac/) and [video exporter](tools/video.py) |
| Agent control | [control.blood](src/control.blood), [Python client](tools/agent.py), [MCP server](tools/mcp_server.py) |
| Verification | Native tests in [src](src/) and external runners in [tests](tests/) |

## Desktop backlog

The [Mac library](docs/playing.md#game-library) launches the same Blood player
as the CLI. The first versions below have [desktop tests](docs/testing.md#desktop-features).

| Feature | Available now | Follow-up |
| --- | --- | --- |
| Game library | Browse one folder, search, star favorites, see recent games and launch NES or ZIP files | Multiple folders, artwork and playtime |
| Save state manager | Ten slots per game, previews, timestamps and resume | Undo overwrite and named saves |
| Controller configuration | Remap both players' keyboard and gamepad buttons and remember bindings | Profiles and turbo buttons |
| Video settings | Smooth or nearest filtering, integer scaling and info panel | Palettes, overscan and CRT effects |
| Audio settings | Adjustable master volume and mute | Per-channel mixer |
| Speed controls | Quarter, half, normal, double, quadruple and unlimited speed | Custom rates and pitch correction |
| Input recording | Record and replay both controllers from power-on | Save-state starts, timeline editing and accessory tracks |
| Video recording | Record a session or export an input movie to MP4 with audio | Capture presets and instant clips |

## Core and compatibility work

- Reproduce [recordings that diverge](docs/top-ten.md) with matching cartridge
  revisions. Find the first differing frame or controller poll.
- Expand the [licensed catalog](docs/compatibility.md) and check gameplay
  beyond the current replay windows. Track [missing configurations](docs/cartridge-search.md) separately.
- Compare [timing](docs/speedrunning.md) and [peripheral behavior](docs/playing.md#port-two-accessories)
  against physical consoles, including [PAL hardware](docs/hardware.md#regional-timing).

## Performance backlog

1. Reproduce the [Lemurs comparison in PR #97](https://github.com/alkemdotdev/lemurs/pull/97)
   on one machine. Match cartridge revisions, recordings, frame counts and
   RGB and audio output. Measure one game per core and concurrent games
   separately. Check how much time each benchmark adapter spends copying
   output or checking RAM.
2. Profile [Bloodnes](docs/performance.md) against Lemurs, QuickNES and
   FCEUmm. With [CPU and tile batching](docs/performance.md#running-to-the-next-device-event)
   in place, measure how much time remains in sprite evaluation, background
   drawing and RGB conversion after [longer runs and RGB row reuse](docs/performance.md#extending-cpu-runs-across-scanlines).
   Try caching painted tiles and measuring the cost of audio mixing independently.
3. Check frame output, audio, interrupt timing and machine state against
   the unoptimized path. Rerun the 50-game suite, diagnostics and timing
   fuzz tests before keeping a speedup.

## Checking a change

After [building](README.md#build-and-play), run `./dev test` and
`python3 tests/protocol.py`. Add a focused regression test for the affected
behavior. See [testing and benchmarking](docs/testing.md) for longer runs.
Record the revision, inputs, expected result and observed result, including
failures. Keep cartridge files, saves, captures and private paths out of Git.
