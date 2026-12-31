# Regional gameplay checks

The runner verifies 25 PAL gameplay outcomes across all 22 locally
matched PAL cases. The NTSC suite adds four checks on three cartridges.
Baseball and Popeye share program and graphics chips between regions.
The two multicarts have different games and hardware. The manifest for
each timing selects files by payload SHA-1. No ROM is included.

```sh
python3 tests/pal_play.py "$GAMES" --screens .cache/pal-review --movies .cache/pal-movies
python3 tests/pal_play.py "$GAMES" --region ntsc --screens .cache/ntsc-review --movies .cache/ntsc-movies
```

The December 31 run passed **25 PAL and four NTSC checks**. Each of the
24 standard-controller cases and four fixed light-gun cases starts
from power-on. At a known point the agent saves a snapshot and predicts
two paths of equal duration. It executes both, checks the picture
against the reviewed raw video CRC for each path and repeats the action
after the control branch. The final serialized state must reproduce
exactly. The optional screenshots are numbered in manifest order.

Examples include the first 100-point stomp in Super Mario Bros., a
100-point spray shot in Donkey Kong 3, a serve toss in Volleyball and
lowering the blue pillars in Gyromite through controller two. Stack-Up
uses Direct mode. These checks exercise the software with controller
input. They do not verify physical R.O.B. behavior.

Wild Gunman checks a duel win against a loss. Hogan's Alley separately
checks a 1,000-point hit and a civilian penalty. Gumshoe checks a jump.
The control fires offscreen at the same time. The twentieth check runs
the adaptive Duck Hunt agent with ten aimed hits and ten offscreen
controls in round one.

The nine new paths exercise both regional versions of Baseball and Popeye
and all five selections across the two multicarts. They cover a pitch,
a swing, walking left, a serve toss, both World Cup kickoffs, a jump in
World 1-1 and a Tetris soft drop. Each starts from power-on so the test
also exercises menu selection and switching cartridge banks.

## Compare the standard-controller scenes

Use a fresh movie directory for each export. Trusted libretro cores
and the header directory are required for the comparisons.

```sh
for side in action control
do
  uv run tests/differential.py "$GAMES" ".cache/pal-movies/$side.jsonl" \
    --include "$HEADERS" --core "$FCEUMM" --core "$NESTOPIA" --pal \
    --output ".cache/pal-movies/$side-results.jsonl"
  uv run tests/differential.py "$GAMES" ".cache/ntsc-movies/$side.jsonl" \
    --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" \
    --output ".cache/ntsc-movies/$side-results.jsonl"
done
```

The comparisons cover final pictures on both branches. A match requires
identical locations of color changes within two frames.

| Region | Pictures | First reference | Nestopia | At least one | References agree |
| --- | ---: | ---: | ---: | ---: | ---: |
| PAL | 40 | 20 FCEUmm | 31 | 33 | 19 |
| NTSC | 8 | 5 Mesen 2 | 7 | 7 | 6 |

The reviewed checksums come from Bloodnes. They detect future changes
but cannot establish hardware accuracy. In particular, the PAL World Cup
kickoff differs from both references. The short Popeye walk matches
Nestopia in both regions, while a longer input sequence diverges.
These checks do not measure color accuracy or light-gun timing.

## Investigating a mismatch

Use `--scan FIRST LAST` on a single exported movie to compare every
frame around a suspect input. In the extended PAL Popeye movie from
`tests/soak_movies.py`, both references matched the edge map on frames
619 through 678. At frame 679 the opponent faces the opposite way.
The difference persists through frame 738. A separate experiment varied
the initial idle period from 144 through 192 frames, tapped Start for two
frames, then released the pad for 517 frames. At that checkpoint the
two reference emulators agreed in 29 of 49 trials. Bloodnes matched
both in 13. The experiment does not establish hardware behavior.

On the PAL multicart World Cup action path, Bloodnes matched Nestopia at
frame 1149. At frame 1150, 2.33% of edges differed from FCEUmm and 2.23%
from Nestopia. The references themselves differed by 0.11%. The full
1031–1150 scan shows intermittent differences even before kickoff.
These additional samples are excluded from the catalog totals.
