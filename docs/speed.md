# Speed by game

[README comparison](../README.md#speed-and-compatibility) · [Native trials](head-to-head.csv) · [Chrome trials](browser-rates.json) · [Cartridge hashes and script IDs](../tests/speed_games.csv)

Bloodnes led the native benchmark with 19,283 FPS. It was faster than
FCEUmm in 29 games and slower in 21. It led both Nestopia and Mesen 2
on all 50 games. In headless Chrome, Bloodnes WebAssembly beat JSNES on
all 50. Bloodnes improved on every game in both benchmarks compared
with the [previous published results](#before-and-after).

Each cell shows the median FPS of four 1,500-frame runs on an Apple M5 Max.
Bold marks the fastest emulator in each group. The first four FPS columns measure
[native runs](testing.md#readme-comparison) including process startup. The last
two measure [warmed-up Chrome](web.md#speed) with no display pacing.
Both groups use the same cartridges and inputs. Games may reach different scenes.

| Game | Bloodnes | Nestopia | Mesen 2 | FCEUmm | Bloodnes Wasm | JSNES |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | **19,283** | 4,343 | 894 | 17,964 | **13,281** | 4,910 |
| Adventure Island | **24,660** | 4,634 | 931 | 21,865 | **16,502** | 7,355 |
| Balloon Fight | **35,822** | 4,673 | 942 | 25,247 | **21,293** | 10,201 |
| Baseball Stars | **27,668** | 4,738 | 961 | 23,149 | **17,381** | 4,929 |
| Batman | **42,281** | 3,836 | 886 | 23,633 | **24,096** | 6,623 |
| Battletoads | 14,067 | 4,935 | 846 | **17,370** | **10,612** | 3,529 |
| Bionic Commando | **29,710** | 4,592 | 860 | 22,813 | **18,715** | 6,382 |
| Blaster Master | 13,799 | 4,366 | 888 | **14,535** | **10,334** | 2,773 |
| Bubble Bobble | 18,433 | 4,063 | 889 | **21,242** | **12,965** | 6,611 |
| Castlevania | 12,534 | 4,041 | 835 | **13,493** | **9,659** | 3,284 |
| Castlevania III: Dracula's Curse | 4,856 | 4,685 | 717 | **5,149** | **3,373** | 191 |
| Chip 'n Dale: Rescue Rangers | **17,177** | 4,469 | 883 | 16,441 | **12,706** | 3,985 |
| Contra | 9,851 | 4,276 | 846 | **13,695** | **8,121** | 4,078 |
| Crystalis | **24,138** | 3,498 | 907 | 20,747 | **15,898** | 5,408 |
| Donkey Kong | **23,506** | 5,169 | 938 | 20,180 | **16,243** | 5,872 |
| Double Dragon II: The Revenge | **29,715** | 3,618 | 980 | 20,337 | **18,774** | 6,390 |
| Dr. Mario | **20,153** | 4,190 | 882 | 18,308 | **14,006** | 6,580 |
| Dragon Warrior | **26,072** | 5,047 | 952 | 23,410 | **16,997** | 6,303 |
| DuckTales | **15,574** | 4,252 | 879 | 14,877 | **11,433** | 4,322 |
| Excitebike | 14,248 | 4,568 | 909 | **15,570** | **10,493** | 4,966 |
| Final Fantasy | **30,250** | 5,345 | 969 | 25,726 | **19,096** | 8,002 |
| Golf | **30,833** | 4,455 | 823 | 21,270 | **19,169** | 7,606 |
| Gradius | **27,625** | 4,375 | 884 | 13,953 | **18,127** | 6,367 |
| Ice Climber | 19,044 | 5,012 | 905 | **19,420** | **13,921** | 5,426 |
| Kid Icarus | 16,036 | 4,517 | 878 | **16,144** | **11,601** | 4,160 |
| Kirby's Adventure | 9,867 | 2,741 | 810 | **12,910** | **7,346** | 2,810 |
| Kung Fu | **20,463** | 4,417 | 899 | 17,613 | **14,118** | 5,825 |
| Life Force | 10,045 | 4,561 | 888 | **15,295** | **7,587** | 5,538 |
| Marble Madness | **30,151** | 5,441 | 960 | 26,551 | **19,036** | 7,353 |
| Mega Man | 19,316 | 4,516 | 860 | **20,069** | **13,960** | 5,090 |
| Mega Man II | **22,713** | 4,886 | 898 | 21,134 | **15,106** | 6,465 |
| Mega Man III | 12,987 | 2,944 | 883 | **13,885** | **10,139** | 3,394 |
| Metal Gear | **19,479** | 5,005 | 902 | 17,949 | **13,655** | 4,129 |
| Metroid | 13,810 | 4,579 | 884 | **18,219** | **10,718** | 6,168 |
| Mike Tyson's Punch-Out!! | 9,630 | 4,299 | 867 | **11,426** | **6,707** | 2,616 |
| Ninja Gaiden | **21,208** | 4,440 | 883 | 14,145 | **14,677** | 4,389 |
| Paperboy | **27,877** | 5,116 | 923 | 24,481 | **18,703** | 8,313 |
| R.C. Pro-Am | 10,173 | 4,120 | 890 | **14,438** | **7,704** | 5,858 |
| Rad Racer | 24,396 | 5,108 | 970 | **26,025** | **15,520** | 9,228 |
| River City Ransom | **22,710** | 3,751 | 953 | 19,714 | **15,361** | 4,155 |
| Rygar | **26,158** | 5,188 | 971 | 22,038 | **17,123** | 5,585 |
| StarTropics | **26,334** | 3,464 | 941 | 20,368 | **16,630** | 6,286 |
| Super Mario Bros. | **34,569** | 5,340 | 946 | 23,233 | **21,322** | 8,716 |
| Super Mario Bros. 2 | **19,166** | 3,335 | 910 | 18,418 | **13,263** | 4,824 |
| Super Mario Bros. 3 | 14,921 | 3,206 | 869 | **16,708** | **10,616** | 3,945 |
| Tecmo Super Bowl | 13,866 | 2,860 | 808 | **15,382** | **10,218** | 3,993 |
| Teenage Mutant Ninja Turtles | 12,638 | 4,294 | 850 | **13,291** | **10,121** | 2,849 |
| Tetris | **44,044** | 5,243 | 868 | 26,848 | **25,773** | 10,453 |
| The Legend of Zelda | 15,132 | 4,947 | 945 | **17,214** | **10,726** | 3,852 |
| Wizards & Warriors | **15,744** | 4,340 | 904 | 13,877 | **10,965** | 3,189 |
| Zelda II: The Adventure of Link | **27,515** | 4,382 | 889 | 20,490 | **17,493** | 6,382 |

## Before and after

We ran all 50 games on AC power on the same Apple M5 Max, first on
[`d81446f`](https://github.com/AZHenley/bloodnes/tree/d81446f) and again on
[`1bbb0a9`](https://github.com/AZHenley/bloodnes/tree/1bbb0a9). Each game uses
the same 1,500-frame input on both builds. The two benchmark sessions ran
separately, so small differences may reflect run-to-run variation.
[Previous native trials](https://github.com/AZHenley/bloodnes/blob/73fe096/docs/head-to-head.csv)
and [previous Chrome trials](https://github.com/AZHenley/bloodnes/blob/73fe096/docs/browser-rates.json)
preserve the original measurements.

The earlier build predates several timing and startup fixes. Its sampled
video checksums differ on all 50 games, so these figures measure the change
between releases, including any change in the scenes reached. We separately
[verified the optimizations](performance.md#how-the-50-game-build-saves-work)
against the build immediately before the performance work.

The CPU now runs across more memory pages and scanlines between device
events. The renderer can reuse unchanged rows, and the audio mixer can
reuse a channel level across samples. See the
[optimization details](performance.md#running-to-the-next-device-event).

The table lists games by the size of the native speedup.

| Game | Native before | Native after | Change | Wasm before | Wasm after | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | 8,239 | 19,283 | +134.0% | 6,071 | 13,281 | +118.8% |
| Gradius | 5,872 | 27,625 | +370.5% | 4,340 | 18,127 | +317.7% |
| Double Dragon II: The Revenge | 6,542 | 29,715 | +354.3% | 4,854 | 18,774 | +286.8% |
| Super Mario Bros. 2 | 4,446 | 19,166 | +331.0% | 3,350 | 13,263 | +295.9% |
| Zelda II: The Adventure of Link | 7,007 | 27,515 | +292.7% | 5,192 | 17,493 | +236.9% |
| Bionic Commando | 7,789 | 29,710 | +281.5% | 5,611 | 18,715 | +233.6% |
| Golf | 8,196 | 30,833 | +276.2% | 5,965 | 19,169 | +221.3% |
| River City Ransom | 6,432 | 22,710 | +253.1% | 4,610 | 15,361 | +233.2% |
| Batman | 12,090 | 42,281 | +249.7% | 9,228 | 24,096 | +161.1% |
| Baseball Stars | 8,383 | 27,668 | +230.0% | 6,200 | 17,381 | +180.4% |
| Bubble Bobble | 6,383 | 18,433 | +188.8% | 4,832 | 12,965 | +168.3% |
| Donkey Kong | 8,318 | 23,506 | +182.6% | 5,909 | 16,243 | +174.9% |
| Ninja Gaiden | 7,658 | 21,208 | +176.9% | 5,626 | 14,677 | +160.9% |
| Super Mario Bros. | 12,932 | 34,569 | +167.3% | 9,557 | 21,322 | +123.1% |
| Tetris | 16,701 | 44,044 | +163.7% | 12,610 | 25,773 | +104.4% |
| Crystalis | 9,259 | 24,138 | +160.7% | 7,129 | 15,898 | +123.0% |
| Kung Fu | 8,072 | 20,463 | +153.5% | 5,784 | 14,118 | +144.1% |
| StarTropics | 10,428 | 26,334 | +152.5% | 7,855 | 16,630 | +111.7% |
| Ice Climber | 7,663 | 19,044 | +148.5% | 5,360 | 13,921 | +159.7% |
| Tecmo Super Bowl | 5,768 | 13,866 | +140.4% | 4,298 | 10,218 | +137.7% |
| Wizards & Warriors | 6,575 | 15,744 | +139.5% | 4,812 | 10,965 | +127.9% |
| Kid Icarus | 6,900 | 16,036 | +132.4% | 4,988 | 11,601 | +132.6% |
| DuckTales | 6,707 | 15,574 | +132.2% | 4,714 | 11,433 | +142.5% |
| Balloon Fight | 15,574 | 35,822 | +130.0% | 11,687 | 21,293 | +82.2% |
| Paperboy | 12,291 | 27,877 | +126.8% | 9,476 | 18,703 | +97.4% |
| Excitebike | 6,297 | 14,248 | +126.3% | 4,493 | 10,493 | +133.5% |
| Mega Man III | 5,758 | 12,987 | +125.5% | 4,223 | 10,139 | +140.1% |
| Chip 'n Dale: Rescue Rangers | 7,690 | 17,177 | +123.4% | 5,348 | 12,706 | +137.6% |
| Rygar | 11,754 | 26,158 | +122.5% | 8,884 | 17,123 | +92.8% |
| Marble Madness | 13,614 | 30,151 | +121.5% | 10,428 | 19,036 | +82.6% |
| Dr. Mario | 9,189 | 20,153 | +119.3% | 6,889 | 14,006 | +103.3% |
| Adventure Island | 11,441 | 24,660 | +115.5% | 8,501 | 16,502 | +94.1% |
| Super Mario Bros. 3 | 6,974 | 14,921 | +113.9% | 5,331 | 10,616 | +99.1% |
| Metal Gear | 9,532 | 19,479 | +104.4% | 7,097 | 13,655 | +92.4% |
| Metroid | 6,825 | 13,810 | +102.3% | 4,932 | 10,718 | +117.3% |
| Teenage Mutant Ninja Turtles | 6,250 | 12,638 | +102.2% | 4,582 | 10,121 | +120.9% |
| Final Fantasy | 15,081 | 30,250 | +100.6% | 11,592 | 19,096 | +64.7% |
| Battletoads | 7,047 | 14,067 | +99.6% | 5,018 | 10,612 | +111.5% |
| Castlevania | 6,305 | 12,534 | +98.8% | 4,545 | 9,659 | +112.5% |
| Dragon Warrior | 13,604 | 26,072 | +91.7% | 10,334 | 16,997 | +64.5% |
| Mega Man | 10,268 | 19,316 | +88.1% | 7,526 | 13,960 | +85.5% |
| Kirby's Adventure | 5,482 | 9,867 | +80.0% | 4,155 | 7,346 | +76.8% |
| Contra | 5,507 | 9,851 | +78.9% | 4,048 | 8,121 | +100.7% |
| Rad Racer | 13,664 | 24,396 | +78.6% | 10,370 | 15,520 | +49.7% |
| Mega Man II | 13,057 | 22,713 | +73.9% | 9,696 | 15,106 | +55.8% |
| Life Force | 5,925 | 10,045 | +69.5% | 4,312 | 7,587 | +76.0% |
| Blaster Master | 8,376 | 13,799 | +64.7% | 6,231 | 10,334 | +65.9% |
| The Legend of Zelda | 9,452 | 15,132 | +60.1% | 6,949 | 10,726 | +54.3% |
| R.C. Pro-Am | 6,358 | 10,173 | +60.0% | 4,709 | 7,704 | +63.6% |
| Mike Tyson's Punch-Out!! | 8,166 | 9,630 | +17.9% | 5,990 | 6,707 | +12.0% |
| Castlevania III: Dracula's Curse | 4,344 | 4,856 | +11.8% | 2,886 | 3,373 | +16.9% |
