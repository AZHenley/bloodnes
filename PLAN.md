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

## Open work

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
