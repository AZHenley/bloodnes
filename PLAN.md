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
| Desktop | [desktop.blood](src/desktop.blood) and [SDL3 host](host/desktop.c) |
| Agent control | [control.blood](src/control.blood), [Python client](tools/agent.py), [MCP server](tools/mcp_server.py) |
| Verification | Native tests in [src](src/) and external runners in [tests](tests/) |

## Desktop backlog

Ship these in small, independently testable increments. Keep the existing
command-line player and headless workflows available.

| Feature | First usable version | Follow-up |
| --- | --- | --- |
| Game library | Browse a local folder, search by title and launch NES or ZIP files | Favorites, recent games, artwork and playtime |
| Save state manager | Choose a slot, inspect it and save or load without losing the existing F5 checkpoint | Thumbnail gallery, timestamps and undo overwrite |
| Controller configuration | Remap both players and remember bindings | Profiles and turbo buttons |
| Video settings | Select scaling and filtering in the player | Palettes, overscan and CRT effects |
| Audio settings | Adjustable master volume and mute | Per-channel mixer |
| Speed controls | Quarter, half, normal, double, quadruple and unlimited speed | Custom rates and pitch correction |
| Input recording | Record and replay two controllers with a reproducible starting state | Timeline editing and accessory tracks |
| Video recording | Export gameplay with synchronized audio | Capture presets and instant clips |

## Core and compatibility work

- Reproduce [recordings that diverge](docs/top-ten.md) with matching cartridge
  revisions. Find the first differing frame or controller poll.
- Expand the [licensed catalog](docs/compatibility.md) and check gameplay
  beyond the current replay windows. Track [missing configurations](docs/cartridge-search.md) separately.
- Compare [timing](docs/speedrunning.md) and [peripheral behavior](docs/playing.md#port-two-accessories)
  against physical consoles, including [PAL hardware](docs/hardware.md#regional-timing).
- Profile [hot loops](docs/performance.md) and verify the same inputs produce
  the same picture, audio and machine state after optimization.

## Checking a change

After [building](README.md#build-and-play), run `./dev test` and
`python3 tests/protocol.py`. Add a focused regression test for the affected
behavior. See [testing and benchmarking](docs/testing.md) for longer runs.
Record the revision, inputs, expected result and observed result, including
failures. Keep cartridge files, saves, captures and private paths out of Git.
