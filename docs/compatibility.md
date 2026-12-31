# Licensed NES compatibility

The December 30, 2026 run covered **630 of 1,127 catalog configurations**.
Each available case completed a deterministic input and save-state replay.
**497 configurations were unavailable**. These counts measure test coverage.
They cannot establish that every level, peripheral, timing edge or ending works.

## Scope

The benchmark uses a [pinned copy of BootGod's NesCartDB](https://github.com/TASEmulators/BizHawk/blob/c6987c8e432adf1112abcd1bc7f81f3aa1793536/Assets/gamedb/NesCarts.xml)
dated August 20, 2016. It includes licensed NES-NTSC, NES-PAL-A and NES-PAL-B
cartridges marked as good dumps, including competition and multicart entries.
It excludes unreleased games, test carts and Famicom hardware. The database
is a historical inventory and may omit official releases.

Each case combines the SHA-1 of the program and graphics chips, the mapper ID
and NTSC or PAL timing. Two markets with identical chips, mapper and timing share
a case. The report preserves the individual market labels. Revisions with
different content are separate. Gauntlet has identical game data on two boards.
For its second case the runner builds a temporary header for the other board.

| Measurement | Result |
| --- | ---: |
| Distinct payloads replayed | 611 / 1,105 |
| NTSC configurations replayed | 612 / 749 |
| PAL configurations replayed | 18 / 378 |
| US title labels with at least one revision replayed | 609 / 677 |
| Cartridge mapper IDs exercised with catalog games | 15 / 18 |
| Configurations with a separate two-core comparison | 628 / 630 |
| Reviewed ending recordings matched | 15 / 15 across 12 games |

The 706 local files yielded 605 exact matches and six with repeated copies of
the same chip. The benchmark accepts a repetition only if the halves are
byte-identical and reduction produces a unique catalog match. It runs the
original file. The other 95 files receive no catalog credit. All 18 PAL
runs used region overrides on shared game data. The missing cases comprise
137 NTSC and 360 PAL configurations covering 494 distinct payloads.
Mappers 37, 47 and 105 have synthetic tests but no matching local game.

## What passed

The runner verifies mapper, fixed nametable wiring where recorded, frame
progress, CPU cycle budget and the absence of a CPU halt. At frame 180 it
saves the machine, waits 360 frames, restores, applies a controller sequence
and repeats the active path. Both the end report and the entire serialized
state must repeat byte for byte.

It compares video and CPU RAM with the idle branch. For 107 cases that
needed a longer check, the runner predicted alternate controller paths and
compared a light gun trigger pull with a released gun. It verifies chosen
predictions against actual execution. 520 cases changed the video and 110
changed RAM alone. A RAM change can be just a controller value stored by
the game. A response does not establish that the game reached a playable level.

The broader 706-file test had no startup halts. Of 793 previous agent movies,
789 matched immediately. The four changed movies were The Adventures of
Gilligan's Island, Starship Hector, Super Cars and Total Recall. The new wiring
improved agreement with one or both reference cores in all four. All 793
movies then reproduced the new results. The 15 reviewed end scenes still
matched over 946,956 frames. Stadium Events also passed the Power Pad race,
stationary control and replay tests.

## Visual disagreements

The following counts use only licensed cases. They measure exact agreement
on the locations of neighboring pixel color changes within a two-frame
window. The comparison is insensitive to some palette errors. Solid screens
stay in the denominator and never earn exact matches.

| Timing | Samples | First reference | Nestopia | Between references |
| --- | ---: | ---: | ---: | ---: |
| NTSC | 1,830 | 1,639 Mesen 2 | 1,601 | 1,608 |
| PAL | 54 | 35 FCEUmm | 37 | 34 |

The local Mesen 2 core crashed during forced PAL initialization. The PAL
run used FCEUmm and Nestopia and checked both cores' region reports.
Stadium Events used accessory input outside the two-pad comparison.
Gauntlet's second board was tested separately in Bloodnes.

Five samples met the review rule. Both references matched each other and
each disagreed with Bloodnes on more than 15% of the combined edge map.
Moving the reference inputs one frame earlier produced exact matches on
four. The primary scores retain the original timing.

| Game | Frames | Follow-up |
| --- | --- | --- |
| Ikari Warriors II | 438 | Earlier input matches both references |
| The Immortal | 438 | Earlier input matches both references |
| Star Soldier | 294, 438 | Earlier input matches both references |
| Muppet Adventure | 150 | [Controller read and audio DMA overlap](../RESUME.md#reproducing-a-controller-timing-difference) on neutral input |

Physical controller-poll and video traces are still needed to decide
which timeline matches hardware. The review rule is only a way to prioritize
investigation. Smaller differences and scenes where the references disagree
also need assessment.

## Reproduction

Use a built binary, Python 3.9+ and a local directory of .nes files or
single-member .zip archives. Keep outputs in an ignored folder. The fetch
option downloads only the pinned XML and checks its SHA-256. Choose fresh
output paths for each run.

```sh
D=.cache/my-run
mkdir -p "$D"
python3 tests/compatibility_test.py
python3 tests/compatibility.py "$GAMES" --fetch --output "$D/base.json" --jobs 8
python3 tools/cart_metadata.py --check
```

For independent comparisons use trusted libretro cores, their header
directory and a movie set from [the agent explorer](../README.md#compare-bot-movies-across-cores).
Keep the binary fixed for all steps. The phase option runs the extra
input experiment without replacing the primary score.

```sh
uv run tests/differential.py "$GAMES" "$MOVIES" --include "$HEADERS" \
  --core "$MESEN2" --core "$NESTOPIA" --cases "$D/base.json" \
  --check-input-phase --output "$D/ntsc.jsonl"
uv run tests/differential.py "$GAMES" "$MOVIES" --include "$HEADERS" \
  --core "$FCEUMM" --core "$NESTOPIA" --cases "$D/base.json" \
  --pal --output "$D/pal.jsonl"
python3 tests/compatibility.py "$GAMES" --compare "$D/base.json" \
  --references "$D/ntsc.jsonl" --references "$D/pal.jsonl" \
  --output "$D/results.json" --csv "$D/checklist.csv" --require-all
python3 tests/endings.py "$GAMES" --jobs 6
```

The strict command writes both reports and exits nonzero when a catalog
case is missing. Omit `--require-all` for a local regression run. Use
`--compare` with the preceding results to flag lost replays, changed
signatures, lost comparisons and new review frames. Reference inputs
must have the same executable hash, region and archive hash and two
distinct core hashes. Use the same movies and core versions across builds.

The loader's generated legacy wiring table uses cartridge CRC, mapper and
chip sizes. Explicit NES 2.0 headers take precedence. Back up existing
snapshots before upgrading. Snapshots created with incorrect board wiring
or a different region may be rejected. No original cartridge files are edited.
