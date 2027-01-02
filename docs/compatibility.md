# Licensed NES compatibility

On January 2, 2027, Bloodnes replayed **691 of 1,127 catalog configurations**.
That includes at least one revision of **666 of 675 US retail titles**.
The [nine remaining titles](cartridge-search.md#us-retail-titles-without-a-replay)
were unavailable. Seventeen more US titles were available than in December.

The native and WebAssembly builds of [`f60cf1a`](https://github.com/AZHenley/bloodnes/tree/f60cf1a)
produced identical reports for all 691 configurations. The earlier native
build [`2ef82f1`](https://github.com/AZHenley/bloodnes/tree/2ef82f1) matched
them all. We replayed inputs
from an early save state and again from a later one. A title screen can
pass. These checks do not establish whether every level or peripheral works.

## January picture comparison

We sampled each configuration at frame 540 and every five nominal
seconds for the next minute. This gave us **8,983 pictures** from 691
controller sequences. We compared the locations of color changes
between adjacent pixels within two frames of the sample. This can miss
palette errors. Solid screens never earn a match.

| Timing | Pictures | First reference | Nestopia | Either reference | Both references |
| --- | ---: | ---: | ---: | ---: | ---: |
| NTSC | 8,697 | 6,618 Mesen 2 | 6,499 | 7,017 | 6,100 |
| PAL | 286 | 182 FCEUmm | 217 | 220 | 179 |

In 379 configurations, at least one reference matched at every sample.
In 299, both matched all 13. In 13, neither matched at any sample.
The [checklist](catalog-replays.csv) lists each configuration and the
frames where at least one reference matched.

We flagged 168 pictures across 48 configurations where the reference
cores agreed with each other and both differed from Bloodnes on more
than 15% of the combined edge map. Giving both references input one
frame earlier matched 79 of those pictures. Using the verified cartridge
chips from files with extra copier data matched six more in Chubby Cherub
and WWF WrestleMania Challenge. **83 pictures across 31 configurations**
remain flagged after those checks. The table retains the original scores.
Input timing alone can put two emulators in different scenes.

To find the outstanding frames for a game in the checklist, start with
`review_frames` and remove the frame numbers in `earlier_matches` and
`chip_matches`. Each row represents one cartridge configuration.

## December 31 comparison

The December audit repeated the short checks for the entire library. Extended
replay and two-core figures combine 665 earlier cases, six US additions
tested on `600c937` and three more on `10b88ba`. All nine reproduced the final save state.
The table counts sampled pictures whose color boundaries matched within
two frames. It preserves the original controller timing.

| Game | Short run, either core | Extended, Mesen 2 | Extended, Nestopia |
| --- | ---: | ---: | ---: |
| Mad Max | 3/3 | 13/13 | 13/13 |
| Magmax | 1/3 | 5/13 | 5/13 |
| Mario Is Missing! | 3/3 | 12/13 | 12/13 |
| Pipe Dream | 3/3 | 3/13 | 7/13 |
| Rescue: The Embassy Mission | 2/3 | 12/13 | 12/13 |
| Shooting Range | 3/3 | 13/13 | 13/13 |
| Short Order / Eggsplode! | 3/3 | 13/13 | 13/13 |
| Sword Master | 3/3 | 13/13 | 13/13 |
| Terra Cresta | 2/3 | 3/13 | 3/13 |

Terra Cresta triggered the review rule at seven extended checkpoints.
Both cores matched those seven when given input one frame earlier.
The three other extended differences remain unresolved. Short Order /
Eggsplode! also passed a separate Power Pad replay.

Magmax triggered the [review rule](#visual-disagreements) on extended
frames 1,740, 2,340, 2,640, 2,940 and 3,240. Both references matched all
five when given input one frame earlier. Physical timing remains open.
Mario Is Missing! changed only RAM in the short input check. A longer
bot run saw 28 distinct pictures and replayed exactly. A separate Zapper
recording also replayed exactly in Shooting Range.

## Scope

The benchmark uses a [pinned copy of BootGod's NesCartDB](https://github.com/TASEmulators/BizHawk/blob/c6987c8e432adf1112abcd1bc7f81f3aa1793536/Assets/gamedb/NesCarts.xml)
dated August 20, 2016. It includes licensed NES-NTSC, NES-PAL-A and NES-PAL-B
cartridges marked as good dumps, including competition and multicart entries.
It excludes games marked Unreleased or Test Cart and Famicom hardware.
Some otherwise eligible games include prototype cartridges. The database
is a historical inventory and may omit official releases.

Each case combines the SHA-1 of the program and graphics chips, the mapper ID
and NTSC or PAL timing. Two markets with identical chips, mapper and timing share
a case. The report preserves the individual market labels. Revisions with
different content are separate. Gauntlet has identical game data on two boards.
For its second case the runner builds a temporary header for the other board.

| Measurement | Result |
| --- | ---: |
| Distinct payloads replayed | 669 / 1,105 |
| NTSC configurations replayed | 669 / 749 |
| PAL configurations replayed | 22 / 378 |
| US retail titles with at least one revision replayed | 666 / 675 |
| US labels including prototype and competition entries | 666 / 677 |
| Cartridge mapper IDs exercised with catalog games | 17 / 18 |
| Original ending recordings matched | 33 / 33 across 24 games |

Of 755 local files, 654 matched directly, six repeated identical chips and
ten contained extra copier data. The latter ten include Donkey Kong
Classics, which supplies both an NTSC and a PAL case. The recovered chip data
must match the catalog hash. We also replayed each original file
against a temporary image made from those exact chips, requiring identical
cartridge information and run signatures. The other 85 files receive no
NES catalog credit. Of 22 PAL cases, 21 used timing overrides on shared data.
The PAL three-game cartridge declares its timing in the NES 2.0 header.

The missing cases comprise **80 NTSC and 356 PAL configurations** covering
436 distinct payloads. Mappers 37, 47 and 105 passed synthetic bank-switching
checks. Only mapper 105 lacks a matching local release. Reference cores disagreed on
some registers for 37 and 105. Hardware measurements are needed to resolve them.

Three newly identified US releases were stored as captures of switchable
cartridge windows. For Classic Concentration, Hollywood Squares and WWF
WrestleMania Challenge, the loader verifies the container, the repeated
fixed upper banks and the recovered program chip. The original archives
are never modified.

The [metadata inventory](catalog-triage.md) classifies the remaining files.
Across the 85 unmatched archives, 11 have at least one complete program
or graphics region matching a chip in 13 missing cases. Shared graphics
can occur in distinct games or regions. These partial matches receive no
release credit. The [cartridge search](cartridge-search.md) identifies all
11 uncovered US labels, including nine retail titles.

## Hardware and regional coverage

`tests/catalog_boards.py` generates original 6502 diagnostics for the
136 distinct configurations of mapper, submapper, timing, memory sizes
and mirroring in this inventory. All 83 NTSC and 53 PAL profiles passed.
The 436 missing cases involve 92 profiles. Of these, 50 currently have
no matching local game. Tests check such behavior as bank changes,
name table wiring, RAM selection, graphics memory reads and frame duration.
They cannot exercise missing game logic, cartridge quirks or peripherals.

We corrected fixed program banking on [MMC1 submapper 5](https://www.nesdev.org/wiki/Submapper#001:_5_Fixed_PRG)
and legacy SEROM, SHROM and SH1ROM releases. SOROM games now have two
independent RAM banks. Only the battery-backed 8 KiB survives power-off.
Snapshots include both banks. Keep backups of snapshots and battery saves
from older versions.

The [PAL suite](pal-play.md) passed 25 gameplay checks in all 22 locally
matched configurations. An optional, separate Famicom run covered **26 of
922** cases, 19 of which share payloads with the NES set. All 26 completed
the extended replay and matched a reference on at least one sample.
Of 78 sampled edge maps, 75 matched Mesen 2 and 73 matched Nestopia.
Famicom-only results do not count toward US or PAL totals. The three
previously mismatched cases were Golf, Terra Cresta and Tag Team Pro-Wrestling.
The first two had incorrect mirroring. The last used a copier header that
incorrectly declared an MMC1 board. The Japanese
cartridge checks cover standard pad input with NTSC timing. They cannot
verify Famicom-specific accessories.

## What passed

The runner verifies mapper, fixed nametable wiring where recorded, frame
progress, CPU cycle budget and the absence of a CPU halt. At frame 180 it
saves the machine, waits 360 frames, restores, applies a controller sequence
and repeats the active path. Both the end report and the entire serialized
state must repeat byte for byte.

It compares video and CPU RAM with the idle branch. For 113 cases that
needed a longer check, the runner predicted alternate controller paths and
compared a light gun trigger pull with a released gun. It verifies chosen
predictions against actual execution. 571 cases changed the video and 120
changed RAM alone. A RAM change can be just a controller value stored by
the game. A response does not establish that the game reached a playable level.

The optional extended run added 3,600 NTSC or 3,000 PAL frames per case,
**2,474,400 frames** in total before retries. All 691 cases reproduced
the final ten nominal seconds from a late snapshot, including the full
serialized machine state. The script uses ordinary controllers. It can
leave a game paused, on a menu or waiting for a peripheral.

In 27 cases the last six pictures taken five seconds apart were identical.
RAM changed in every one. Both references matched at the middle and end
of all 27 sequences. A separate Power Pad run finished the Stadium Events
100 m race. The Zapper test hit
10 of 10 targets in Duck Hunt. The Arkanoid test checked paddle movement,
launch, prediction and rewind. Paddle conversion time remains approximate.

All 755 local files completed save-state migration checks. The two
builds also agreed on the 3,602-frame startup report for every file.
An earlier test replayed 738 short and 87 extended input movies exactly. The
[seeded fuzzers](fuzzing.md) also test state and timing equivalence.
The original [reviewed end scenes](../RESUME.md#reviewed-game-endings)
covered 1,792,228 frames. Another Super Mario Bros. 3 recording still
desynchronizes. The [expanded playthrough log](playthroughs.md) tracks full
recordings, individual milestones, misses and unresolved cases separately.

## Visual disagreements

The December comparison sampled the 674 cases available then. It used
the same color boundaries and two-frame window as the January comparison,
with different inputs and three samples per game.

| Timing | Samples | First reference | Nestopia | Between references |
| --- | ---: | ---: | ---: | ---: |
| NTSC with pads | 1,953 | 1,741 Mesen 2 | 1,741 | 1,750 |
| PAL | 66 | 58 FCEUmm | 59 | 56 |

Stadium Events used a Power Pad. Original Mesen and FCEUmm matched all
three samples and each other after checking all twelve sensors. Including
those samples, 1,829 of 2,022 edge maps matched at least one reference,
1,776 matched both and 124 were solid against both. In 670 of 674 cases at
least one sample matched one reference. Athena had three solid
pictures. Demon Sword had one solid sample and small differences on two
others. Battletoads & Double Dragon and Snake Rattle ’n Roll also had
no exact primary sample. Both references disagreed with one another on
all three samples in the latter two games.

The local Mesen 2 core crashed during forced PAL initialization. We verified
the region reported by FCEUmm and Nestopia for PAL instead. All comparisons
disable the reference frontends' crosshairs, which previously appeared in
the captured video. No image region is masked. The second Gauntlet board
uses the same temporary header on all cores. A core may apply its own
cartridge database overrides.

Six samples met the review rule. Both references matched each other and
each disagreed with Bloodnes on more than 15% of the combined edge map.
The primary scores retain the original input timing and original files.

| Game | Frames | Follow-up |
| --- | --- | --- |
| Ikari Warriors II | 438 | Earlier input matches both references |
| The Immortal | 438 | Earlier input matches both references |
| Star Soldier | 294, 438 | Earlier input matches both references |
| Chubby Cherub | 438 | Both match when given verified chips instead of the copier image |
| Muppet Adventure | 150 | [Controller read and audio DMA overlap](../RESUME.md#reproducing-a-controller-timing-difference) on neutral input |

Physical controller-poll and video traces are still needed to decide
which timeline matches hardware. The review rule is only a way to prioritize
investigation. Smaller differences and scenes where the references disagree
also need assessment.

## Longer comparisons

We selected all five flagged cases and the four cases without an
exact primary sample for 13 checks apiece on the extended controller
path. Athena and Snake Rattle ’n Roll each matched at least one
reference at ten checkpoints. Battletoads & Double Dragon matched at
five and Demon Sword matched at one. Across the two experiments **674 of 674 available cases**
had an exact edge match at least once. A single matching picture can be
a title screen. It says little about sustained agreement.

Of the 117 samples from those nine cases, 11 met the review rule. Six matched
both cores with earlier reference input. The other five were Chubby Cherub with
the original copier image. Using catalog chips on the references, Nestopia
matched all 13 Chubby Cherub samples and Mesen 2 matched five. Ikari
Warriors II had zero exact matches in the 13 extended samples with original
timing, despite matching in the short run. Keep the two results separate.

## MMC5 interrupts

After implementing the [MMC5 read detector](https://www.nesdev.org/wiki/MMC5),
we repeated all 665 extended cases. Castlevania III changed CPU RAM at
ten checkpoints. Gemfire changed CPU RAM at three checkpoints and CPU
cycles at two of those. No sampled image checksum changed. The earlier
two-core catalog counts above refer to the pre-change build.

A separate before-and-after comparison covered all eight local MMC5
cases at 13 frames apiece, using the same extended controller inputs.
Every edge error against Mesen2 and Nestopia stayed identical at zero
frame tolerance. Nestopia matched 98 of 104 images and Mesen2 matched
53. One solid sample was inconclusive. Each of the two affected games
matched Nestopia at all 13 checkpoints.

The memory comparison was mixed. For example, at Gemfire frame 1,440,
byte $0000 changed from 245 to 244. Nestopia returned 244 and Mesen2
returned 14. At frame 3,840 both references agreed with the old values
of three stack bytes. The detector follows the documented read sequence.
Reconciling those CPU samples needs more evidence.

## Demon Sword timing experiment

The US game reads PPU status ($2002) at $DC85 while waiting for
vertical blank. At the transition to frame 192 the read ends on line
241, dot 1. The CPU sees bit 7 clear. Starting the picture clock one
or two dots later changes which loop iteration catches vblank. The
[PPU timing reference](https://www.nesdev.org/wiki/PPU_frame_timing)
describes how a status read can suppress the vblank flag.

| Extra dots at startup | Read ends on line 241 at dot | Vblank bit | Edge error vs Nestopia at frame 1,140 |
| ---: | ---: | --- | ---: |
| 0 | 1 | Clear | 55.86% |
| 1 | 8 | Set | 1.64% |
| 2 | 9 | Set | 0.10% |

All three settings still diverge later. The references disagree with
each other at all 13 checkpoints. Picking a startup setting by this
single scene would leave the underlying timing question unresolved.

```sh
python3 tests/demon_sword.py "$GAMES"
uv run tests/demon_sword.py "$GAMES" --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA"
```

The first command checks the read and instruction stepping against a
predicted frame in a temporary build. It also checks the default read
on the installed player. The second adds the 13 visual comparisons and
prints the frame followed by edge error fractions in core argument order.
Neither command changes the installed player or catalog scores.

## Reproduction

Use a built binary, Python 3.9+ and a local directory of .nes files or
single-member .zip archives. Keep outputs in an ignored folder. The fetch
option downloads only the pinned XML and checks its SHA-256. Choose fresh
output paths for each run.

```sh
D="$PWD/.cache/my-run"
mkdir -p "$D"
python3 tests/compatibility_test.py
python3 tests/compatibility.py "$GAMES" --fetch --output "$D/base.json" --jobs 8
python3 tools/cart_metadata.py --check
python3 tests/catalog_gaps.py "$GAMES" --report "$D/base.json" --csv "$D/missing.csv"
python3 tests/catalog_boards.py --report "$D/base.json" --output "$D/boards.json"
python3 tests/compatibility.py "$GAMES" --scope famicom --soak --output "$D/japan.json"
```

### January audit

Use the [Libretro cores and headers](testing.md#headless-performance-comparison)
from the speed comparison. Keep the binary fixed for all steps. The
commands below export the same two-controller sequence for every game
in each region. They compare the original images, the alternate Gauntlet
board and the verified chips from files with extra copier data.

```sh
python3 tests/compatibility.py "$GAMES" --soak --output "$D/soak.json"
python3 tests/wasm_suite.py compatibility.py "$GAMES" --soak --output "$D/web.json"
for region in ntsc pal; do
  python3 tests/soak_movies.py "$D/soak.json" --region "$region" --output "$D/$region.jsonl"
done

compare_soak() {
  local name=$1 region=$2 first=$3
  shift 3
  uv run tests/differential.py "$GAMES" "$D/$region.jsonl" --include "$HEADERS" \
    --core "$first" --core "$NESTOPIA" --cases "$D/soak.json" --every-step \
    --check-input-phase --output "$D/$name-edges.jsonl" "$@"
}
compare_soak ntsc ntsc "$MESEN2"
compare_soak pal pal "$FCEUMM" --pal
compare_soak alternate ntsc "$MESEN2" --alternate-boards
compare_soak chips ntsc "$MESEN2" --verify-overdumps
compare_soak palchips pal "$FCEUMM" --pal --verify-overdumps
python3 tests/compatibility.py "$GAMES" --soak --compare "$D/soak.json" --require-comparisons \
  --references "$D/ntsc-edges.jsonl" --references "$D/pal-edges.jsonl" \
  --references "$D/alternate-edges.jsonl" --references "$D/chips-edges.jsonl" \
  --references "$D/palchips-edges.jsonl" --output "$D/january.json" --csv "$D/january.csv"
```

### December audit

The earlier comparisons used a movie set from
[the agent explorer](agents.md#explore-a-library-with-bots).
The phase option runs the extra input experiment without replacing the
primary score.

```sh
python3 tests/outer_banks.py --include "$HEADERS" --core "$MESEN2" --core "$NESTOPIA" --core "$FCEUMM"
python3 tests/mat_host.py --include "$HEADERS" --core "$MESEN" --core "$FCEUMM"

compare_catalog_cases() {
  local name=$1 first=$2 second=$3
  shift 3
  uv run tests/differential.py "$GAMES" "$MOVIES" --include "$HEADERS" \
    --core "$first" --core "$second" --cases "$D/base.json" \
    --check-input-phase --output "$D/$name.jsonl" "$@"
}
compare_catalog_cases ntsc "$MESEN2" "$NESTOPIA"
compare_catalog_cases pal "$FCEUMM" "$NESTOPIA" --pal
compare_catalog_cases mat "$MESEN" "$FCEUMM" --power-pad
compare_catalog_cases alternate "$MESEN2" "$NESTOPIA" --alternate-boards
compare_catalog_cases chips "$MESEN2" "$NESTOPIA" --verify-overdumps
compare_catalog_cases palchips "$FCEUMM" "$NESTOPIA" --pal --verify-overdumps

python3 tests/compatibility.py "$GAMES" --compare "$D/base.json" \
  --references "$D/ntsc.jsonl" --references "$D/pal.jsonl" \
  --references "$D/mat.jsonl" --references "$D/alternate.jsonl" \
  --references "$D/chips.jsonl" --references "$D/palchips.jsonl" \
  --output "$D/results.json" --csv "$D/checklist.csv" --soak --require-comparisons
python3 tests/endings.py "$GAMES" --jobs 6
```

The example assumes a movie for each file, including a mat movie for
Stadium Events. Use original Mesen for `MESEN` and Mesen 2 for `MESEN2`.
Skip empty subsets and their corresponding reference arguments. Add
`--require-all` to the catalog run to write both reports and exit nonzero
if any release is missing. Use `--compare` against the previous results
to detect lost replays, changed signatures, lost matches, new review
flags or changes to the reference settings. Keep the same input movies,
core versions, frontend and time window when comparing builds.

For duplicate archives, `--compare` prefers the prior archive within
the same match category. This keeps the recorded input path stable.
In the December run two ZIPs of Wheel of Fortune Family Edition contained
identical iNES bytes. Their independently generated test movies differed.
The runner compared the original movie again and retained the new one
as a separate replay. Use `--soak` when the baseline includes it.

For the follow-up, run the following in the same shell. These commands
assume the flagged subset is NTSC only and both regions have static cases.
The exporter skips alternate headers. The verifier reports an error if
an alternate board needs a follow-up that it cannot verify.

```sh
(
  for region in ntsc pal; do
    MOVIES="$D/$region-static-movies.jsonl"
    python3 tests/soak_movies.py "$D/results.json" --region "$region" --static-only --output "$MOVIES"
    if [ "$region" = pal ]; then
      compare_catalog_cases pal-static "$FCEUMM" "$NESTOPIA" --pal
    else
      compare_catalog_cases ntsc-static "$MESEN2" "$NESTOPIA"
    fi
  done
  MOVIES="$D/review.jsonl"
  python3 tests/soak_movies.py "$D/results.json" --region ntsc --review-only --output "$MOVIES"
  compare_catalog_cases extended "$MESEN2" "$NESTOPIA" --every-step
  compare_catalog_cases extended-chips "$MESEN2" "$NESTOPIA" --every-step --verify-overdumps
)
python3 tests/soak_review.py "$D/results.json" --review "$D/extended.jsonl" \
  --static "$D/ntsc-static.jsonl" --static "$D/pal-static.jsonl" --output "$D/followup.json"
```

The loader's generated legacy wiring table uses cartridge CRC, mapper and
chip sizes. Explicit NES 2.0 headers take precedence. Back up existing
snapshots before upgrading. Snapshots created with incorrect board wiring
or a different region may be rejected. No original cartridge files are edited.

## Additional Famicom cartridge diagnostics

The separate Famicom checklist includes six configurations using
[Irem G-101](https://www.nesdev.org/wiki/INES_Mapper_032) and six using
[Konami VRC1](https://www.nesdev.org/wiki/VRC1). The original test code in
`tests/outer_banks.py` writes program and graphics bank registers, then
reads back page markers and tests nametable aliases. All three new tests
passed on Bloodnes. These checks do not add any replayed cartridges.

* All three external cores agreed on VRC1.
* Mesen 2 and FCEUmm matched standard G-101. Nestopia selected the lower
  graphics bank when the test used the eighth bank bit.
* For [Major League](https://www.nesdev.org/wiki/Submapper#032:_Irem_G101)
  the documented wiring fixes the upper nametable and ignores writes to
  $9000. Mesen 2 matched the program layout. Nestopia matched the
  nametable aliases. None of the three matched the full diagnostic.
  The test uses 128 KiB each of program and graphics data. An actual
  cartridge would help verify both behaviors.
