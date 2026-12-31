# Super Mario Bros. timing checks

Build with `./dev build` and point the runner at a directory containing
the NTSC World cartridge, either loose or in a single-game ZIP. The
runner selects by cartridge SHA-256. It never downloads a game. The first
command downloads missing controller recordings and verifies their hashes.
Omit `--fetch` to run offline.

```sh
python3 tests/speedrun.py "$GAMES" --fetch
uv run tests/speedrun.py "$GAMES" --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA"
```

The second command adds Libretro comparisons. Use trusted local libraries
and the directory containing libretro.h. Each core starts from power-on.
The comparison checks every horizontal and vertical color boundary at
the same frame number. A solid picture is inconclusive and fails the
check. Color values, sound and display latency need separate tests.

## Standard D-pad

| Experiment | Expected result | Frames compared per core |
| --- | --- | ---: |
| World 1-1, first enemy | Jump on 437–443 to stomp, 444–451 to clear, 452–458 to die | 22 × 91 |
| World 1-1, flagpole glitch | Left+A on 1,297 succeeds and either neighbor misses | 3 × 111 |

The first experiment starts from one snapshot, predicts all 22 outcomes,
checks that prediction left the state intact and executes each branch.
The second adapts HappyLee's [tool-assisted warp route](https://tasvideos.org/1715M).
Two accelerations use Right+B and short Left taps to reach the required
position without opposing directions. A one-frame Left+A input replaces
the button mask at the selected frame. Only the middle case enters 1-2
on frame 1,943. All 2,335 edge maps matched each of Mesen2 and Nestopia
with zero frames of tolerance. These are scripted controller tests.

## Tool-assisted routes

The [warp route](https://tasvideos.org/1715M) and HappyLee and Mars608's
[warpless route](https://tasvideos.org/3728M) exercise 24 intermediate
states. Checks cover both warps, the World 8-2 and 5-1 flag finishes,
the 6-2 vine teleport, and both approaches to the final axe. Each check
includes coordinates, game state and a picture checksum. On the warp
route, moving the two-frame A press from frame 16,163 to either neighbor
makes Mario miss the 8-4 wall jump and fall below the pipe. Directions
remain unchanged in that experiment.

Frame numbers count completed Bloodnes frames after the existing one
neutral frame adjustment for each FM2 file. The raw routes include
opposing directions. They run through the agent and finish at the reviewed
rescue screens after 18,317 and 67,566 frames, including neutral tails.

The third test uses the [front-loader replay archive](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48)
and consumes one pair of controller samples per latch from power-on.
The [maximum score run](https://www.youtube.com/watch?v=ONA-rQgxt58)
by HappyLee, DaSmileKat, Kzwbz, Asumeh and Kosmic reaches the rescue
screen with a wrapped score of 000000 and 92 coins. Bloodnes consumes
poll 68,465 on frame 68,498. The archive reports hardware replay.
The last CPU cycle, RAM and image hashes in the test are local regression
values. We have no per-cycle hardware trace for these runs.

Passing these cases establishes repeatable outcomes on this cartridge.
Leaderboard eligibility is a separate decision for each community.
