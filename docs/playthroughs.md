# Full-length playthroughs

We tried 888 distinct controller recordings on 493 games.
We reviewed endings in 114 games and match, race or score outcomes in 44 more.
Other completed matches included 1 draw and 33 losses.
We recorded milestones in 17 games. The recordings missed their targets in
282 games and the CPU halted in 2.
We count each game once by its strongest observed outcome. A game with a
successful route can still have other routes that fail. These are selected
paths, including tool-assisted shortcuts and glitches.

- [Route log](../tests/playthroughs.csv) lists the observation, settings and
  cartridge and controller hashes. Numeric movie IDs refer to TASVideos
  publications, including earlier versions of current runs. An `s` prefix
  means a submission, including cancelled or rejected attempts. For example,
  `sub4550` uses [submission 4550](https://tasvideos.org/4550S). We record
  only what we observed locally. Poll entries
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

## Rechecking the recordings

We replayed all 215 recordings marked `ending` or `result` from power-on
with their original cartridge and input hashes. The January 2 comparison
of [`f60cf1a`](https://github.com/AZHenley/bloodnes/tree/f60cf1a) with
[`2ef82f1`](https://github.com/AZHenley/bloodnes/tree/2ef82f1) matched
at every one of 9,273 checkpoints across 158 games.

The older campaign used different emulation behavior. Of the 215 recordings,
129 still matched every historical checkpoint, 63 differed only in audio
checksums and 23 had other differences. Replaying all 86 exceptions on
[`e05c276`](https://github.com/AZHenley/bloodnes/tree/e05c276), before
the speed work, produced the same results as the current build.

The final picture checksum matched the original on 212 recordings.
Felix the Cat still showed the rescue and IronSword still showed the
closing text. In Shooting Range the original Zapper inputs now return
to the title screen and miss the recorded high score. Restoring the old
[sensor timing](https://github.com/AZHenley/bloodnes/pull/13) and
[pulse sweep](https://github.com/AZHenley/bloodnes/pull/23) in a test
build reproduced that trace. The campaign totals above describe the
original observations.

To repeat the build comparison, point `CAPTURES` at a previous
`--output` folder or an archive with `<stream_sha256>/inputs.bin`
for each recording. The runner verifies the decoded controller bytes
and starts each build from power-on. It reports agreement between the
two builds separately from the historical outcome checks.

```sh
python3 tests/playthroughs.py "$GAMES" --reviewed --captures "$CAPTURES" \
  --compare-build "$PREVIOUS_BLOODNES"
```

## What the saved frames show

We reviewed the 378 remaining recordings and five alternate-cartridge runs.
Each now cites specific frames. Seven recordings showed endings, including
two for **Attack of the Killer Tomatoes**. The chamber collapses and the
hero gives a thumbs-up beside the splatter. Counting repeat endings once
added one game to the total. Monopoly showed a win for player two.
We also found three losses, 27 milestones and 345 misses across the two
manifests. The milestones include two passwords that go straight to an
ending without playing the game.

A **miss** means the saved samples did not establish the goal. The last
sample may show an unfinished level, a menu or an attract sequence. A
screen can also come and go between samples. Of the 74 missed recordings
with [independent comparisons](route-comparisons.csv), two matched both
reference cores at every checkpoint. The CPU halts in Final Fantasy and
Treasure Master are separate findings [described below](#findings-to-reproduce).

To break down the 282 games with only misses, run
`python3 tests/playthrough_report.py --misses`. We have no reference
comparison for 218. For 55, at least one sampled picture differed from
both FCEUmm and Nestopia. A single input arriving on a different frame
can account for many such differences. Of the remaining nine games,
four had a recording where every sample matched at least one reference.
The other five had inconclusive samples in every compared recording.

Across both manifests we checked the stored controller streams and
34,380 checkpoints covering 56,340,175 frames. We verified the PNG data
in every saved picture. In 33,548 indexed pictures we could also compare
the palette indices directly with the video CRC. The other 832 pictures
store RGB colors, which can represent multiple palette indices.

Run `python3 tests/playthrough_report.py --by-cartridge` to group the 912
runs by cartridge data. Of 737 distinct payloads in the local library,
514 have selected recordings and 223 have [exploration only](#whole-library-controller-tests).
Different releases can share a game name. The US checklist uses only
the releases matching its catalog.

## Check the recording’s cartridge

We checked the cartridge metadata of 97 controller recordings
flagged for cartridge differences. The [audit](route-cartridges.csv) gives
the recorded checksum and any exact No-Intro or TOSEC catalog matches.
On 15 of these recordings, substituting just the 16-byte iNES header in
memory reproduced the expected checksum with the local game data. These
entries now say “Different header.” Header fields can affect emulation,
including mirroring. Tests still use the original local files unchanged.
We could not confirm 81 others. One recording of 1943 has an all-zero checksum.

With the controller archives and the pinned metadata used by
[cartridge triage](../tests/catalog_triage.py), regenerate the audit with
`python3 tests/route_cartridges.py "$GAMES"`.

## Same inputs on different copies

The [variant manifest](../tests/variant_routes.csv) reuses 24 of the
recordings above on 19 additional cartridge payloads. The US checklist
marks these runs with `variant/`. Run `python3 tests/playthroughs.py "$GAMES"
--variants --fetch` to compare against their [separate checkpoints](../tests/variant_checks.csv).
All 856 checkpoints repeated across 1,386,258 frames. Eight runs matched
the original cartridge at every sample. The other 16 have the first
different sample listed. A difference in one field is enough to flag it.

Jaws reached The End, Home Alone showed the arrest and Rescue completed
its mission. Nineteen runs missed their target and two reached milestones.
Bigfoot crossed a finish line and returned to the race menu. The US Short
Order / Eggsplode! file matched the original Power Pad recording’s checksum.
All 11 checkpoints agreed with the alternate copy over 13,700 frames.
Both showed 2,200 points on the scoreboard without a confirmed win. In Golf, the last
controller poll arrived 489 frames earlier on the second copy, which
was still on hole one. Die Hard missed the rescue.

### Shooting Range

The [Zapper player](../tests/target_inputs.py) scrolls right while shooting
pinwheels, then switches to bottles in the bonus stage. It cleared the
western, haunted house and space stages. The final leaderboard showed
first place with 28,300 points and a 35% hit ratio. The alternate replay
uses the same shots, generated on the complete US cartridge.

The second copy (CRC32 `a5313248` over its declared data) has only 16 KiB
of the 32 KiB of graphics. It also differs in six program bytes. The first
sampled difference appeared at frame 19,800. In two temporary copies we
exchanged the program data and kept the header with the graphics. Both
runs with short graphics showed the same corrupt bonus and space screens
and ended in Game Over. Both runs with full graphics showed the bottles
correctly, but the altered program diverged at frame 28,800. Bloodnes
warns on the incomplete file and leaves it unchanged.

### A byte that changes the outcome

We tried the same Battleship recording on two files. The verified US
payload (CRC32 `50ccc8ed`) won battle 8-5 at frame 390,450. The second
copy (CRC32 `799ad3c6` over the declared data) lost battle 2-1. The files
differ at three program offsets and the second has 128 trailing bytes.

Using temporary copies with the same header and no trailing data, we
tried all eight combinations of the three bytes through frame 43,200.
Only the byte at program offset `$49A0` consistently separated the two
program counters at frame 39,600. We replayed the full recording twice
more, exchanging that byte alone in each direction. The results switched.
All 221 sampled program counters then matched the copy that supplied the
byte. Some pictures and RAM checks still differed. Bloodnes warns on the
affected file and leaves the game data unchanged.

## Games that loop

The [arcade checks](../tests/arcade_checks.py) compare a picture from
each reviewed result screen. The regular 1,800-frame sampling interval
can skip a whole score display. Each replay also checks the final CPU
cycle count, RAM and picture against the long-route log.

- **Galaga.** We followed [eien86’s eight-challenge goal](https://tasvideos.org/8462S).
  All eight screens showed 40 hits and a perfect rating. The last
  result appeared after the final input. At frame 31,716 the score was
  376,350. Nestopia matched all 21 regular samples.
- **Star Force.** We replayed [thegugafá’s recording](https://tasvideos.org/7298M)
  on the local alternate cartridge and checked all 25 target clears
  from Alpha through Omega and Infinity. The next loop showed 1,906,800
  points. Of 71 regular samples, one matched Nestopia and none matched
  FCEUmm. The cause of this early divergence remains open.

```sh
python3 tests/arcade_checks.py "$GAMES" --fetch
```

## Pac-Man score rollover

We played through 999 mazes of the Namco cartridge using the controller
log from [wcgbg’s submission](https://tasvideos.org/4955S). One added
neutral frame kept the recording in sync. Without it, play fell back to
the title demo. Two runs matched at all 1,551 checkpoints through
2,786,047 frames.

The difficulty byte at `$68` stops increasing at 22. To check progress
past that point, the [maze test](../tests/pacman_maze.py) also reads the
six score digits at `$70–$75` at every annotated maze and the final
Ready screen. It checks a gain of 12,080 per maze from maze 23 onward.
The score changed from 9,998,800 to 10,880 across maze 836. It showed
1,979,920 at frame 2,782,447, after 999 clears. We count this as a
score result because play continues. Reproduce the controller-only run
with `python3 tests/pacman_maze.py "$GAMES" --fetch`.

## Pinball Game A

We used [the million-point challenge](https://tasvideos.org/7229M) as
the goal. The published input went to a demo here, so we built a
[flipper bot](../tests/pinball.py). When the ball approaches the flippers
the bot compares eight possible moves over 66 frames, plays the first
32 frames of its choice and checks again. It can rewind a bad shot
during the search. Generating the inputs takes several minutes.

A fresh replay with controller input alone changed the six player digits
at `$100–$105` from 999,920 to 20 on frame 331,556. The reserve at
`$151` stayed at two balls. By frame 332,666 the player had 3,060
points on the display and the separate top score still read 999,920.
We count this as a score goal. Game A continued after the rollover.

```sh
python3 tests/playthroughs.py "$GAMES" --route match130 --output .cache/flippers
python3 tests/pinball.py "$GAMES" .cache/flippers/match130/inputs.bin
```

## Power cycles and editor projects

The first byte of a frame selects normal input (0), reset (1) or power
cycle (2). At power-off, the survey runner preserves battery-backed bytes
and restores the original boot state for volatile memory and devices.
Elapsed cycles, audio samples and frame numbers continue across boots.
Clu Clu Land (tas2161) exercises three power cycles during a two-player
game. We still need to verify the stage sequence.

The FCM reader supports all four controller masks. Two conversions
follow the [FCEUX importer](https://github.com/TASEmulators/fceux/blob/master/src/oldmovie.cpp)
in keeping reset and power commands. For Air Fortress we skipped commands
24 and 26 at offsets 26,495 and 144,888. For Totally Rad we skipped
command 7 at offsets 20,351 and 27,437. The reader requires those exact
event sequences and rejects unknown commands elsewhere. Both attempts
missed their targets.

The [Famtasia FMV format](https://tasvideos.org/EmulatorResources/Famtasia/FMV)
has no cartridge checksum. We accept reset-based recordings with one or two
pads and pin the local game and the input archive separately. A trial of
74 historical recordings did not produce a verified ending. The manifest
includes the attempts for Bad Street Brawler, Gun.Smoke and 1943.

Standalone binary FM2 recordings must contain a whole number of frames.
The [FM3 reader](../tests/route_inputs.py) uses the
[FCEUX frame count](https://fceux.com/web/help/taseditor/FM3format.html)
to separate the input log from editor data. It reads text or binary pad
records and ignores project bookmarks, history and snapshots.

## Four Score, Power Pad and Zapper

The long tests accept a second-port accessory as well as standard
controllers. The frame stream starts with an event byte and a controller 1
mask. Power Pad frames append a 12-bit little-endian sensor mask in two
bytes. Zapper frames append three bytes for x, y and trigger. During the
neutral tail the mat is released and the gun points off-screen.
Four Score frames contain the event byte and four controller masks in
player order. A release leaves the adapter connected.

- **Super Team Games.** The four single-player courses each beat Ollie
  from power-on. The Super Obstacle Course took 4:40.22, Course A took
  1:09.55 and Course B took 3:22.94. In the Skateboard Race we tried 16
  options every 100 frames, scoring the next 200 frames by progress.
  The winning run took 1:43.40. The [control guide](https://takeontheneslibrary.com/tag/course/)
  helped identify the air pump and rear sensors. The fixed recordings
  use all three rows of the mat. Other opponents and team events remain open.
- **The Uncanny X-Men.** The two-player run (tas2172) reached the
  congratulations message after Magneto. R.C. Pro-Am II (tas4909) used
  the fourth controller, reached the second track and ended up paused.
- **Barker Bill’s Trick Shooting.** The [Zapper player](../tests/target_inputs.py)
  aimed at the highest balloon in Balloon Saloon. The round display
  stopped at 99 and the score held at 999,900 through additional hits.
  After we stopped firing, the leaderboard showed first place with 85%
  accuracy at frame 256,045.
- **Hogan’s Alley.** In Game A, the player checks the top row of each
  target for a gang member’s hat or hair. The score went from 998,000
  at frame 378,000 to 2,500 at 379,800, with no misses. At 29,000 we
  stopped firing. The title screen retained 998,000 at frame 396,736.
  This leaves the earlier miss in Trick Shot, a different mode, open.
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

## Combination cartridges

The two Mario combination cartridges each count as a separate catalog
release. Both reached the rescue on the same warp route as standalone
Super Mario Bros. (legacy12), after different menu waits. Final RAM and
picture checks matched standalone. On each release all 13 sampled
pictures matched FCEUmm. None matched Nestopia at the sampled timings.
World Class Track Meet also won its full tournament on the three-game
cartridge.

Duck Hunt Game A hit all 990 ducks through round 99 on both cartridges,
then scored a hit in round zero and returned to the title. The two-game
cartridge showed 625,000 and the three-game cartridge showed 686,800.
The bot initially missed the tenth duck in rounds 48 and 32 respectively.
Retrying the last shot failed even at one-frame intervals. Retrying the
whole round with a different search interval worked. Each final recording
runs straight through without restoring a saved state.

## Scripted matches

[Thirty-one controller scripts](../tests/match_inputs.py) play sports games
from power-on. These tests use the normal game controls. They confirm
the menus, play and postgame transition on the specific path tested.
Holding the pad neutral from frame 3,600 changed the picture at frame
5,400 in every case. We record losses and draws separately. A final score
can verify the postgame transition even if the bot lost badly.

| Game | Result on screen | Frame |
| --- | --- | ---: |
| 10-Yard Fight | Game Over, 0–21 | 74,580 |
| Soccer | Time Up, USA 1–12 | 33,780 |
| Arch Rivals | Final score, Home 38–56 Away | 63,000 |
| All-Pro Basketball | Slicks 1–60 Zephyrs | 142,950 |
| Goal! | World Cup group table, Argentina lost all three games | 150,300 |
| KlashBall | Game Over, failed to qualify | 154,800 |
| Wayne Gretzky Hockey | Final score, Chicago 1–1 Boston after overtime | 101,700 |
| Tecmo Super Bowl | Final team statistics, Bills 0–66 Colts | 68,400 |
| Cyberball | End of period six, Crush 0–26 Invasion | 151,200 |
| Bad News Baseball | San Francisco 0–10 Los Angeles | 22,590 |
| Pro Sport Hockey | Chicago 0–24 Philadelphia | 89,220 |
| George Foreman’s KO Boxing | Referee raised Luciano’s hand after three knockdowns | 5,701 |
| George Foreman’s KO Boxing | Foreman won the opening bout after three rounds | 16,200 |
| John Elway’s Quarterback | End of Game, New York lost to San Francisco | 81,140 |
| Roundball | Gold beat Blue 99–0 | 82,800 |
| Magic Darts | Solo 301, first-place screen | 7,920 |
| Championship Bowling | Twelve strikes and a perfect 300 | 13,783 |
| Super Spike V’Ball on the two-game cartridge | Daytona, Game Over at 3–15 | 10,800 |
| Tag Team Wrestling | Strong Bads won the first bout | 5,400 |
| Ultimate League Soccer | France 0–27 England | 60,900 |
| Magic Johnson’s Fast Break | Fourth-quarter statistics, 0–250 | 88,200 |
| Hoops | Jammer beat Mr. Doc in a game to ten | 14,610 |
| Monster Truck Rally | Combo Course, blue 259–577 red | 68,400 |
| Galaxy 5000 | Game Over on Mercury, player one scored zero | 7,200 |
| Ferrari Grand Prix Challenge | San Marino results, A. Sessions won | 104,400 |
| Ultimate Basketball | New York 0–42 Los Angeles | 45,000 |
| NFL | Bills 0–88 Falcons, prompt to play again | 205,200 |
| NES Play Action Football | San Francisco wins against Los Angeles | 363,600 |
| Tecmo NBA Basketball | Time expired, Knicks 23–104 76ers | 62,040 |
| R.B.I. Baseball | Postgame report, California lost 0–10 | 23,400 |
| WCW World Championship Wrestling | Loser and Continue prompt | 37,800 |

Run `python3 tests/playthroughs.py "$GAMES" --route match001` to check
Soccer without downloading a recording. For script entries both input
hashes cover the controller bytes generated by the script.

Nestopia matched all 17 pictures sampled in Bad News Baseball. Neither
core matched a sampled picture in Hoops, Magic Johnson’s Fast Break or
Pro Sport Hockey.

In George Foreman’s KO Boxing, alternating punches at a fixed pace led
to a first-round loss. The bot tried 14 different punch and movement
patterns from the same save state every 120 frames, using the fighters’
remaining energy and hit counters to choose a continuation. Replaying
the selected inputs from power-on gave Foreman 173 hits to Luciano’s 56
and a win by decision. Both reference cores matched all 13 pictures
from the win and all eight from the loss. This comparison covers the
opening bout only.

A separate local recording continued through the championship. Foreman
won 14 bouts and lost four on the way to the belt. The search shortened
its decision window to 54 frames for the last fight. Replaying the
selected controller inputs from power-on reached “The End” at frame
232,477, then returned to the title screen. All three Bloodnes replays
agreed at 134 checkpoints through frame 234,277, including 1,800 idle
frames. The controller stream has SHA-256
`c5fc141e24ddf2069d8c7e607748003c8bb34c02cc55e51fbf2a76e2a03b6904`.
This career is outside the indexed totals pending a reproducible public
input generator.

With the same inputs and a one-frame comparison window, FCEUmm matched
the color boundaries at 39 of 134 samples, Nestopia at nine and Mesen 2
at four. Their first differing samples were at frames 45,000, 18,000 and
7,200 respectively. None matched the credits at 232,477. The references
used their default power-on RAM settings. Bloodnes used striped RAM.
The first differing sample does not identify the cause of a divergence.

In Championship Bowling the original recording knocked down eight pins on
the first roll. Starting from the same menu selections, we searched for
strikes by varying the leftward movement and the timing of three A presses.
The first nine strikes left a difficult tenth frame. Replaying from the
eighth roll with different inputs yielded twelve consecutive strikes.
The resulting script uses only controller input from power-on. Nestopia
matched 11 of 12 sampled pictures, including the score of 300. FCEUmm
matched none. A supplemental Mesen 2 run matched all 12.

In Magic Darts we tested five ways to time the A button over each
600-frame window. The bot kept the ten selected sequences and replayed
them without saving or restoring state. It had three points left in round
six, went bust, and finished on exactly zero in round seven at frame 7,020.
The solo winner screen appeared during the following 900 idle frames.
This tests one 301 game. Neither reference core matched any of the eight
sampled pictures. Other darts modes still need their own tests.

The complete Super Spike V’Ball / Nintendo World Cup cartridge played
through the first American Circuit volleyball match. Both reference
cores matched all nine samples, including Game Over. The soccer half
of that cartridge still needs a full match.

In Ultimate League Soccer, France lost 0–27 to England. The game
displayed the result at frame 60,900 and Game Over at 61,200. Continuing
past the title screen produced a France–Brazil demo. Its 3–2 score belongs
to the demo. Nestopia matched the France–England result screen at frame
60,900. That was its only match in 37 samples. FCEUmm matched none.

For the three racing runs, Nestopia matched 104 of 109 sampled pictures,
including the results in Monster Truck Rally and Ferrari Grand Prix
Challenge and the Game Over screen in Galaxy 5000. FCEUmm matched 24
pictures and missed all three of those screens. These runs cover one
course or race attempt per game.

The first Tecmo Super Bowl script kept switching defenders before the snap.
The Cyberball run stalled with 2:51 on the clock. After frame 3,600 we
switched to short button presses separated by several seconds of idle
time. Both games finished. The earlier recordings that missed their goals
remain in the log.

In Tecmo Bowl, [submission 524](https://tasvideos.org/524S) stopped
at play selection with nine seconds left in the third quarter on this
cartridge. Chicago trailed Cleveland 0–31. We kept that recording
(`sub524`) and made a second route (`match131`) that adds 20,831 frames
of play calls and movement. The fourth quarter clock hit zero by frame
93,600. The postgame report at 94,500 showed Cleveland winning 51–0.
Run both with `--fetch --route sub524 --route match131`.

### A football score that went backwards

With San Francisco ahead 254–0 in NES Play Action Football, another
touchdown changed the score to 4–0. The [instruction test](../tests/football_score.py)
replays the game to frame 342,696, then steps through the next scoring play.
The CPU adds six to 254 at `$A68E`. That sets carry and leaves four in the
accumulator. The next instruction writes that byte to `$0691`. The game
keeps playing and eventually reports a San Francisco win. We preserved
the cartridge's eight-bit scoring behavior. Neither reference core matched
the sampled pictures on this route, so the instruction test only explains
the score change on the path Bloodnes took.

```sh
python3 tests/football_score.py "$GAMES"
```

## Whole-library controller tests

In a separate pass, all 738 local game files ran for 18,000 frames each
without a CPU halt. They contained 737 distinct payloads excluding the
16-byte header. The test simulates two Start taps per segment, then mixes
movement, jumps, repeated firing and menu selections. A controller script
can miss a prompt or pause a game. These files receive no completion credit.

43 files showed only one or two distinct pictures at ten sampled checkpoints.
We tried alternate inputs with two pads, a Power Pad or a Zapper. 32 showed
responsive, changing output, 10 ended with repeated pictures and one halted.
Replaying these choices reproduced all 43 traces including the halt.

The three additions each replayed 36,350 frames from power-on. Short Order /
Eggsplode!, Sword Master and Terra Cresta matched all 60 sampled checkpoints.

We also tried longer, branching controller tests on the 334 files without a
selected recording at the 400-game checkpoint. The bot evaluated 100,200
candidate inputs. All 334 files ran for 36,350 frames without a CPU halt.
Replaying just the selected inputs from power-on matched all 6,680 sampled
CPU, picture and RAM checks over 12,140,900 frames. The bot tried different
menu and movement timings on the 27 files with at most two distinct pictures.
22 then showed more variety. All 27 repeated their new traces, including the
five with just one sampled picture. These trials do not establish that the
bot reached gameplay or that the output matches hardware.

On the five remaining files, slower menu inputs reached the level in
Indiana Jones and the Temple of Doom, the map in Romance of the Three
Kingdoms II and a shapes activity in Sesame Street 123. Super Team Games
started its obstacle race with Power Pad sensors 5 and 6. The fifth file
was the incomplete combination cartridge described below.

At the 493-game checkpoint, 223 local files still lacked a selected route.
We tried 96 rounds per file with varied menu timing and 321,120 candidate
inputs overall. All 223 ran without a CPU halt on these inputs. Fresh runs
from power-on reproduced all 21,408 sampled CPU, RAM and picture checks
over 42,396,389 frames. Nine files showed only one or two distinct pictures.
These runs count as exploration and earn no completion credit.

**Super Spike V’Ball / Nintendo World Cup.** An incomplete local copy
(CRC32 `69da7649` without header) identifies as mapper 4 and contains
only 128 KiB each of program and graphics data. Pressing Start on both
pads for two frames after 350 idle frames halted the CPU at frame 370.
FCEUmm, Nestopia and Mesen 2 stopped changing system RAM around the same
time. A second test waited 325 frames, held Start on pad one for four
frames and released it for 180. The incomplete copy halted at frame 346
on both runs. The complete US cartridge reached frame 509 without a halt.
Bloodnes warns on the affected file. The [mapper 47 board](https://www.nesdev.org/wiki/INES_Mapper_047)
uses twice as much data. The catalog image (CRC32 `407d6ffd`) passed
the same input, a first serve in volleyball and a ball movement test in soccer.

Use a new output directory. Investigation and replay return a nonzero status
on a halt. See `report.csv` and `probes.jsonl` in the local output directory.

```sh
python3 tests/library_soak.py "$GAMES" .cache/library --jobs 6
python3 tests/library_soak.py "$GAMES" .cache/library --investigate
python3 tests/explore.py "$GAMES" --replay .cache/library/probes.jsonl --output .cache/library/replay.jsonl
python3 tests/multicart_replay.py "$GAMES"
# Skip cartridge payloads that already have selected long routes.
python3 tests/library_scout.py "$GAMES" .cache/scout
python3 tests/library_scout.py "$GAMES" .cache/scout --verify
python3 tests/library_scout.py "$GAMES" .cache/retry --retry-static .cache/scout
python3 tests/library_scout.py "$GAMES" .cache/retry --verify
python3 tests/library_scout.py "$GAMES" .cache/long-scout --rounds 96 --alternate-start
python3 tests/library_scout.py "$GAMES" .cache/long-scout --verify
python3 tests/library_scout_test.py
```

## Reproduce a route

Build with `./dev build`. Set `GAMES` to your cartridge directory.
The optional fetch flag downloads checksum-pinned controller recordings only.
Use a new output folder for each run. Without an output folder the runner
discards images and inputs after verification.

For a faster repeat of an agent run, pass its previous output folder
to `--reuse-scripts`. The runner checks the controller file against the
recorded SHA-256, starts the cartridge from power-on and verifies every
checkpoint. Missing scripts are regenerated. Changed inputs fail the test.
Leave this option off to exercise the bot’s decision making again.

```sh
python3 tests/playthroughs.py "$GAMES" --route match110 --output .cache/junior
python3 tests/playthroughs.py "$GAMES" --route match110 --reuse-scripts .cache/junior
```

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
−1 adds one. Standard pad recordings allow up to eight frames of startup
adjustment in either direction. Only idle frames may be removed.
For poll recordings, the unit is a controller latch, and
the stream hash includes the adjustment. Each latch supplies two pad
masks regardless of the number of latches per frame. The runner does not adjust timings in the middle of a run.

A MATCH means the trace repeated, including known misses. Use
`--require-goals` to return status 2 if any selected route lacks an ending
or a result. This includes partial milestones and reproduced halts.
A missing recording or changed checkpoint returns status 1.
A milestone such as the Tetris score cap is distinct from an ending.

## Findings to reproduce

- **Barbie, tas2984.** The selected recording stayed on the pink platform
  stage. Two separate archived trials skipped one idle frame at startup,
  one with zeroed RAM and one with striped RAM. Both showed 73,400 points
  at level completion (44,491), the jet (45,000), the ballroom (46,800),
  a heart silhouette (48,600) and the title (48,991). All five picture
  checksums agreed. These trials used different settings from the recorded
  baseline, so we kept the original miss and excluded them from the tally.
- **Home Alone, tas5109.** The [recording](https://tasvideos.org/5109M)
  contains 1,074 frames of input. Our original test stopped 1,800 frames
  later with the building on screen. We tried seven startup alignments,
  then waited 79,800 frames without touching the controls. Three extra
  idle frames before input let Kevin survive until the arrest. Both local
  copies showed the police with the burglars at frame 75,600, and all
  48 checkpoints were identical across the copies. This checks one
  hiding strategy through the full timer.

Run `python3 tests/halt_probe.py "$GAMES"` after building to investigate
the two CPU stops below. Add `--fetch` to download missing controller
recordings. Each probe replays the final frame, restores the preceding
snapshot and steps to the suspected instruction with the same buttons
held. One CPU instruction must reproduce the stop and all 2 KiB of RAM.
This identifies the stopping instruction. How execution reached it
remains open.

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
  uses reset shortly after boot. TOSEC identifies its recorded SHA-1 as
  the Japanese release. The replay used the local US copy. Without a startup adjustment the route
  stayed at name entry. Adding one neutral frame moved the reset to
  frame 4. The CPU halted 61 frames after the last input, at frame 5,860.
  Adding one through four initial idle frames caused the same delay to
  halt for zero, striped and all-ones RAM. With one extra frame, Nestopia
  and Mesen 2 stopped changing system RAM at 5,860 through 11,199.
  All 2,048 bytes agreed with both cores at the stop. Bloodnes executed
  opcode `$02` at `$DE0F` starting at CPU cycle 174,500,255.
  FCEUmm continued changing RAM. The cause remains unresolved. This does
  not establish a crash in normal gameplay.
- **Treasure Master, tas2635.** The untrimmed recording
  uses one connected pad. The CPU halted on frame 61,141 with PC 41204
  after visible corruption. Repeating with zeroed or striped RAM and
  connecting or disconnecting pad two gave the same halt frame.
  FCEUmm, Nestopia and Mesen 2 all stopped changing their 2 KiB system RAM
  after the transition to that frame through 69,462. We did not inspect
  the other CPUs' halt flags. At frame 61,141, 629 RAM bytes differed
  from Nestopia, 632 from Mesen 2 and 658 from FCEUmm. Bloodnes executed
  opcode `$02` at `$A0F3` starting at CPU cycle 1,820,778,809.
  Adding two idle frames reached the title
  screen instead. The underlying cause remains open.
- **Mike Tyson’s Punch-Out!!** The final screen of tas6931 at frame
  69,887 says “YOU LOST!” in the Minor Circuit. The earlier description
  incorrectly credited a post-Tyson result. The separate controller-poll
  recording legacy28 shows the TKO against Tyson at 63,876 and The End
  at 68,400. Only the latter supports the ending count.
- **Rambo, tas4216.** The original alignment produced a game over. Adding
  one neutral startup frame reached the final dialogue and The End.
  Ikari Warriors and Pugsley's Scavenger Hunt also reached their closing
  sequences after this adjustment. These are adapted recordings.
- **Battleship, tas4946.** The final Game Over screen followed a victory.
  Frame 390,450 shows a win in battle 8-5 and the game ending prompt.
- **Clash at Demonhead, tas2069.** The recording needed a longer neutral
  tail to reveal The End. The Terminator showed its mission success message
  before returning to the title. A final screenshot alone missed both.
- **Yo! Noid, tas1321.** The opponent conceded at 70,156. The closing
  scene followed, then the title returned. Frames 79,200, 81,000 and
  82,156 showed garbled graphics. All three color-boundary maps also
  appeared in a separate FCEUmm run with one extra startup frame and
  only the first two pads connected. The recorded run uses Four Score
  with one frame of controller four input. The cause remains open.
- **Flying Warriors and Power Punch II.** These submissions use shortcuts
  to display ending dialogue without playing the campaign. Neither
  counts as a completed game.
- **Stack-Up, sub3069.** Direct mode reached the 9,999 point limit.
  This checks the on-screen score only. A physical R.O.B. was not connected.

## Wheel of Fortune

We read puzzle letters from RAM to plan the [controller scripts](../tests/match_inputs.py).
Replay uses only buttons from a cold boot. Each run uses solo mode without
a computer opponent. Family and Junior finish three rounds and the prize
puzzle. The Vanna White edition finishes four rounds and the bonus puzzle.

| Edition | Prize | Final frame |
| --- | --- | ---: |
| Family | Emerald necklace | 16,460 |
| Junior | Stereo equipment | 16,170 |
| Vanna White | $25,000 | 18,710 |

At frame 1,800 all three pictures matched both reference cores. By 2,700
the first puzzle differed on every edition. For example, Family drew
*Martin Luther* in Bloodnes, *Steak Sauce* in FCEUmm and *Radio City Music
Hall Rockettes* in Nestopia. Changing the initial RAM pattern in Bloodnes
gave the same puzzle each time. Removing two idle frames gave FCEUmm the
same first Family puzzle. These tests establish repeatability on Bloodnes.
The cause of the different selections is still open.

## Jeopardy!

The [solo player](../tests/quiz_inputs.py) reads the response from RAM,
moves the cursor across the keyboard and presses A for each character.
It plays both 30-clue boards, places all three Daily Double wagers and
bets $10,000 on Final Jeopardy. A second run starts from power-on and
uses only the recorded button presses. We checked the winner screen in
all three editions.

| Edition | Score | Final frame |
| --- | ---: | ---: |
| Junior | $35,130 | 121,985 |
| 25th Anniversary | $36,030 | 127,655 |
| Original | $35,630 | 123,345 |

In Junior, 67 of 68 pictures matched FCEUmm, including the final score.
One sample was inconclusive. The original and 25th Anniversary editions
differed from both reference cores by frame 3,600. The checklist still
lacks a catalog match for the original US release. Its local copy is
listed under the filename in the route log.

## Compare independent cores

The [comparison log](route-comparisons.csv) covers 277 recordings across
233 games. Of 11,470 sampled pictures, 1,517 matched both cores, 2,342
matched only FCEUmm, 910 matched only Nestopia, 6,538 differed from both
and 163 were inconclusive. The sample includes 74 missed routes and
favors recordings with reviewed outcomes. Longer routes contribute more
samples. These totals do not estimate the percentage of games that work.

Legacy of the Wizard reached the dragon fight, the return home and the
cast credits after skipping three idle frames at startup. FCEUmm matched
all 41 pictures with the original recording and Nestopia matched none.
With the same three frames removed on both references, FCEUmm matched
only the first two pictures and Nestopia matched the first.

Overlord showed Congratulations at frame 15,166 and fireworks over the
city. The replay used striped startup RAM and skipped two idle frames.
Neither reference matched any of the 14 pictures at either timing.

Faxanadu reached the ending with and without two extra idle frames.
The road scene at frame 83,518 in the original run matched frame 83,520
in the delayed run. Both returned to the title screen before the last
sample. Nestopia matched 52 of 53 pictures in the delayed run,
including the restored landscape. The other sample was inconclusive.
FCEUmm matched none at the original timing and 42 with identical inputs.
Bonk’s Adventure reached the ending with two extra idle frames.
Neither reference matched the crown scene or the credits at either
timing. The ending repeated on Bloodnes.

We also checked who won. Tennis showed a double fault and You Lost.
In Nobunaga’s Ambition the command unit fell before Thanks for Playing.
Neither reference matched the loss screens.

In The Chessmaster the board showed 1. e4 e5 2. Qh5 Ke7 3. Qxe5#.
The game confirmed checkmate at frame 706 with striped startup RAM.
Neither reference matched any of the seven samples. In Battle Chess
the recording used a takeback. The red queen then captured on f7,
protected by the bishop on c4, and occupied the king’s square on e8
after the battle. That recording uses controller polls, outside this
frame-based comparison.

American Gladiators reached the podium before the old test stopped.
Letting the game run without more input revealed Grand Champion and
3,310 points at frame 66,600. FCEUmm matched all 42 samples, Nestopia
the first four. The longer wait also let Total Recall finish displaying
the epilogue. Neither core matched that route at the original timing.
With identical inputs Nestopia matched three of 16 pictures, including
the last one. FCEUmm matched none.

Kung Fu reunited Thomas and Sylvia after two extra idle frames at startup.
Neither core matched a sample with the original timing. Giving FCEUmm
the same two idle frames reproduced all 14 samples. In Pro Wrestling
and Mechanized Attack, switching from zeroed to striped startup RAM
on Bloodnes led to the double championship and mission credits respectively.
Neither reference matched any of their 51 samples. Those endings are
repeatable on Bloodnes but still lack independent confirmation.

World Champ reached the heavyweight title, retirement message and The End
with one extra idle frame at startup. With the original timing, Nestopia
matched one sample and FCEUmm matched none. With the extra frame on all
cores, FCEUmm matched 12 of 14 samples including the ending. Nestopia
matched two. The comparison table retains the original timing.

Double Dare won the quiz and cleared the obstacle course for $3,000 in
prizes. Keeping the recording's first frame fixed an earlier stall at
character selection. FCEUmm matched all 18 samples. Nestopia matched none.
In Raid on Bungeling Bay, starting with striped RAM instead of zeroes
cleared all six factories and showed COMPLETE before a new map began.
Neither reference matched a sample. We count one map as a separate goal.

Both Hydlide recordings reached the rescue and the Congratulations
message after Varalys. FCEUmm and Nestopia matched the picture edges at
all 39 samples across the two routes, including the endings at frames
20,527 and 36,438. Ring King showed Player 1 winning the tournament final
against B. Sothpa with four hits and no misses. FCEUmm matched all eight
samples. Nestopia matched only the title screen at frame 5,400.

Pinball's score rollover reproduced on Bloodnes at all 189 checkpoints.
Only the first eight pictures agreed with Nestopia. FCEUmm matched none.
The independent runs do not confirm the rollover.

Classic Concentration showed a win with 14 seconds remaining at frame
7,804 and awarded the car. Nestopia matched both the win message and
the prize screen at frame 8,404. In Double Dribble we waited 38,626
frames after the last button press. The fourth period ended 3–73 at
frame 45,000. Neither reference matched that run.

Renegade reached The End at frame 19,800 on an alternate cartridge.
All 15 comparable pictures matched Nestopia. One sample was inconclusive.

Othello matched FCEUmm at all six samples, including a 13–0 victory.
Nestopia matched all 18 samples of Snoopy’s gold medal run and all
16 of WWF King of the Ring, including the championship belt. Both
Rad Racer II recordings reached credits despite diverging from the
two references at most sampled frames.

James Bond Jr. reached The End at frame 70,899 and the final picture
matched FCEUmm. Rollerblade Racer showed the first-place trophy and
credits. The final picture at frame 19,508 matched Nestopia. Neither run
matched that reference at every earlier checkpoint. Donkey Kong Jr. Math
matched FCEUmm at all seven samples, including the Calculate B win.

Baseball showed Game Set at frame 30,600 with the Dodgers ahead 1–0.
The last sample was already in another game. Spot captured all opposing
pieces at frame 1,847, winning 10–0. An extended Ice Hockey replay ended in
a 0–23 loss for the US against Sweden. Nestopia matched all 23 Baseball
samples and all 28 Ice Hockey samples, including the loss.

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
color-boundary map within one frame. Solid images are inconclusive.
The host calls `retro_reset` before the corresponding frame for each soft
reset, including resets between screenshots. Poll streams, accessories,
power cycles and known halts need a separate comparison. The standard
reference host uses two pads even for a recording with an empty second port.

```sh
uv run tests/route_compare.py "$GAMES" .cache/battleship --include "$HEADERS" \
  --core "$FCEUMM" --core "$NESTOPIA" --output .cache/battleship-cores.jsonl
python3 tests/route_evidence.py .cache/battleship-cores.jsonl
```

Use `--same-inputs` to give both reference cores the exact stream used
by Bloodnes, including the startup adjustment. For Home Alone, the
original stream matched neither core at any checkpoint. With the three
extra frames, FCEUmm matched six pictures, including all five from
73,800 through 80,877. Nestopia matched none. The comparison log uses
the original stream for consistency.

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
