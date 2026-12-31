# Bloodnes and JSNES

[Testing](testing.md) · [Licensed games](compatibility.md) · [Individual timings](jsnes.csv)

Bloodnes at `065584f` and [JSNES 3.1.0](https://www.npmjs.com/package/jsnes/v/3.1.0)
ran on the same Apple M5 Max. These are headless runs using Node.js 24.24.0
for JSNES. They measure simulation throughput, excluding the browser,
display refresh, input latency and speaker playback.

## Speed

| Game | Bloodnes FPS | JSNES FPS, fresh Node | JSNES FPS, warm Node |
| --- | ---: | ---: | ---: |
| The Legend of Zelda | 5,259 | 2,955 | 4,161 |
| Mega Man | 5,288 | 3,660 | 5,527 |
| Super Mario Bros. 3 | 4,544 | 3,507 | 4,182 |
| Mega Man III | 3,946 | 3,059 | 3,616 |
| **Geometric mean** | **4,725** | **3,282** | **4,319** |

Both emulators received identical cartridge bytes and [controller scripts](../tests/gameplay.py).
Each generated 256×240 pictures and 48 kHz audio. The hosts counted audio samples
and sampled the same grid of pixels. Each game had four measured 1,500-frame
runs. Each row reports the median. Game progress and audio channel counts may
differ between emulators.

- The fresh runs include startup. The programs alternated order after a separate
  120-frame trial. Each script changed the sampled output compared with idle play.
- The warm runs give Node two full untimed runs per game and reuse that process
  for four more. Each run creates a new NES and loads the cartridge from memory.
  This excludes Node startup, import and file reads. The Bloodnes number still
  includes startup. JSNES produced identical video checksums and sample counts
  in the two timing modes for each game.

## Hardware checks

| Test | Bloodnes | JSNES |
| --- | ---: | ---: |
| AccuracyCoin | 147/147 | 134/147 |
| Cartridge identification and memory (Holy Mapperel) | 35/35 | 0/35 |
| Konami VRC2 and VRC4 wiring and interrupts | 9/9 | 0/9 |

[JSNES describes a 134-test build](https://github.com/bfirsh/jsnes#readme).
Both emulators ran the same [147-test revision](https://github.com/100thCoin/AccuracyCoin/tree/725a87f04f9162a46c665d032056f3b1858281cb)
here. The screen and RAM agreed after 5,400 frames. JSNES had 13 explicit failures.

The cartridge checks require an exact hardware report. JSNES rejected eight
Holy Mapperel ROMs with unsupported mappers. The other 27 returned different
reports after 450 frames, including boards with extra RAM. For example, one
NROM probe detected 8 KiB of writable memory on a cartridge with none. An
additional run at 1,800 frames still had zero exact matches. All nine VRC
probes required unsupported mappers. These counts describe hardware behavior
and cannot be converted to percentages of playable games.

## Licensed game checks

| Measurement | Bloodnes | JSNES |
| --- | ---: | ---: |
| Finished 360 frames | 649/649 | 631/649 |
| Exact picture boundary matches on eligible samples | 1,785/1,829 (97.6%) | 1,603/1,829 (87.6%) |
| Same measure restricted to runs both finished | 1,736/1,778 | 1,603/1,778 |

We ran the 649 available [licensed NTSC configurations](compatibility.md)
with the same controller script. These are cartridge configurations, including
different revisions and board variants. The script presses Start twice and
then tries movement and action buttons. **Six seconds can expose crashes and
rendering differences. It cannot establish full-game compatibility.** The
test covers no PAL configurations.

Both players and both references got the same temporary cartridge. The test
verifies the chip payload against the catalog, trims verified duplicate or
extra data, clears old copier text and uses the catalog mapper. No local
cartridges are modified.

- JSNES reported invalid opcodes in 12 cases, including Xexyz, RoboCop 3
  and Teenage Mutant Ninja Turtles III. Each exception repeated in a separate
  Node process with default JSNES settings and the original cartridge file.
- JSNES rejected six configurations on mappers 13, 47, 69 and 206. Three of
  these, R.B.I. Baseball, Ring King and one Gauntlet variant, use mapper 206.
  Their local files declare mapper 4 and completed the short JSNES trial with
  those headers. The other three still failed to load.

At frames 180, 300 and 360 we compared boundaries between adjacent colors,
ignoring the outer eight pixels on each side to avoid differences in TV
cropping. A checkpoint qualifies only when both Mesen 2 and Nestopia show
the same nonuniform boundary pattern within two frames of the target. The
candidate must show one such pattern at the target frame. There were 1,829
eligible samples out of 1,947. A failed run gets no credit for its samples.
Bloodnes matched more checkpoints on 83 configurations, JSNES on six, and
they tied on 560. Input timing, startup differences and game progress can
all change the picture. Agreement between emulators is a useful check, and
hardware capture would provide stronger evidence.

### Cases worth checking on hardware

These are the six cases where JSNES matched more reference pictures.
The frame numbers identify samples matched by JSNES alone.

| Game | Frames |
| --- | --- |
| Ninja Crusaders | 300, 360 |
| Bigfoot | 360 |
| Jackie Chan's Action Kung Fu | 300 |
| Isolated Warrior | 180 |
| Kirby's Adventure | 180 |
| Muppet Adventure: Chaos at the Carnival | 180 |

## Reproduce the comparison

Use the [README comparison](testing.md#readme-comparison) game variables
and the [Libretro host setup](testing.md#headless-performance-comparison).
The catalog test uses the [pinned NesCartDB file](compatibility.md) at
`.cache/licensed/nes.xml`. The hardware tests expect the local test suites
under `$BLOODNES_ROMS` in `Diagnostics/extra`, `HolyMapperel` and
`Hardware/vrctest`. All three use the checksums in `tests/`.

With Node, npm and uv on PATH, run from the repository root.

```sh
./dev build
mkdir -p .cache/jsnes
npm pack jsnes@3.1.0 --ignore-scripts --pack-destination .cache/jsnes
tar -xzf .cache/jsnes/jsnes-3.1.0.tgz -C .cache/jsnes
JSNES=.cache/jsnes/package
python3 tests/compare.py "$ZELDA" "$MEGAMAN" --pair "$SMB3" "$MEGAMAN3" \
  --native-video --frames 1500 --trials 4 --jsnes "$JSNES" --output .cache/jsnes/results.json
python3 tests/jsnes_checks.py "$JSNES" --warm "$ZELDA" "$MEGAMAN" "$SMB3" "$MEGAMAN3"
python3 tests/diagnostics.py --accuracycoin
python3 tests/mapperel.py
python3 tests/vrc.py
python3 tests/jsnes_checks.py "$JSNES"
uv run tests/jsnes_catalog.py "$JSNES" "$GAMES" --include "$HEADERS" \
  --core "$MESEN2" --core "$NESTOPIA" --jobs 8 --output .cache/jsnes/catalog.json
```
