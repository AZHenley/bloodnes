# Full-length playthroughs

We tried 369 distinct controller recordings on 284 games.
We reviewed endings in 60 games and match, race or score outcomes in 8 more.
Another 2 reached a milestone short of a full ending. Of the rest, 104 missed a target,
1 halted and 109 still need review.
We count each game once by its strongest observed outcome. A game with a
successful route can still have other routes that fail. These are selected
paths, including tool-assisted shortcuts and glitches.

- [Route log](../tests/playthroughs.csv) lists the observation, settings and
  cartridge and controller hashes. Numeric movie IDs refer to TASVideos
  publications. The legacy entries use the [original manifest](../tests/endings.json).
- [US retail checklist](playthrough-coverage.csv) covers the 675 catalog
  labels and credits only matched game data. Several other tested images fall
  outside this set. Unrouted means a cartridge was available without a
  selected playthrough. Unavailable means no matching payload.
- [Checkpoints](../tests/route_checks.csv) record the CPU, RAM, picture and
  cumulative audio checks. These baselines come from Bloodnes itself.
  They help detect regressions. They cannot independently prove hardware accuracy.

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
−1 adds one. The runner does not adjust timings in the middle of a run.

A MATCH means the trace repeated, including known misses. Use
`--require-goals` to return status 2 for missed targets, unresolved routes or
a reproduced halt. This checks the recorded goal for each selected route. A missing recording or changed checkpoint returns status 1.
A milestone such as the Tetris score cap is distinct from an ending.

## Findings to reproduce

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
  counts as a complete game ending.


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

With trusted Libretro builds, use the capture directory from a frame-based
run. This replays the original controller stream on each core, accounts for
the recorded startup adjustment when sampling, and reports the closest
color-boundary map within one frame. Solid images are inconclusive. Poll
streams, resets and known halts need a separate comparison. The standard
reference host uses two pads even for a recording with an empty second port.

```sh
uv run tests/route_compare.py "$GAMES" .cache/battleship --include "$HEADERS" \
  --core "$FCEUMM" --core "$NESTOPIA" --output .cache/battleship-cores.jsonl
```

The route parser uses a restricted set of controller formats. See
[FCEUX's FCM format reader](https://github.com/TASEmulators/fceux/blob/master/src/oldmovie.cpp)
for the historical event encoding and [TASVideos](https://tasvideos.org/Movies-NES)
for author and recording credits. No game, screenshot or input file is committed.
