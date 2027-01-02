# Missing cartridges and revisions

The January 2, 2027 [audit](compatibility.md) left **436 NES configurations**
unavailable. A catalog match identifies which cartridge to look for. Only a
successful replay can add test coverage.

| Missing NES cases | NTSC | PAL | Total |
| --- | ---: | ---: | ---: |
| Retail | 62 | 350 | 412 |
| Prototype only | 17 | 6 | 23 |
| Competition | 1 | 0 | 1 |
| All | 80 | 356 | 436 |

We classified a case as retail when at least one eligible cartridge lacks
both the prototype flag and the competition subclass. This is a proxy for
retail status in the pinned 2016 catalog. We replayed 666 of 675 US retail
titles. The broader count of 666 out of 677 includes two additional targets,
[Virus](https://arcade.vastheman.com/minimaws/softwarelist/nes/virus) and
[Nintendo World Championships 1990](https://arcade.vastheman.com/minimaws/softwarelist/nes/nwc90).

## Priorities

* [Soccer](https://arcade.vastheman.com/minimaws/softwarelist/nes/soccer1)
  spans the NES and Famicom inventories. Its payload CRC32 is `657F7875`.
* Super Mario Bros. / Tetris / Nintendo World Cup still lacks
  [Revision A](https://nescartdb.com/profile/view/3809/super-mario-bros-tetris-nintendo-world-cup),
  CRC32 `F46EF39A`. The [first PAL version](https://arcade.vastheman.com/minimaws/softwarelist/nes/smbtnwca)
  with CRC32 `73298C87` passed the new tests. Both use 512 KiB. The
  German label NES-ZZ-FRG occurs on both.
* The competition cartridge is the only missing mapper 105 case. Its
  CRC32 is `0B0E128F`. We have a synthetic test for the board.

An earlier run added Baseball and Popeye Rev A in both regions plus the
US and PAL multicarts. The [gameplay checks](pal-play.md) exercise each
selection on both cartridges.

## US retail titles without a replay

These nine titles account for 11 missing configurations. Jeopardy! and
Wheel of Fortune each have two revisions. CRC32 helps with quick
identification. Verify the full headerless SHA-1 in the CSV.

| Title | US cartridge | CRC32 by version |
| --- | --- | --- |
| Jeopardy! | NES-JP-USA | [`B5D10D5C`](https://arcade.vastheman.com/minimaws/softwarelist/nes/jeopardy1), [Rev A `2A662AC7`](https://arcade.vastheman.com/minimaws/softwarelist/nes/jeopardy) |
| Karnov | NES-KV-USA | [`548A2C3C`](https://arcade.vastheman.com/minimaws/softwarelist/nes/karnov) |
| Punch-Out!! | NES-QP-USA | [`B95E9E7F`](https://arcade.vastheman.com/minimaws/softwarelist/nes/punchoutu) |
| Simpsons, The: Bart vs. The World | NES-Y9-USA | [`7416903F`](https://arcade.vastheman.com/minimaws/softwarelist/nes/bartvswu) |
| Sky Kid | NES-SY-USA | [`3322105A`](https://arcade.vastheman.com/minimaws/softwarelist/nes/skykid) |
| Soccer | NES-SC-USA | [`657F7875`](https://arcade.vastheman.com/minimaws/softwarelist/nes/soccer1) |
| Spy Hunter | NES-HU-USA | [`C7197FB1`](https://arcade.vastheman.com/minimaws/softwarelist/nes/spyhunt) |
| Spy vs. Spy | NES-SP-USA | [`C4A02712`](https://arcade.vastheman.com/minimaws/softwarelist/nes/spyvsspyu) |
| Wheel of Fortune | NES-WF-USA | [`FBF8A785`](https://arcade.vastheman.com/minimaws/softwarelist/nes/wheelfora), [Rev A `3368F7FB`](https://arcade.vastheman.com/minimaws/softwarelist/nes/wheelfor) |

## Reproduce the search

Use the JSON files from the NES and optional Famicom audits. Choose fresh
output filenames for each run. The first command downloads metadata only.

```sh
python3 tests/catalog_search.py --report "$D/results.json" --fetch --csv "$D/nes-search.csv"
python3 tests/catalog_search.py --report "$D/japan.json" --csv "$D/famicom-search.csv"
```

[No-Intro](catalog-triage.md) matched the combined chip size and SHA-1 of
414 NES cases. [MAME](https://github.com/mamedev/mame/blob/f8e4e45120768779b55cdfd682e505f26216baf3/hash/nes.xml)
matched ordered program and graphics chips for those 414 and 19 more.
Repeated mappings of the same chip count once. Region, timing and board
come from the audit. Identical chips may appear under other names or markets.
MAME credits BootGod for cartridge data, so these sources overlap.

The three remaining NES records have individual prototype profiles for
[Astyanax](https://nescartdb.com/profile/view/4728/astyanax),
[Captain Planet and the Planeteers](https://nescartdb.com/profile/view/4727/captain-planet-and-the-planeteers)
and [Tecmo Super Bowl](https://nescartdb.com/profile/view/4700/tecmo-super-bowl).

Of 896 missing Famicom cases, 888 matched both indexes and four more matched
MAME alone. Four others use [Taito X1-017](https://www.nesdev.org/wiki/INES_Mapper_082).
The older mapper 82 records below agree with MAME on graphics chips but
differ on program chip hashes. Keep the alternate mapper 552 layout separate
until verified with game data.

| Historical record | MAME comparison |
| --- | --- |
| [Kyuukyoku Harikiri Koushien](https://nesdir.github.io/8CA72D80_Japan.html) | [khkoshn](https://arcade.vastheman.com/minimaws/softwarelist/nes/khkoshn) |
| [Kyuukyoku Harikiri Stadium III](https://nesdir.github.io/2BB3DABE_Japan.html) | [khstad3](https://arcade.vastheman.com/minimaws/softwarelist/nes/khstad3) |
| [Kyuukyoku Harikiri Stadium Heisei Gannen Ban](https://nesdir.github.io/0BBF80CB_Japan.html) | [khstadh](https://arcade.vastheman.com/minimaws/softwarelist/nes/khstadh) |
| [SD Keiji Blader](https://nesdir.github.io/05F04EAC_Japan.html) | [sdkeiji](https://arcade.vastheman.com/minimaws/softwarelist/nes/sdkeiji) |
