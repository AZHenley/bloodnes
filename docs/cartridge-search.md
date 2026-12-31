# Missing cartridges and revisions

The December 31, 2026 [audit](compatibility.md) left **486 NES configurations**
unavailable. A catalog match identifies which cartridge to look for. Only a
successful replay can add test coverage.

| Missing NES cases | NTSC | PAL | Total |
| --- | ---: | ---: | ---: |
| Retail | 109 | 353 | 462 |
| Prototype only | 17 | 6 | 23 |
| Competition | 1 | 0 | 1 |
| All | 127 | 359 | 486 |

We classified a case as retail when at least one eligible cartridge lacks
both the prototype flag and the competition subclass. This is a proxy for
retail status in the pinned 2016 catalog. US retail labels have 619 of 675
represented. The original 619 of 677 includes two additional targets,
[Virus](https://arcade.vastheman.com/minimaws/softwarelist/nes/virus) and
[Nintendo World Championships 1990](https://arcade.vastheman.com/minimaws/softwarelist/nes/nwc90).

## Priorities

* [Baseball](https://arcade.vastheman.com/minimaws/softwarelist/nes/baseball)
  and [Popeye Rev A](https://arcade.vastheman.com/minimaws/softwarelist/nes/popeye)
  each supply both an NTSC and a PAL case. The Japanese copies in the audit
  have different payloads. [Soccer](https://arcade.vastheman.com/minimaws/softwarelist/nes/soccer1)
  spans the NES and Famicom inventories.
* [Super Spike V'Ball / Nintendo World Cup](https://nescartdb.com/profile/view/767/super-spike-vball-nintendo-world-cup)
  is the only missing mapper 47 case. Look for NES-QJ-USA, 512 KiB,
  CRC32 `407D6FFD`. The similarly named local file contains 256 KiB.
* Super Mario Bros. / Tetris / Nintendo World Cup covers mapper 37. The
  [first PAL version](https://arcade.vastheman.com/minimaws/softwarelist/nes/smbtnwca)
  has CRC32 `73298C87`. [Revision A](https://nescartdb.com/profile/view/3809/super-mario-bros-tetris-nintendo-world-cup)
  has `F46EF39A`. Both use 512 KiB. The German label NES-ZZ-FRG occurs on both.
* The competition cartridge is the only mapper 105 case. Its CRC32 is
  `0B0E128F`. All three mappers have synthetic tests.

## US retail titles without a replay

These 56 titles account for 61 configurations. Five have two missing
revisions each. The table links checksums to cartridge records. CRC32 helps
with quick identification. Verify the full headerless SHA-1 in the CSV.

| Title | US cartridge | CRC32 by version |
| --- | --- | --- |
| Athena | NES-AN-USA | [`27DDF227`](https://arcade.vastheman.com/minimaws/softwarelist/nes/athena) |
| Bard's Tale, The: Tales of the Unknown | NES-ET-USA | [`9B821A83`](https://arcade.vastheman.com/minimaws/softwarelist/nes/brdtale) |
| Baseball | NES-BA-USA | [`AFDCBD24`](https://arcade.vastheman.com/minimaws/softwarelist/nes/baseball) |
| Battleship | NES-BH-USA | [`50CCC8ED`](https://arcade.vastheman.com/minimaws/softwarelist/nes/bshipu) |
| Bigfoot | NES-A8-USA | [`C42E648A`](https://arcade.vastheman.com/minimaws/softwarelist/nes/bigfootu) |
| Bomberman | NES-BM-USA | [`DB9DCF89`](https://arcade.vastheman.com/minimaws/softwarelist/nes/bombman) |
| Bucky O'Hare | NES-56-USA | [`E19EE99C`](https://arcade.vastheman.com/minimaws/softwarelist/nes/buckyu) |
| Caesars Palace | NES-C9-USA | [`DB1D03E5`](https://arcade.vastheman.com/minimaws/softwarelist/nes/caesars) |
| Caveman Games | NES-UQ-USA | [`D1EA84C3`](https://arcade.vastheman.com/minimaws/softwarelist/nes/cavegame) |
| Championship Bowling | NES-1F-USA | [`EAC38105`](https://arcade.vastheman.com/minimaws/softwarelist/nes/champbwl) |
| Cyberball | NES-4Y-USA | [`88338ED5`](https://arcade.vastheman.com/minimaws/softwarelist/nes/cyberbal) |
| Demon Sword | NES-DO-USA | [`4681691A`](https://arcade.vastheman.com/minimaws/softwarelist/nes/demnswrd) |
| Die Hard | NES-57-USA | [`085DE7C9`](https://arcade.vastheman.com/minimaws/softwarelist/nes/diehardu) |
| Fester's Quest | NES-EQ-USA | [`B6BF5137`](https://arcade.vastheman.com/minimaws/softwarelist/nes/festrqstu) |
| Flintstones, The: The Surprise at Dinosaur Peak! | NES-FT-USA | [`DAB84A9C`](https://arcade.vastheman.com/minimaws/softwarelist/nes/flintsdpu) |
| Golf | NES-GF-USA | [`E7D2C49D`](https://arcade.vastheman.com/minimaws/softwarelist/nes/golfu) |
| Home Alone | NES-6N-USA | [`CA5EDBFC`](https://arcade.vastheman.com/minimaws/softwarelist/nes/homea1), [Rev A `F31D36A3`](https://arcade.vastheman.com/minimaws/softwarelist/nes/homea) |
| Infiltrator | NES-IF-USA | [`DF64963B`](https://arcade.vastheman.com/minimaws/softwarelist/nes/infiltrt) |
| Jaws | NES-JA-USA | [`27D14A54`](https://arcade.vastheman.com/minimaws/softwarelist/nes/jaws) |
| Jeopardy! | NES-JP-USA | [`B5D10D5C`](https://arcade.vastheman.com/minimaws/softwarelist/nes/jeopardy1), [Rev A `2A662AC7`](https://arcade.vastheman.com/minimaws/softwarelist/nes/jeopardy) |
| Joust | NES-JU-USA | [`BE387AF0`](https://arcade.vastheman.com/minimaws/softwarelist/nes/joust) |
| Karnov | NES-KV-USA | [`548A2C3C`](https://arcade.vastheman.com/minimaws/softwarelist/nes/karnov) |
| Kung-Fu Heroes | NES-CE-USA | [`AA74A4D8`](https://arcade.vastheman.com/minimaws/softwarelist/nes/kungfuh) |
| M.U.S.C.L.E.: Tag Team Match | NES-MS-USA | [`8FF31896`](https://arcade.vastheman.com/minimaws/softwarelist/nes/muscle) |
| Mad Max | NES-3M-USA | [`026E41C5`](https://arcade.vastheman.com/minimaws/softwarelist/nes/madmax) |
| Magic Johnson's Fast Break | NES-JF-USA | [`C6C2EDB5`](https://arcade.vastheman.com/minimaws/softwarelist/nes/magicjfb) |
| Magmax | NES-MM-USA | [`81389607`](https://arcade.vastheman.com/minimaws/softwarelist/nes/magmax) |
| Mario Is Missing! | NES-MQ-USA | [`2055971A`](https://arcade.vastheman.com/minimaws/softwarelist/nes/mariomisu) |
| Mighty Bomb Jack | NES-BJ-USA | [`AAC2E75E`](https://arcade.vastheman.com/minimaws/softwarelist/nes/mightybju) |
| Miracle Piano Teaching System, The | NES-9M-USA | [`92C138E4`](https://arcade.vastheman.com/minimaws/softwarelist/nes/miraclep) |
| Pipe Dream | NES-4P-USA | [`BCE77871`](https://arcade.vastheman.com/minimaws/softwarelist/nes/pipedrem) |
| Popeye | NES-PP-USA | [Rev A `70860FCA`](https://arcade.vastheman.com/minimaws/softwarelist/nes/popeye) |
| Punch-Out!! | NES-QP-USA | [`B95E9E7F`](https://arcade.vastheman.com/minimaws/softwarelist/nes/punchoutu) |
| Rescue: The Embassy Mission | NES-HZ-USA | [`63FCC0DD`](https://arcade.vastheman.com/minimaws/softwarelist/nes/rescueu) |
| RoboCop 2 | NES-2C-USA | [`B4CDF95F`](https://arcade.vastheman.com/minimaws/softwarelist/nes/robocop2ua), [Rev A `990985C0`](https://arcade.vastheman.com/minimaws/softwarelist/nes/robocop2u) |
| Rollergames | NES-U5-USA | [`AA4997C1`](https://arcade.vastheman.com/minimaws/softwarelist/nes/rollergu) |
| Sesame Street Countdown | NES-85-USA | [`5CF6A82E`](https://arcade.vastheman.com/minimaws/softwarelist/nes/sesame) |
| Shooting Range | NES-ZS-USA | [`851EB9BE`](https://arcade.vastheman.com/minimaws/softwarelist/nes/shootrng) |
| Short Order / Eggsplode! | NES-OR-USA | [`6435C095`](https://arcade.vastheman.com/minimaws/softwarelist/nes/eggsplod) |
| Simpsons, The: Bart vs. The World | NES-Y9-USA | [`7416903F`](https://arcade.vastheman.com/minimaws/softwarelist/nes/bartvswu) |
| Sky Kid | NES-SY-USA | [`3322105A`](https://arcade.vastheman.com/minimaws/softwarelist/nes/skykid) |
| Snow Brothers | NES-7L-USA | [`1DAC6208`](https://arcade.vastheman.com/minimaws/softwarelist/nes/snowbrosu) |
| Soccer | NES-SC-USA | [`657F7875`](https://arcade.vastheman.com/minimaws/softwarelist/nes/soccer1) |
| Spelunker | NES-SU-USA | [`99D15A91`](https://arcade.vastheman.com/minimaws/softwarelist/nes/spelunkr) |
| Spider-Man: Return of the Sinister Six | NES-RX-USA | [`D679627A`](https://arcade.vastheman.com/minimaws/softwarelist/nes/spidermnu) |
| Spy Hunter | NES-HU-USA | [`C7197FB1`](https://arcade.vastheman.com/minimaws/softwarelist/nes/spyhunt) |
| Spy vs. Spy | NES-SP-USA | [`C4A02712`](https://arcade.vastheman.com/minimaws/softwarelist/nes/spyvsspyu) |
| Star Voyager | NES-SV-USA | [`B1723338`](https://arcade.vastheman.com/minimaws/softwarelist/nes/starvoyg) |
| Super Spike V'Ball / Nintendo World Cup | NES-QJ-USA | [`407D6FFD`](https://arcade.vastheman.com/minimaws/softwarelist/nes/spiknwc) |
| Sword Master | NES-8S-USA | [`465E5483`](https://arcade.vastheman.com/minimaws/softwarelist/nes/swordmstu) |
| T2: Terminator 2: Judgment Day | NES-62-USA | [`EA27B477`](https://arcade.vastheman.com/minimaws/softwarelist/nes/term2u) |
| Terra Cresta | NES-TQ-USA | [`2A46B57F`](https://arcade.vastheman.com/minimaws/softwarelist/nes/terracrs) |
| Thunder & Lightning | NES-4T-USA | [`D80B44BC`](https://arcade.vastheman.com/minimaws/softwarelist/nes/thndlght) |
| Tiger-Heli | NES-TI-USA | [`C3C7A568`](https://arcade.vastheman.com/minimaws/softwarelist/nes/tigerhelu) |
| Top Gun | NES-TG-USA | [`4E22368D`](https://arcade.vastheman.com/minimaws/softwarelist/nes/topgunua), [Rev A `CF6D0D7A`](https://arcade.vastheman.com/minimaws/softwarelist/nes/topgunu) |
| Wheel of Fortune | NES-WF-USA | [`FBF8A785`](https://arcade.vastheman.com/minimaws/softwarelist/nes/wheelfora), [Rev A `3368F7FB`](https://arcade.vastheman.com/minimaws/softwarelist/nes/wheelfor) |

## Reproduce the search

Use the JSON files from the NES and optional Famicom audits. Choose fresh
output filenames for each run. The first command downloads metadata only.

```sh
python3 tests/catalog_search.py --report "$D/results.json" --fetch --csv "$D/nes-search.csv"
python3 tests/catalog_search.py --report "$D/japan.json" --csv "$D/famicom-search.csv"
```

[No-Intro](catalog-triage.md) matched the combined chip size and SHA-1 of
464 NES cases. [MAME](https://github.com/mamedev/mame/blob/f8e4e45120768779b55cdfd682e505f26216baf3/hash/nes.xml)
matched ordered program and graphics chips for those 464 and 19 more.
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
