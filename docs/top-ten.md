# Ten best-selling NES games

We used [worldwide sales and shipments](https://en.wikipedia.org/wiki/List_of_best-selling_Nintendo_Entertainment_System_video_games#Games),
including bundled games, as a proxy for popularity. The tests use local
NTSC cartridges. Eight titles reached at least one reviewed outcome.
Six have unresolved recording paths, including four of those eight.

| Game | What Bloodnes reproduced | Open question |
| --- | --- | --- |
| Super Mario Bros. | Both [warp](https://tasvideos.org/1715M) and [warpless](https://tasvideos.org/3728M) rescues, all 32 warpless stages and a maximum-score rescue | FCEUmm's warpless path differs in 3-1 |
| Duck Hunt | Game A, 990 hits in 99 rounds, [round zero](https://www.guinnessworldrecords.com/world-records/89265-highest-level-achievable-on-duck-hunt-nes), one more hit and Game Over | Physical Zapper and CRT response |
| Super Mario Bros. 3 | [Warp route](https://tasvideos.org/3922M) via the archive's BK2, 18 scenes, all world and area changes, rescue with 99 lives | Original FM2 and the archive's R08 do not sync on Rev A |
| Tetris | [B 19-5](https://tasvideos.org/4210M) cleared with 39,200, [A](https://tasvideos.org/4853M) reached 999,999 at 172 lines, [BAXTER](https://tasvideos.org/1502M) scored 10,421 | Other modes and long games beyond the score cap |
| Super Mario Bros. 2 | All three routes reached 1-2 and then the continue menu | [1724M](https://tasvideos.org/1724M), [3640M](https://tasvideos.org/3640M) and [6366M](https://tasvideos.org/6366M) were made on PRG0, local cartridge is PRG1 |
| The Legend of Zelda | [1685M](https://tasvideos.org/1685M) collected eight pieces, entered Level 9 and reached rescue at frame 82,222 on Rev A | Three additional Rev A routes stalled |
| Dr. Mario | [4058M](https://tasvideos.org/4058M) cleared level 0 on Rev A. Adding one neutral frame before each reset cleared 0–4 | PRG0 replay uses 20 soft resets and a virus removal glitch |
| Zelda II | [Warpless](https://tasvideos.org/3254M), six crystal placements, Triforce at frame 164,282 and Zelda awake at 166,682 | Remaining paths and physical timing |
| Excitebike | First place and [all six published times](https://tasvideos.org/1348M) with the archive’s R08 at dot 26, odd parity | The original FM2 still returns to track selection |
| Golf | [18 holes in 32 strokes](https://tasvideos.org/3445M), 40 under par, 1,971 controller latches | The companion frame-based BK2 stalled on hole 12 |

The Excitebike test replays 19,797 controller polls. It also checks the
frame-based conversion against every poll, reads the time and ranking
from each results screen, and checks final RAM and video. The times in
order are 36.19, 37.84, 38.67, 41.96, 41.00 and 31.34 seconds. This
recording needs a [different startup alignment](hardware.md#cpu-and-power-on-settings)
from the default. At the default alignment the R08 returns to the title.

## Reproduction

Build with `./dev build`. Set `GAMES` to the local cartridge directory.
The fetch flag retrieves checksum-pinned controller data. No game data
is included. Omit it to use the cached recordings offline.

```sh
python3 tests/top_ten.py "$GAMES" --fetch --jobs 4
python3 tests/top_ten.py "$GAMES" --game excitebike
python3 tests/top_ten.py "$GAMES" --game duck --repeat-duck
python3 tests/top_ten.py "$GAMES" --game zelda --game smb3 --require-all
python3 tests/endings.py "$GAMES" --jobs 6 --fetch
```

The runner reports whether each test reproduced a reviewed outcome,
ran a diagnostic only, or failed. The stricter flag also returns 2
for known unresolved paths in the selected tests. The separate ending
suite checks 33 reviewed recordings across 24 titles. It excludes
diagnostic failures. A matching outcome verifies the named goal.
Local frame, RAM and picture checksums guard against regressions.
No physical NES was connected during these tests.

Duck Hunt uses a bot with prediction and restore. The second console
instance plays the committed shots straight through and must match the
serialized state after each round. The [console player's account](https://www.youtube.com/watch?v=sWfoUmCf0OI)
describes a hit after rollover. No controller trace was available for that
attempt. The local bot's displayed final score was 667,800 and it returned
to the title at frame 341,329.

The [front-loader archive](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48)
provides separate poll-based R08 and frame-based BK2 files. Golf's R08
reached the scorecard with all $FF startup RAM, as specified in the BK2
settings. Recording the BK2 as controller latches first differs from the
R08 at latch 1,164. The frame input produces 4,476 latches here.
For Mario 3 the BK2 drops an initial neutral frame and inserts neutral
frames during the airship pause and at the end. The test compares those
differences and plays the archived BK2 unchanged. See the [polling
experiment](speedrunning.md#super-mario-bros-3-polling). Tetris uses a
single neutral startup trim in all three cases. Its B 19-5 path also
applies the initial reset before gameplay.

## Frame comparisons

Set `HEADERS` to the directory with libretro.h and use trusted local core
libraries. These tests look at specific bytes of CPU RAM. The references
and Bloodnes can sample RAM at different points in a picture.

```sh
python3 tests/record_trace.py "$GAMES" --include "$HEADERS" --core "$FCEUMM"
python3 tests/record_smb1.py "$GAMES" --include "$HEADERS" --fceumm "$FCEUMM"
python3 tests/record_zelda2.py "$GAMES" --include "$HEADERS" --core "$FCEUMM" --core "$NESTOPIA"
```

For the tool-assisted routes FCEUmm receives opposite directions when
recorded. The two Mario 1 movies retain their original first neutral frame
on FCEUmm and omit it on Bloodnes. The eight watched bytes agreed on
18,314 of 18,317 warp frames. The first post-startup disagreement in
the warpless run occurred on frame 17,408. Both Bloodnes paths reached
rescue. For Zelda II both reference cores matched all six crystal placements
on frames 41,317, 56,416, 71,101, 96,180, 119,369 and 138,899.

The remaining comparisons use unshifted input and include startup
differences. The fourth column is the first differing sample after the
first 120 frames. Mario 2 watches eight bytes and Zelda watches eleven.

| Recording | Frames | All watched bytes match FCEUmm | First after 120 |
| --- | ---: | ---: | --- |
| Mario 2 1724M | 27,715 | 27,712 | None |
| Mario 2 3640M | 30,099 | 30,096 | None |
| Mario 2 6366M | 66,221 | 66,218 | None |
| Zelda [4715M](https://tasvideos.org/4715M) | 89,472 | 28,130 | 28,126 at $0084 |
| Zelda [4767M](https://tasvideos.org/4767M) | 114,913 | 40,284 | 40,295 at $0084 |
| Zelda [5187M](https://tasvideos.org/5187M) | 136,743 | 136,733 | None |

The two emulators can agree and still fail a recording. For example,
both reached the continue menu in Mario 2. The next useful comparison
would be the same recordings on the matching earlier cartridge revisions.
The missing retail payload CRC32 values in the catalog are 57AC67AF for
Mario 2, A0B0B742 for Mario 3, 198C2F41 for Dr. Mario and 3FE272FB for
Zelda. These exclude the 16-byte iNES header. The three unresolved
Zelda runs already target the local revision.
