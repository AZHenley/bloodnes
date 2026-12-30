# Bloodnes

An independent NES emulator in Blood. In development. See [the plan](PLAN.md).

Use Blood 0.0.25 on PATH, then run `./dev test`, `./dev build` and
`bin/bloodnes info path/to/file.nes`. A ZIP with a single stored or deflated
cartridge as the first local entry also works.

Install SDL3 and pkg-config before building. On Apple silicon use
`brew install sdl3 pkg-config`. Start desktop play with `bin/bloodnes play
path/to/file.zip`. Arrow keys move, X and Z map to A and B, right Shift
selects and Return starts. Space pauses, period advances a frame, Tab
fast-forwards, M mutes, F11 toggles fullscreen, F5/F8 save and restore in
memory, and Escape quits. Battery RAM is saved to `<rom-path>.sav` at exit.

## Agent control

Run `bin/bloodnes serve FILE` for newline-delimited JSON over standard IO.
The Python client owns one emulator process. For example, from the repo root
with `rom` set to your cartridge path in Python 3.9 or newer, try

```python
from tools.agent import Bloodnes

with Bloodnes(rom) as nes:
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
place of 256 for equality. Predictions share a 3,600 frame budget across
up to 64 paths. Checkpoint slots 0–15 last for the session.
See [the handoff](RESUME.md) for validation commands and remaining work.
