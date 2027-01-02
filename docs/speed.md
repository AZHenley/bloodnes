# Speed by game

[README comparison](../README.md#speed-and-compatibility) · [Native trials](head-to-head.csv) · [Chrome trials](browser-rates.json) · [Cartridge hashes and script IDs](../tests/speed_games.csv)

Bloodnes led the five native engines on **31 of 50 games**. Lemurs led on
the other 19. Bloodnes was faster than FCEUmm, Nestopia and Mesen 2 on all
50 games. In Chrome, Bloodnes WebAssembly led JSNES on all 50.

Each cell shows median FPS for a 1,500-frame input script on an Apple M5 Max.
Bold marks the highest rate within each group. The five [native columns](testing.md#readme-comparison)
use ten trials including process startup. The two [Chrome columns](web.md#speed)
use four timed trials after warmup. Both groups use the same unmodified
cartridges and inputs. Games may reach different scenes.

| Game | Bloodnes | Lemurs | FCEUmm | Nestopia | Mesen 2 | Bloodnes Wasm | JSNES |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | **63,238** | 53,179 | 18,388 | 4,448 | 920 | **28,812** | 4,758 |
| The Legend of Zelda | 55,686 | **55,880** | 17,683 | 5,059 | 968 | **28,143** | 3,832 |
| Mega Man | 56,730 | **62,216** | 20,712 | 4,641 | 900 | **28,169** | 4,808 |
| Super Mario Bros. 3 | 40,681 | **50,730** | 17,319 | 3,286 | 878 | **22,272** | 4,019 |
| Mega Man III | **50,950** | 40,953 | 14,355 | 3,053 | 900 | **26,042** | 3,421 |
| Super Mario Bros. | **99,989** | 82,712 | 23,772 | 5,469 | 1,011 | **38,071** | 8,831 |
| Contra | 38,647 | **41,637** | 14,131 | 4,383 | 875 | **21,946** | 3,963 |
| Castlevania | 31,614 | **42,350** | 14,009 | 4,156 | 867 | **18,727** | 3,205 |
| Metroid | 46,318 | **61,097** | 18,704 | 4,715 | 903 | **24,410** | 5,906 |
| Battletoads | **41,944** | 41,531 | 17,870 | 5,072 | 868 | **22,288** | 3,457 |
| Kirby's Adventure | 27,708 | **39,151** | 13,468 | 2,823 | 836 | **16,741** | 2,864 |
| Ninja Gaiden | **63,302** | 58,960 | 14,418 | 4,521 | 912 | **29,703** | 3,958 |
| Gradius | **75,210** | 70,371 | 14,281 | 4,450 | 897 | **32,363** | 6,470 |
| Adventure Island | 67,765 | **79,771** | 22,123 | 4,694 | 937 | **31,381** | 7,428 |
| Balloon Fight | **139,329** | 107,459 | 25,916 | 4,758 | 968 | **44,248** | 10,420 |
| Baseball Stars | **99,583** | 87,123 | 23,418 | 4,891 | 986 | **38,462** | 5,021 |
| Batman | **149,918** | 92,374 | 24,006 | 3,916 | 915 | **45,662** | 6,054 |
| Bionic Commando | **92,135** | 74,844 | 23,063 | 4,723 | 867 | **37,547** | 5,966 |
| Blaster Master | 41,139 | **50,981** | 14,689 | 4,407 | 903 | **22,953** | 2,485 |
| Bubble Bobble | 55,873 | **72,990** | 21,490 | 4,137 | 904 | **26,834** | 6,702 |
| Castlevania III: Dracula's Curse | **5,815** | 589 | 5,134 | 4,759 | 731 | **3,678** | 194 |
| Chip 'n Dale: Rescue Rangers | **94,463** | 50,451 | 16,591 | 4,533 | 898 | **37,736** | 3,654 |
| Crystalis | **76,855** | 73,488 | 20,947 | 3,537 | 911 | **33,408** | 5,463 |
| Donkey Kong | **77,734** | 60,491 | 20,425 | 5,196 | 962 | **33,371** | 5,948 |
| Double Dragon II: The Revenge | **89,960** | 79,979 | 20,367 | 3,688 | 988 | **36,364** | 5,950 |
| Dr. Mario | 65,009 | **70,885** | 18,663 | 4,258 | 899 | **30,151** | 6,646 |
| Dragon Warrior | 84,801 | **85,935** | 23,826 | 5,223 | 997 | **35,378** | 5,738 |
| DuckTales | **56,332** | 48,034 | 15,112 | 4,328 | 899 | **27,448** | 4,070 |
| Excitebike | 47,193 | **47,289** | 15,793 | 4,649 | 964 | **24,959** | 5,024 |
| Final Fantasy | **102,106** | 87,117 | 26,229 | 5,465 | 976 | **38,660** | 7,121 |
| Golf | **145,616** | 83,874 | 21,728 | 4,523 | 836 | **44,843** | 7,618 |
| Ice Climber | **61,288** | 54,600 | 19,841 | 5,093 | 917 | **30,030** | 5,351 |
| Kid Icarus | 40,433 | **45,582** | 16,600 | 4,629 | 908 | **22,472** | 3,935 |
| Kung Fu | **61,422** | 49,026 | 18,291 | 4,529 | 917 | **29,383** | 5,906 |
| Life Force | **82,032** | 63,356 | 15,668 | 4,683 | 936 | **34,562** | 4,952 |
| Marble Madness | **110,071** | 80,315 | 27,312 | 5,596 | 973 | **40,872** | 7,065 |
| Mega Man II | **86,005** | 75,530 | 21,654 | 5,000 | 937 | **34,884** | 5,885 |
| Metal Gear | 58,904 | **59,030** | 18,433 | 5,164 | 962 | **29,126** | 3,982 |
| Mike Tyson's Punch-Out!! | **24,109** | 1,642 | 11,700 | 4,410 | 890 | **14,327** | 2,657 |
| Paperboy | 75,048 | **88,682** | 24,817 | 5,256 | 919 | **34,965** | 8,444 |
| R.C. Pro-Am | 36,890 | **47,134** | 14,878 | 4,263 | 939 | **20,891** | 5,963 |
| Rad Racer | 48,553 | **69,267** | 26,515 | 5,229 | 998 | **24,116** | 8,643 |
| River City Ransom | **66,123** | 62,053 | 20,127 | 3,889 | 1,015 | **30,303** | 3,764 |
| Rygar | **67,555** | 67,214 | 22,684 | 5,331 | 1,006 | **31,381** | 5,297 |
| StarTropics | **91,182** | 81,121 | 20,982 | 3,561 | 966 | **36,765** | 6,419 |
| Super Mario Bros. 2 | 57,738 | **69,405** | 19,264 | 3,455 | 937 | **27,959** | 4,373 |
| Tecmo Super Bowl | **78,352** | 45,646 | 16,051 | 2,956 | 851 | **33,784** | 4,036 |
| Teenage Mutant Ninja Turtles | **56,276** | 42,502 | 13,766 | 4,392 | 869 | **28,436** | 2,553 |
| Tetris | **197,604** | 101,760 | 27,590 | 5,388 | 915 | **49,669** | 10,541 |
| Wizards & Warriors | **61,385** | 49,803 | 14,350 | 4,431 | 933 | **29,732** | 3,148 |
| Zelda II: The Adventure of Link | **100,202** | 71,457 | 21,144 | 4,552 | 934 | **37,736** | 5,702 |

## Lemurs

The [Lemurs accelerator](https://github.com/alkemdotdev/lemurs/tree/051f0105085eb445321cb342c2a954993594a7bf/Lemurs/NES/crates/accelerator)
ran all 50 cartridges with their original headers. Bloodnes averaged
**18.9%** more FPS than Lemurs in the five-engine run. The median
of the 50 individual Bloodnes-to-Lemurs speed ratios was **1.10×**.
Two games stand out. Bloodnes was 9.9× as fast on
*Castlevania III: Dracula's Curse* and 14.7× on *Mike Tyson's Punch-Out!!*.
The headline includes both. Excluding those two would give Bloodnes
an 8.0% lead across the other 48 games.

An [independent two-engine run](lemurs-rates.csv) used eight trials per
game. Bloodnes won **35/50** with 66,247 FPS against 54,474 FPS for Lemurs.
Bloodnes won all eight corresponding trials on 30 games.
On 29 games the slowest Bloodnes trial beat the fastest Lemurs trial.

We repeated the comparison against [Lemurs `3b5ccdc`](https://github.com/alkemdotdev/lemurs/tree/3b5ccdcb905fac226c13f4fc3bfe5642526020d6/Lemurs/NES/crates/accelerator)
after its save-state and Libretro changes. In [20 trials per game](lemurs-3b5ccdc.csv),
Bloodnes won **34/50** with 65,677 FPS against 53,925 FPS, a 21.8% lead.
On 30 games its slowest trial beat the fastest Lemurs trial. Both engines
passed [all 191 checks](lemurs-3b5ccdc-diagnostics.txt).

Bloodnes led on **31 games in all three runs**. The winner changed on
four games. Positive percentages favor Bloodnes. Each difference is
relative to Lemurs FPS.

| Game | Five engines, 10 trials | Two engines, 8 trials | Newer Lemurs, 20 trials |
| --- | ---: | ---: | ---: |
| The Legend of Zelda | -0.3% | +1.1% | +0.8% |
| Dragon Warrior | -1.3% | +0.7% | -0.5% |
| Excitebike | -0.2% | +1.3% | +0.8% |
| Metal Gear | -0.2% | +1.4% | +1.4% |

We built the Rust accelerator with rustc 1.101.0, optimization level 3,
one codegen unit and full LTO. The [host](../tests/lemurs_host.rs) uses
`Machine::load_with_audio(rom, true)` for event-driven execution with 48 kHz
audio and passes both controllers to `run_frame`. Bloodnes and Lemurs use
the same [RGB conversion and sampling code](../host/raster.h). Bloodnes can
identify unchanged scanlines in the PPU. Lemurs supplies complete color
and emphasis planes, so the renderer checks them for changes.

## Before and after

We ran the same scripts on AC power on the same Apple M5 Max with
[`1bbb0a9`](https://github.com/AZHenley/bloodnes/tree/1bbb0a9) and
[`f60cf1a`](https://github.com/AZHenley/bloodnes/tree/f60cf1a).
The earlier run used four trials per game for both targets.
These were separate sessions, so small differences can reflect run-to-run
variation. [Previous native trials](https://github.com/AZHenley/bloodnes/blob/1fb0938/docs/head-to-head.csv)
and [previous Chrome trials](https://github.com/AZHenley/bloodnes/blob/1fb0938/docs/browser-rates.json)
preserve the earlier measurements.

Bloodnes now runs more CPU instructions between device events, reuses
decoded background tiles and handles groups of sprites and scanlines
together. See the [optimization notes](performance.md#running-to-the-next-device-event)
and [regression checks](performance.md#cartridge-writes-and-controller-reads).
Games are sorted by native speedup.

| Game | Native before | Native after | Change | Wasm before | Wasm after | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | 19,283 | 63,238 | +228.0% | 13,281 | 28,812 | +116.9% |
| Life Force | 10,045 | 82,032 | +716.7% | 7,587 | 34,562 | +355.5% |
| Tecmo Super Bowl | 13,866 | 78,352 | +465.1% | 10,218 | 33,784 | +230.6% |
| Chip 'n Dale: Rescue Rangers | 17,177 | 94,463 | +449.9% | 12,706 | 37,736 | +197.0% |
| Golf | 30,833 | 145,616 | +372.3% | 19,169 | 44,843 | +133.9% |
| Tetris | 44,044 | 197,604 | +348.7% | 25,773 | 49,669 | +92.7% |
| Teenage Mutant Ninja Turtles | 12,638 | 56,276 | +345.3% | 10,121 | 28,436 | +180.9% |
| Contra | 9,851 | 38,647 | +292.3% | 8,121 | 21,946 | +170.2% |
| Mega Man III | 12,987 | 50,950 | +292.3% | 10,139 | 26,042 | +156.9% |
| Wizards & Warriors | 15,744 | 61,385 | +289.9% | 10,965 | 29,732 | +171.2% |
| Balloon Fight | 35,822 | 139,329 | +289.0% | 21,293 | 44,248 | +107.8% |
| Mega Man II | 22,713 | 86,005 | +278.7% | 15,106 | 34,884 | +130.9% |
| The Legend of Zelda | 15,132 | 55,686 | +268.0% | 10,726 | 28,143 | +162.4% |
| Marble Madness | 30,151 | 110,071 | +265.1% | 19,036 | 40,872 | +114.7% |
| Zelda II: The Adventure of Link | 27,515 | 100,202 | +264.2% | 17,493 | 37,736 | +115.7% |
| R.C. Pro-Am | 10,173 | 36,890 | +262.6% | 7,704 | 20,891 | +171.2% |
| DuckTales | 15,574 | 56,332 | +261.7% | 11,433 | 27,448 | +140.1% |
| Baseball Stars | 27,668 | 99,583 | +259.9% | 17,381 | 38,462 | +121.3% |
| Batman | 42,281 | 149,918 | +254.6% | 24,096 | 45,662 | +89.5% |
| StarTropics | 26,334 | 91,182 | +246.3% | 16,630 | 36,765 | +121.1% |
| Final Fantasy | 30,250 | 102,106 | +237.5% | 19,096 | 38,660 | +102.4% |
| Metroid | 13,810 | 46,318 | +235.4% | 10,718 | 24,410 | +127.7% |
| Excitebike | 14,248 | 47,193 | +231.2% | 10,493 | 24,959 | +137.9% |
| Donkey Kong | 23,506 | 77,734 | +230.7% | 16,243 | 33,371 | +105.5% |
| Dragon Warrior | 26,072 | 84,801 | +225.3% | 16,997 | 35,378 | +108.1% |
| Dr. Mario | 20,153 | 65,009 | +222.6% | 14,006 | 30,151 | +115.3% |
| Ice Climber | 19,044 | 61,288 | +221.8% | 13,921 | 30,030 | +115.7% |
| Crystalis | 24,138 | 76,855 | +218.4% | 15,898 | 33,408 | +110.1% |
| Bionic Commando | 29,710 | 92,135 | +210.1% | 18,715 | 37,547 | +100.6% |
| Bubble Bobble | 18,433 | 55,873 | +203.1% | 12,965 | 26,834 | +107.0% |
| Double Dragon II: The Revenge | 29,715 | 89,960 | +202.7% | 18,774 | 36,364 | +93.7% |
| Metal Gear | 19,479 | 58,904 | +202.4% | 13,655 | 29,126 | +113.3% |
| Super Mario Bros. 2 | 19,166 | 57,738 | +201.3% | 13,263 | 27,959 | +110.8% |
| Kung Fu | 20,463 | 61,422 | +200.2% | 14,118 | 29,383 | +108.1% |
| Ninja Gaiden | 21,208 | 63,302 | +198.5% | 14,677 | 29,703 | +102.4% |
| Battletoads | 14,067 | 41,944 | +198.2% | 10,612 | 22,288 | +110.0% |
| Blaster Master | 13,799 | 41,139 | +198.1% | 10,334 | 22,953 | +122.1% |
| Mega Man | 19,316 | 56,730 | +193.7% | 13,960 | 28,169 | +101.8% |
| River City Ransom | 22,710 | 66,123 | +191.2% | 15,361 | 30,303 | +97.3% |
| Super Mario Bros. | 34,569 | 99,989 | +189.2% | 21,322 | 38,071 | +78.6% |
| Kirby's Adventure | 9,867 | 27,708 | +180.8% | 7,346 | 16,741 | +127.9% |
| Adventure Island | 24,660 | 67,765 | +174.8% | 16,502 | 31,381 | +90.2% |
| Super Mario Bros. 3 | 14,921 | 40,681 | +172.7% | 10,616 | 22,272 | +109.8% |
| Gradius | 27,625 | 75,210 | +172.2% | 18,127 | 32,363 | +78.5% |
| Paperboy | 27,877 | 75,048 | +169.2% | 18,703 | 34,965 | +86.9% |
| Rygar | 26,158 | 67,555 | +158.3% | 17,123 | 31,381 | +83.3% |
| Castlevania | 12,534 | 31,614 | +152.2% | 9,659 | 18,727 | +93.9% |
| Kid Icarus | 16,036 | 40,433 | +152.1% | 11,601 | 22,472 | +93.7% |
| Mike Tyson's Punch-Out!! | 9,630 | 24,109 | +150.4% | 6,707 | 14,327 | +113.6% |
| Rad Racer | 24,396 | 48,553 | +99.0% | 15,520 | 24,116 | +55.4% |
| Castlevania III: Dracula's Curse | 4,856 | 5,815 | +19.8% | 3,373 | 3,678 | +9.1% |
