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
