# Full-length playthroughs

We tried 752 distinct controller recordings on 400 games.
We reviewed endings in 91 games and match, race or score outcomes in 15 more.
We finished and lost matches in 5 other games.
Another 3 reached a milestone short of a full ending. Of the rest, 163 missed a target,
2 halted and 121 still need review.
We count each game once by its strongest observed outcome. A game with a
successful route can still have other routes that fail. These are selected
paths, including tool-assisted shortcuts and glitches.

- [Route log](../tests/playthroughs.csv) lists the observation, settings and
  cartridge and controller hashes. Numeric movie IDs refer to TASVideos
  publications, including earlier versions of current runs. Poll entries
  use the [NES hardware replay archive](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48).
  The legacy entries use the [original manifest](../tests/endings.json).
  “Alternate cartridge” flags a recording tried on a local copy of the
  same title when its original cartridge checksum could not be matched.
  The manifest pins the actual local payload. A miss can reflect a
  different program revision, region, initial state or controller timing.
- [US retail checklist](playthrough-coverage.csv) covers the 675 catalog
  labels and credits only matched game data. Several other tested images fall
  outside this set. Unrouted means a cartridge was available without a
  selected playthrough. Unavailable means no matching payload.
- [Checkpoints](../tests/route_checks.csv) record the CPU, RAM, picture and
  cumulative audio checks. These baselines come from Bloodnes itself.
  They help detect regressions. They cannot independently prove hardware accuracy.

## Four Score, Power Pad and Zapper

The long tests accept a second-port accessory as well as standard
controllers. The frame stream starts with a reset byte and a controller 1
mask. Power Pad frames append a 12-bit little-endian sensor mask in two
bytes. Zapper frames append three bytes for x, y and trigger. During the
neutral tail the mat is released and the gun points off-screen.
Four Score frames contain the reset flag and four controller masks in
player order. A release leaves the adapter connected.

- **The Uncanny X-Men.** The two-player run (tas2172) reached the
  congratulations message after Magneto. R.C. Pro-Am II (tas4909) used
  the fourth controller, reached the second track and ended up paused.
- **Wild Gunman.** Our Game A bot tried different trigger timings in
  the last four duels. It reached 999,900 after 80 wins. The title
  screen confirms the top score at frame 82,036. Moving the sensor off
  screen as soon as the last trigger press ended missed the flash and
  left the score at 991,100.

- **Stadium Events and World Class Track Meet.** Both tournament scripts
  beat six opponents in twelve races and displayed “You Are Champion!”
  with all six prizes. The original Stadium Events recording (tas4204)
  lost the first hurdles event on our cartridge. To get past it we tested
  168 stride patterns from the same starting position. The winning bot
  alternates the two sensors for sprints and holds one sensor for six of
  every seven frames for hurdles. The [fixed scripts](../tests/match_inputs.py)
  replay from power-on without reading RAM or restoring snapshots.
- **Athletic World.** The beginner course awarded a first-degree certificate.
  Other difficulty levels remain open.
- **Duck Hunt.** The [Game A bot](../tests/record_duck.py) hit 990 out of
  990 ducks, then hit one in round zero before Game Over. The runner
  regenerates the chosen shots and checks their hash before playing them
  linearly on a fresh emulator through frame 341,329. A separate run with
  `--repeat` compared full states after each round.

```sh
python3 tests/playthroughs.py "$GAMES" --route track001 --route track002
python3 tests/playthroughs.py "$GAMES" --route duckgame --route duel002
python3 tests/record_duck.py "$GAMES" --repeat
```

## Scripted matches

[Five controller scripts](../tests/match_inputs.py) play single matches
from power-on. These tests use the normal game controls. They confirm
the menus, play and postgame transition on the specific path tested.
Holding the pad neutral from frame 3,600 changed the picture at frame
5,400 in each match. A loss records a completed match separately from
a win, an emulator crash or an incomplete replay. These scripts all lost.

| Game | Result on screen | Frame |
| --- | --- | ---: |
| 10-Yard Fight | Game Over, 0–21 | 74,580 |
| Soccer | Time Up, USA 1–12 | 33,780 |
| Tecmo NBA Basketball | Time expired, Knicks 23–104 76ers | 62,040 |
| R.B.I. Baseball | Postgame report, California lost 0–10 | 23,400 |
| WCW World Championship Wrestling | Loser and Continue prompt | 37,800 |

Run `python3 tests/playthroughs.py "$GAMES" --route match001` to check
Soccer without downloading a recording. For script entries both input
hashes cover the controller bytes generated by the script.

## Whole-library controller tests

In a separate pass, all 735 local game files ran for 18,000 frames each
without a CPU halt. They contained 734 distinct payloads excluding the
16-byte header. The test simulates two Start taps per segment, then mixes
movement, jumps, repeated firing and menu selections. A controller script
can miss a prompt or pause a game. These files receive no completion credit.

43 files showed only one or two distinct pictures at ten sampled checkpoints.
We tried alternate inputs with two pads, a Power Pad or a Zapper. 32 showed
responsive, changing output, 10 ended with repeated pictures and one halted.
Replaying these choices reproduced all 43 traces including the halt.

**Super Spike V’Ball / Nintendo World Cup.** An incomplete local copy
(CRC32 `69da7649` without header) identifies as mapper 4 and contains
only 128 KiB each of program and graphics data. Pressing Start on both
pads for two frames after 350 idle frames halted the CPU at frame 370.
FCEUmm, Nestopia and Mesen 2 stopped changing system RAM around the same
time. Bloodnes warns on the affected file. The [mapper 47 board](https://www.nesdev.org/wiki/INES_Mapper_047)
uses twice as much data. The catalog image (CRC32 `407d6ffd`) passed
the same input, a first serve in volleyball and a ball movement test in soccer.

Use a new output directory. Investigation and replay return a nonzero status
on a halt. See `report.csv` and `probes.jsonl` in the local output directory.

```sh
python3 tests/library_soak.py "$GAMES" .cache/library --jobs 6
python3 tests/library_soak.py "$GAMES" .cache/library --investigate
python3 tests/explore.py "$GAMES" --replay .cache/library/probes.jsonl --output .cache/library/replay.jsonl
python3 tests/multicart_replay.py "$GAMES"
```

## Reproduce a route

Build with `./dev build`. Set `GAMES` to your cartridge directory.
The optional fetch flag downloads checksum-pinned controller recordings only.
Use a new output folder for each run. Without an output folder the runner
discards images and inputs after verification.

```sh
python3 tests/playthrough_report.py
python3 tests/survey_test.py
python3 tests/playthrough_checks.py
python3 tests/playthroughs.py "$GAMES" --route tas4946 --fetch --output .cache/battleship
python3 tests/playthroughs.py "$GAMES" --route tas2635 --fetch --output .cache/treasure
python3 tests/playthroughs.py "$GAMES" --jobs 6 --fetch
```

Each trace covers power-on through the input and a recorded neutral tail,
or stops at a halt. We sample every 1,800 frames, at the final input,
300 and 900 frames later if available, and at the end. PCM hashes cover
every generated sample through the checkpoint. The video CRC covers the
palette index buffer. Controller polls count consumed latch records in
poll mode only. A trim of 1 removes a neutral startup frame. A trim of
−1 adds one. For poll recordings, the unit is a controller latch, and
the stream hash includes the adjustment. Each latch supplies two pad
masks regardless of the number of latches per frame. The runner does not adjust timings in the middle of a run.

A MATCH means the trace repeated, including known misses. Use
`--require-goals` to return status 2 for lost matches, missed targets, unresolved routes or
a reproduced halt. This checks the recorded goal for each selected route.
A missing recording or changed checkpoint returns status 1.
A milestone such as the Tetris score cap is distinct from an ending.

## Findings to reproduce

- **Mega Man, tas2601.** The [game end glitch](https://tasvideos.org/2601M)
  reached the Wily epilogue and the closing credits. The input ends
  after 1,929 frames, so this run leaves most stages untested.
- **Gradius, tas711.** The ship cleared the final base and reached the
  congratulations screen at frame 41,400. The game then started its next
  loop. We count the first complete trip through all stages once.

- **Uninvited.** The original test (tas1152) missed the ending despite
  matching both reference cores at every sampled picture. A different
  recording (tas382) reached The End with a portrait and heart at frame
  33,716 and matched both reference cores at all 22 checkpoints. Both
  runs remain in the regression suite.
- **Battletoads, poll030.** Four neutral controller polls at startup
  brought the two-player warp recording to the Dark Queen's defeat and
  farewell at frame 42,216. This checks the warp route only.
- **Ninja Gaiden II, poll018.** The dialogue about Jaquio's defeat
  looked promising until the extended capture showed the title screen
  again. The scene was part of the opening. This route counts as a miss.

- **Metroid, poll013.** With no adjustment the same controller recording
  ended at the password screen. Two neutral latch records at startup
  reached the escape and mission success message at frame 41,400, followed
  by the credits. This is an adapted replay. Reproduce it with
  `python3 tests/playthroughs.py "$GAMES" --route poll013 --fetch`.

- **Bubble Bobble, tas1449.** The two-player warp route shows Happy End at
  frame 90,000, followed by a rescue message and staff credits. Puzznic
  (tas1939) shows All Rounds Cleared at 105,036 before returning to the
  title. Wizards & Warriors III (tas2867) needs extra idle time after
  the spiral sequence to see its epilogue at frame 70,200.
- **Pin-Bot, tas3624.** The [recorded goal](https://tasvideos.org/3624M)
  was to beat the highest default score. The replay reached name entry
  with 127,040 points in tenth place. Its trace matches but
  `--require-goals --route tas3624` returns 2.
- **Partial goals.** Fire ’n Ice (tas7438) displayed Final Round Clear
  on stage 15-10 of the [bonus levels](https://tasvideos.org/7438M).
  Ghosts ’n Goblins (tas7456) reached the illusion message after the
  first loop at frame 29,402, then returned to the graveyard. Neither
  counts as a complete game ending. A separate Fire ’n Ice route
  (tas2160) reached The End at frame 239,400 before the bonus invitation.
  Quattro Adventure (poll051) completed Boomerang Kid only.
- **Final Fantasy, tas4468.** This [game end glitch](https://tasvideos.org/4468M)
  uses reset shortly after boot. Its source cartridge SHA-1 differs from
  the local cataloged US copy. Without a startup adjustment the route
  stayed at name entry. Adding one neutral frame moved the reset to
  frame 4. The CPU halted 61 frames after the last input, at frame 5,860.
  Adding one through four initial idle frames caused the same delay to
  halt for zero, striped and all-ones RAM. With one extra frame, Nestopia
  and Mesen 2 stopped changing system RAM at 5,860 through 11,199.
  FCEUmm continued changing RAM. The cause remains unresolved. This does
  not establish a crash in normal gameplay.
- **Treasure Master, tas2635.** The untrimmed recording
  uses one connected pad. The CPU halted on frame 61,141 with PC 41204
  after visible corruption. Repeating with zeroed or striped RAM and
  connecting or disconnecting pad two gave the same halt frame.
  FCEUmm, Nestopia and Mesen 2 all stopped changing their 2 KiB system RAM
  after the transition to that frame through 69,462. We did not inspect
  the other CPUs' halt flags. Adding two idle frames reached the title
  screen instead. The underlying cause remains open.
- **Rambo, tas4216.** The original alignment produced a game over. Adding
  one neutral startup frame reached the final dialogue and The End.
  Ikari Warriors and Pugsley's Scavenger Hunt also reached their closing
  sequences after this adjustment. These are adapted recordings.
- **Battleship, tas4946.** The final Game Over screen followed a victory.
  Frame 390,450 shows a win in battle 8-5 and the game ending prompt.
- **Clash at Demonhead, tas2069.** The recording needed a longer neutral
  tail to reveal The End. The Terminator showed its mission success message
  before returning to the title. A final screenshot alone missed both.

## Compare independent cores

The [comparison log](route-comparisons.csv) covers 169 recordings across
132 games. Of 6,264 sampled pictures, 1,280 matched both cores, 1,753
matched only FCEUmm, 402 matched only Nestopia, 2,709 differed from both
and 120 were inconclusive. The sample includes 61 missed routes and
favors recordings with reviewed outcomes. Longer routes contribute more
samples. These totals do not estimate the percentage of games that work.

Bubble Bobble matched FCEUmm at all 56 checkpoints, including credits.
Puzznic matched it at all 63. The Karate Kid and Uninvited matched **both**
references at all 11 and 21 checkpoints respectively while missing their
goals. A recording can also drift early and give thousands of different
pictures from one changed input poll. Use `first_neither` to locate the
first sampled disagreement with both cores, then investigate earlier
frames before attributing it to a specific emulator.

With trusted Libretro builds, use the capture directory from a frame-based
run. This replays the original controller stream on each core, accounts for
the recorded startup adjustment when sampling, and reports the closest
color-boundary map within one frame. Solid images are inconclusive. Poll
streams, accessories, resets and known halts need a separate comparison. The standard
reference host uses two pads even for a recording with an empty second port.

```sh
uv run tests/route_compare.py "$GAMES" .cache/battleship --include "$HEADERS" \
  --core "$FCEUMM" --core "$NESTOPIA" --output .cache/battleship-cores.jsonl
python3 tests/route_evidence.py .cache/battleship-cores.jsonl
```

Pass FCEUmm first and Nestopia second. The two binary SHA-256 values for
the comparison log, in order, were

```text
11b97c93b521b24bf014238ded87247c4e532108514b8be8dab648290404a0a3
f8fddaa498df010c2220255d1cb0aad9188e2e7122c63e85922f5fbab93e5cef
```

The route parser uses a restricted set of controller formats. See
[FCEUX's FCM format reader](https://github.com/TASEmulators/fceux/blob/master/src/oldmovie.cpp)
for the historical event encoding and [TASVideos](https://tasvideos.org/Movies-NES)
for author and recording credits. No game, screenshot or input file is committed.
