# PAL gameplay checks

The 19 locally available PAL cartridge payloads also appear in NTSC
catalog entries. This test selects PAL timing explicitly and uses the
catalog runner's cartridge identification rules. No ROM is included.

```sh
python3 tests/pal_play.py "$GAMES" --screens .cache/pal-review --movies .cache/pal-movies
```

The December 31 run passed **20 checks across 19 games**. Each of the
15 standard-controller cases and four fixed light-gun cases starts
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

## Compare the standard-controller scenes

Use a fresh movie directory for each export. Trusted libretro cores
and the header directory are required for the comparisons.

```sh
for side in action control
do
  uv run tests/differential.py "$GAMES" ".cache/pal-movies/$side.jsonl" \
    --include "$HEADERS" --core "$FCEUMM" --core "$NESTOPIA" --pal \
    --output ".cache/pal-movies/$side-results.jsonl"
done
```

Of 30 final pictures, 14 matched FCEUmm and 23 matched Nestopia
on the locations of color changes within two frames. The reference
cores agreed on 12 pictures. Bloodnes matched both on all 12.
Five pictures matched neither core exactly. These came from Ice Climber,
Donkey Kong 3 and Gyromite. The comparison does not assess color
accuracy, light-gun timing or untested gameplay. The reviewed CRCs
were recorded on Bloodnes and can detect later regressions. Physical
console captures are still needed to settle the differences.
