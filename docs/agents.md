# Controlling Bloodnes with agents

[Bloodnes](../README.md) · [All guides](README.md)

[Python](#agent-control) · [MCP](#connect-an-mcp-client) · [Bot runs](#explore-a-library-with-bots)

[Build Bloodnes](playing.md#build-and-play), then run `python3 examples/branches.py`
from the repository root. The [example](../examples/branches.py) creates a temporary
controller test cartridge, tries three inputs and checks the live run against the
predicted result. It only needs the Python standard library.

## Agent control

Run `bin/bloodnes serve FILE` for newline-delimited JSON over standard IO.
The Python client owns one emulator process. To try it with your own game,
run `export ROM="/path/to/game.nes"` in your shell and start Python 3.9 or
newer from the repository root.

```python
import os
from tools.agent import Bloodnes

with Bloodnes(os.environ["ROM"]) as nes:
    nes.run([{"frames": 120}, {"frames": 2, "p1": "Start"}])
    nes.request("save", slot=0)
    paths = [[{"frames": 10, "p1": direction}] for direction in ("Left", "Right+A")]
    futures = nes.predict(paths, watch=[0, 1])
    assert nes.run(paths[0], watch=[0, 1]) == futures[0]
    nes.request("restore", slot=0)
```

Use `nes.image()` for PNG bytes, `nes.ram()` for internal RAM and
`nes.sprites()` for visible OAM entries. The wire format uses
`{"op":"run","moves":[[60,8,0]],"until":[10,256]}` to hold Start on
port one for up to 60 frames or until byte 10 changes. Use 0–255 in
place of 256 for equality. A run takes up to 256 steps and 3,600 frames.
Send a longer movie in several calls. Predictions share one 3,600-frame
budget across up to 64 paths of 256 steps each. Checkpoint slots 0–15
last for the session.

Use `end, data = nes.sample(steps, watch=[1, 2])` to collect these
addresses at **every** frame boundary. The returned bytes are in frame
order, with each row in watch order. The native `sample` operation returns
`end` and base64 `samples`. It advances the same timeline as `run` and
includes the frame that satisfied `until`. The MCP tool returns arrays of
bytes in `rows` and accepts up to 4,096 requested bytes per call.

### Accessories and multiplayer

The examples below use JSON. In Python, use `True` for `true`.

For a light gun, set `zapper` on each step in Python or MCP. For example,
`{"frames": 5, "zapper": {"x": 138, "y": 52, "trigger": true}}`.
Use x=0–255, y=0–239, or y=240 for off-screen. Keep the aim on the
target during the game's flash after releasing the trigger. The native
form is `[frames, pad1, 0, x, y, trigger]` with trigger 0 or 1.
Omit accessory and extra player fields for two standard controllers.
Run `python3 tests/lightgun.py "$DUCK_HUNT"` with a standalone US
cartridge to exercise Game A using sprite positions and off-screen controls.

To disconnect port two in Python or MCP, use
`{"frames": 60, "p1": "Right", "unplugged": true}`. The native
segment is `[60, 128, "unplugged"]`. Each segment selects its own devices.

For a Vaus paddle, supply `{"frames": 4, "paddle": {"position": 72, "fire": true}}`
in Python or MCP. The native form is `[frames, pad1, "paddle", position, fire]`
with fire 0 or 1. The emulator exposes 0–160 knob steps. Use 0–144 for the
normal bat. The extra travel models the raw wraparound range, including an
all-ones byte at 157 that can be mistaken for a disconnected device. The
conversion timer is approximate and samples the knob at the strobe.
Run `python3 tests/paddle.py "$ARKANOID"` with the standalone US cartridge.

For the [Four Score](https://www.nesdev.org/wiki/Four_Score), include
`p3` or `p4` on every connected step. For example,
`{"frames": 10, "p3": "A", "p4": "Left+B"}` presses buttons on both
extra controllers in Python or MCP. An empty string keeps the adapter
connected with all buttons on that controller released. The wire format
is `[frames, pad1, pad2, pad3, pad4]`. The adapter uses both ports.
The agent models the four-player serial reports. Desktop bindings
and adapter turbo switches are outside this mode. Run
`python3 tests/four_score.py "$ALLPADS"` with the local Allpads r8 diagnostic.

For the Power Pad, use `{"frames": 30, "mat": [2, 3]}` in Python or MCP.
An empty list releases all sensors. The wire format is
`[frames, pad1, 0, mask]` where bit 0 is sensor 1 and bit 11 is sensor 12.
Run `python3 tests/power_pad.py "$ATHLETIC_WORLD" "$DANCE_AEROBICS" "$TRACK_MEET"`
to compare motion and idle from identical machine states.

### Snapshots and rewind

For cross-process replay, write `nes.export_state()` to a binary file and
pass the bytes to `nes.import_state(data)` in another session. The JSON
operations are `export` and `import` with a base64 `state` field on import.
The native request limit is 1,100,000 bytes. States contain RAM and video, including
private gameplay data, and omit cartridge ROM. FDS states include full
mutable disk tracks. Keep them private. Format changes can invalidate
old states. After editing machine structs regenerate the codec using
`python3 tools/state_codec.py` and run `python3 tests/states.py`.

Enable rewind with `nes.request("history", frames=600)`, inspect capacity
and availability with `nes.request("history")`, and undo frames with
`nes.request("rewind", frames=30)`. Setting capacity (0–600) starts an empty
history. Agent sessions default to zero. Predictions leave it untouched.
Reset, CPU stepping, restore and import start a new history. Each retained
frame typically costs about 85 KB.
See [the validation log](../RESUME.md) for validation commands and remaining work.

## Connect an MCP client

Build the emulator first. With [uv](https://docs.astral.sh/uv/) installed,
the optional stdio server can run from any directory. It uses the
[Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk).
Use absolute paths in your client's server configuration.

```json
{
  "mcpServers": {
    "bloodnes": {
      "command": "uv",
      "args": ["run", "/path/to/bloodnes/tools/mcp_server.py", "/path/to/cartridge.nes"]
    }
  }
}
```

The cartridge is fixed at launch. Each server has its own live emulator,
RAM, and 16 in-memory checkpoints. No tool exposes file loading, saving
to disk, or shell commands. All numeric inputs are decimal.

| Tools | Use |
| --- | --- |
| `status`, `screen` | Inspect registers and checksums or capture the current PNG |
| `save`, `restore`, `reset` | Snapshot the console, revisit a branch or press reset |
| `history`, `rewind` | Retain a rolling window and undo committed frames |
| `sample` | Advance and record watched memory on each frame |
| `predict`, `run` | Compare input paths and commit a choice |
| `read`, `ram_diff` | Peek CPU bytes or find changes relative to a saved slot |
| `cpu` | Stop before a program counter or after a memory condition |
| `dmc_trace` | Predict sample channel activity without advancing the session |
| `sprites`, `tiles`, `palette` | Inspect OAM, physical nametable rows and palette bytes |

To hold buttons during instruction stepping, supply a single one-frame
input segment to the native `cpu` command. For example,
`{"op":"cpu","steps":30000,"pc":41203,"watch":[41203],"moves":[[1,128,"unplugged"]]}`
holds Right with port two disconnected until the breakpoint or instruction
limit, even across frame boundaries. The previous inputs are restored on
return. Repeat the segment on the next call to keep holding it.

The native JSON request `{"op":"pcm","frames":5}` and Python
`nes.pcm(5)` preview 1–30 frames with inputs held. The last step played
by `run` or `sample` stays pressed, including its accessory. Reset,
rewind, restore and import release it. The result contains signed
16-bit mono samples at 48 kHz. The preview leaves the live machine and
rewind history untouched. Headless play skips the output filter, so
allow a short settling interval when measuring levels.

To debug sample playback, call `dmc_trace` with `{"steps":50000,"limit":256}`.
The native JSON protocol takes the same fields with `"op":"dmc_trace"`.
The first event shows the current state. Following events record changes
to the DAC output, rate register, byte count, fetch address, sample buffer
occupancy, silence or IRQ flag. Each includes the absolute CPU cycle,
next PC, remaining bits and timer countdown. Sampling at instruction
boundaries can combine several changes into one event. The trace stops
at a CPU halt, the step budget (1 to 1,000,000) or the first omitted event
(`truncated`). The limit includes the initial event and ranges from 1 to
1,024. It defaults to 64 over MCP and 256 over native JSON.

Try saving slot 0, holding Right for 12 frames, and asking for increased
bytes in `ram_diff`. Restore slot 0 and use those addresses in `watch`
when predicting Left and Right. This can help identify player coordinates
without a game-specific memory map. Example `predict` arguments follow.

```json
{
  "paths": [
    [{"frames": 12, "p1": "Left"}],
    [{"frames": 12, "p1": "Right+A", "p2": "B"}]
  ],
  "watch": [0, 1, 2],
  "until": {"address": 1}
}
```

Omit `until` for fixed-duration runs. Add `value` to stop on equality.
Run `uv run tests/mcp_stdio.py` to exercise the tools with two clients
and a generated input probe.

## Explore a library with bots

Use a local directory of your own cartridges and a fresh output path for
each run. No game files or saves are written. Reports contain cartridge
hashes, inputs, registers and checksums. Keep them private.

```sh
mkdir -p .cache
python3 tests/explore.py "$GAMES" --output .cache/movies.jsonl
python3 tests/explore.py "$GAMES" --retry-review .cache/movies.jsonl --rounds 30 --frames 45 --output .cache/longer.jsonl
python3 tests/explore.py "$LIGHT_GUN_GAME" --device zapper --start-taps 2 --rounds 40 --frames 45 --output .cache/gun.jsonl
python3 tests/explore.py "$GAMES" --replay .cache/movies.jsonl --exe bin/bloodnes --output .cache/replayed.jsonl
```

Pass one ZIP, one NES file or a directory. Choose `--device pad` (default),
`two-pads`, `four-score`, `paddle`, `zapper` or `mat` during exploration. The Zapper policy samples
a sprite, center screen and random aim. The mat policy tries holds and
alternating footsteps. Use `--start-taps 2` to stop sending Start after
two attempts, which helps avoid pausing a game in progress. Try
`--warmup 510` to wait out a longer opening animation. Replays use the recorded controller data.

By default the bot waits 150 frames, then compares four paths per round for 12
rounds of 24 frames. It prioritizes reproducing CPU halts, periodically
taps Start, and explores outcomes that differ from waiting. It checks
each chosen prediction against live execution. It has no knowledge of
the game's goals. `EXPLORED` does not imply a level was reached.

* `REVIEW_SOLID` flags three consecutive single-color screens.
  `REVIEW_STATIC` means the last six sampled images matched.
  `REVIEW_NO_EFFECT` means no sampled choice changed the image or internal
  RAM relative to idle. Menus and unsupported controllers can cause either.
* `HALT` means the emulated CPU jammed. Verify the cartridge before
  diagnosing the emulator. `PREDICTION_MISMATCH` signals a reproducibility
  problem. Errors, timeouts, halts and divergent or missing replays return
  a nonzero exit code. Review flags alone do not.
* Replay sends the recorded inputs from power-on. It compares frame,
  cycles, PC, image and RAM checksums and halt state at each segment
  group. `first_difference` is the zero-based index of the first differing
  group. Use the same CPU model and an executable supporting Bloodnes
  JSON commands. A difference needs independent verification on hardware,
  a trusted reference, or a diagnostic before labeling it a regression.

If you have input movies from an earlier version, use `--rerecord` to
measure a specific reference build with exactly those inputs. It writes
fresh expectations to a separate file without checking the old scores.
The second command tests the candidate against those expectations.

```sh
python3 tests/explore.py "$GAMES" --exe "$OLD_BINARY" --rerecord .cache/movies.jsonl --output .cache/reference.jsonl
python3 tests/explore.py "$GAMES" --replay .cache/reference.jsonl --output .cache/candidate.jsonl
```

For deeper testing, use game-specific progress checks, record successful
paths and fork new searches from checkpoints. Run fixed movies again
after changes. Rerunning the search can choose a different path.

See [cross-core comparisons](testing.md#compare-bot-movies-across-cores) to replay the same inputs in other emulators.
