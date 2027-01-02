# Speed by game

[README comparison](../README.md#speed-and-compatibility) · [Native trials](head-to-head.csv) · [Chrome trials](browser-rates.json) · [Cartridge hashes and script IDs](../tests/speed_games.csv)

Bloodnes averaged 34,389 FPS on desktop, ahead of FCEUmm in 47 games,
and ahead of Nestopia and Mesen 2 in all 50. In headless Chrome,
Bloodnes WebAssembly led JSNES in 50 games.

Each cell shows the median FPS of four 1,500-frame runs on an Apple M5 Max.
Bold marks the fastest emulator in each group. The first four FPS columns measure
[native runs](testing.md#readme-comparison) including process startup. The last
two measure [warmed-up Chrome](web.md#speed) with no display pacing.
Both groups use the same cartridges and inputs. Games may reach different scenes.

| Game | Bloodnes | Nestopia | Mesen 2 | FCEUmm | Bloodnes Wasm | JSNES |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | **34,389** | 4,396 | 918 | 18,219 | **21,215** | 4,865 |
| The Legend of Zelda | **21,474** | 5,055 | 975 | 17,532 | **14,663** | 3,943 |
| Mega Man | **32,337** | 4,620 | 923 | 20,657 | **21,676** | 5,127 |
| Super Mario Bros. 3 | **27,364** | 3,256 | 892 | 17,244 | **18,040** | 3,959 |
| Mega Man III | **26,459** | 3,013 | 893 | 14,140 | **18,394** | 3,396 |
| Super Mario Bros. | **61,517** | 5,391 | 1,008 | 23,632 | **33,113** | 8,850 |
| Contra | **17,573** | 4,316 | 866 | 13,982 | **13,966** | 4,128 |
| Castlevania | **20,322** | 4,111 | 867 | 13,755 | **14,178** | 3,333 |
| Metroid | **22,036** | 4,693 | 908 | 18,359 | **16,807** | 6,180 |
| Battletoads | **25,105** | 4,982 | 879 | 17,671 | **17,836** | 3,575 |
| Kirby's Adventure | **19,411** | 2,761 | 824 | 13,199 | **13,680** | 2,853 |
| Ninja Gaiden | **36,758** | 4,462 | 908 | 14,332 | **22,388** | 4,445 |
| Gradius | **44,355** | 4,411 | 891 | 14,185 | **26,201** | 6,303 |
| Adventure Island | **41,434** | 4,645 | 958 | 21,955 | **24,876** | 7,439 |
| Balloon Fight | **85,417** | 4,678 | 939 | 25,804 | **40,706** | 10,359 |
| Baseball Stars | **43,204** | 4,854 | 989 | 23,356 | **25,381** | 5,041 |
| Batman | **83,318** | 3,889 | 926 | 24,053 | **40,323** | 6,652 |
| Bionic Commando | **56,563** | 4,693 | 881 | 22,932 | **31,579** | 6,384 |
| Blaster Master | **20,271** | 4,389 | 894 | 14,708 | **15,314** | 2,802 |
| Bubble Bobble | **31,515** | 4,098 | 910 | 21,476 | **21,676** | 6,693 |
| Castlevania III: Dracula's Curse | **5,598** | 4,698 | 728 | 5,138 | **3,576** | 193 |
| Chip 'n Dale: Rescue Rangers | **40,031** | 4,494 | 894 | 16,601 | **25,295** | 4,014 |
| Crystalis | **48,216** | 3,520 | 897 | 20,977 | **27,273** | 5,345 |
| Donkey Kong | **37,614** | 5,058 | 938 | 19,588 | **24,773** | 5,746 |
| Double Dragon II: The Revenge | **56,166** | 3,663 | 974 | 20,196 | **30,364** | 6,333 |
| Dr. Mario | **38,811** | 4,189 | 907 | 18,548 | **23,346** | 6,474 |
| Dragon Warrior | **53,117** | 5,173 | 1,006 | 23,702 | **29,155** | 5,585 |
| DuckTales | **28,321** | 4,256 | 880 | 14,959 | **18,462** | 4,333 |
| Excitebike | **26,280** | 4,622 | 954 | 15,578 | **18,416** | 4,865 |
| Final Fantasy | **57,056** | 5,390 | 1,005 | 25,875 | **30,804** | 7,920 |
| Golf | **85,059** | 4,457 | 839 | 21,536 | **40,323** | 7,686 |
| Ice Climber | **34,686** | 5,068 | 939 | 19,556 | **22,936** | 5,309 |
| Kid Icarus | **25,636** | 4,560 | 893 | 16,339 | **17,878** | 4,150 |
| Kung Fu | **42,121** | 4,480 | 937 | 18,051 | **25,532** | 5,701 |
| Life Force | 12,598 | 4,600 | 924 | **15,454** | **9,099** | 5,494 |
| Marble Madness | **50,871** | 5,475 | 972 | 26,899 | **28,874** | 7,175 |
| Mega Man II | **39,844** | 4,947 | 954 | 21,475 | **22,901** | 6,314 |
| Metal Gear | **36,096** | 5,074 | 939 | 18,155 | **22,405** | 4,060 |
| Mike Tyson's Punch-Out!! | 11,005 | 4,313 | 898 | **11,622** | **6,970** | 2,606 |
| Paperboy | **49,650** | 5,168 | 950 | 24,560 | **29,970** | 8,150 |
| R.C. Pro-Am | 13,496 | 4,220 | 935 | **14,630** | **10,235** | 5,808 |
| Rad Racer | **34,900** | 5,110 | 980 | 26,100 | **20,747** | 9,096 |
| River City Ransom | **43,584** | 3,868 | 995 | 20,047 | **25,133** | 3,904 |
| Rygar | **40,641** | 5,250 | 1,008 | 22,572 | **23,623** | 5,562 |
| StarTropics | **58,262** | 3,559 | 946 | 20,809 | **30,612** | 5,929 |
| Super Mario Bros. 2 | **39,060** | 3,424 | 932 | 19,132 | **23,829** | 4,742 |
| Tecmo Super Bowl | **40,501** | 2,908 | 832 | 15,850 | **24,370** | 3,696 |
| Teenage Mutant Ninja Turtles | **25,762** | 4,384 | 857 | 13,655 | **17,351** | 2,786 |
| Tetris | **81,169** | 5,296 | 900 | 27,341 | **38,564** | 10,142 |
| Wizards & Warriors | **25,649** | 4,392 | 931 | 14,280 | **16,648** | 3,186 |
| Zelda II: The Adventure of Link | **56,281** | 4,541 | 918 | 21,031 | **30,303** | 6,216 |

## Lemurs

The [Lemurs NTSC accelerator](https://github.com/alkemdotdev/lemurs/tree/672948547ed820c1ad4d495976e57193a4c59cb6/Lemurs/NES/crates/accelerator)
accepted 18 of the same 50 cartridges with their original headers.
It rejected 29 for unsupported mappers and three for ambiguous headers.
Lemurs led on 17. Bloodnes led on Golf by less than 1%.
[Four trials per game](lemurs-rates.csv) gave geometric means of
63,168 FPS for Lemurs and 43,376 FPS for Bloodnes. This comparison
measures speed on shared inputs. It doesn't establish which games
either emulator can finish.

We built the Rust accelerator with rustc 1.101.0, optimization level 3,
one codegen unit and full LTO. We used `Machine::load_with_audio(rom, true)`,
passed both controllers to `run_frame` and used Bloodnes's RGB conversion
and sampled checksum for both cores. We alternated order, timed fresh
processes and checked that replaying each script produced a consistent
video hash and audio sample count within each engine.

## Before and after

We ran the 50 games on AC power on the same Apple M5 Max, first on
[`1bbb0a9`](https://github.com/AZHenley/bloodnes/tree/1bbb0a9) and again on
[`1fb0938`](https://github.com/AZHenley/bloodnes/tree/1fb0938). These were
separate sessions, so small differences can reflect run-to-run variation.
[Previous native trials](https://github.com/AZHenley/bloodnes/blob/1fb0938/docs/head-to-head.csv)
and [previous Chrome trials](https://github.com/AZHenley/bloodnes/blob/1fb0938/docs/browser-rates.json)
preserve the earlier measurements.

Changes include carrying CPU execution across safe cartridge bank switches,
reusing runs of scanlines and blending 16 pixels at a time in Blood.
See the [optimization notes](performance.md#running-to-the-next-device-event).
Games are sorted by native speedup.

| Game | Native before | Native after | Change | Wasm before | Wasm after | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | 19,283 | 34,389 | +78.3% | 13,281 | 21,215 | +59.7% |
| Tecmo Super Bowl | 13,866 | 40,501 | +192.1% | 10,218 | 24,370 | +138.5% |
| Golf | 30,833 | 85,059 | +175.9% | 19,169 | 40,323 | +110.3% |
| Balloon Fight | 35,822 | 85,417 | +138.5% | 21,293 | 40,706 | +91.2% |
| Chip 'n Dale: Rescue Rangers | 17,177 | 40,031 | +133.1% | 12,706 | 25,295 | +99.1% |
| StarTropics | 26,334 | 58,262 | +121.2% | 16,630 | 30,612 | +84.1% |
| Kung Fu | 20,463 | 42,121 | +105.8% | 14,118 | 25,532 | +80.9% |
| Zelda II: The Adventure of Link | 27,515 | 56,281 | +104.5% | 17,493 | 30,303 | +73.2% |
| Teenage Mutant Ninja Turtles | 12,638 | 25,762 | +103.8% | 10,121 | 17,351 | +71.4% |
| Super Mario Bros. 2 | 19,166 | 39,060 | +103.8% | 13,263 | 23,829 | +79.7% |
| Mega Man III | 12,987 | 26,459 | +103.7% | 10,139 | 18,394 | +81.4% |
| Dragon Warrior | 26,072 | 53,117 | +103.7% | 16,997 | 29,155 | +71.5% |
| Crystalis | 24,138 | 48,216 | +99.8% | 15,898 | 27,273 | +71.5% |
| Batman | 42,281 | 83,318 | +97.1% | 24,096 | 40,323 | +67.3% |
| Kirby's Adventure | 9,867 | 19,411 | +96.7% | 7,346 | 13,680 | +86.2% |
| Dr. Mario | 20,153 | 38,811 | +92.6% | 14,006 | 23,346 | +66.7% |
| River City Ransom | 22,710 | 43,584 | +91.9% | 15,361 | 25,133 | +63.6% |
| Bionic Commando | 29,710 | 56,563 | +90.4% | 18,715 | 31,579 | +68.7% |
| Double Dragon II: The Revenge | 29,715 | 56,166 | +89.0% | 18,774 | 30,364 | +61.7% |
| Final Fantasy | 30,250 | 57,056 | +88.6% | 19,096 | 30,804 | +61.3% |
| Metal Gear | 19,479 | 36,096 | +85.3% | 13,655 | 22,405 | +64.1% |
| Excitebike | 14,248 | 26,280 | +84.4% | 10,493 | 18,416 | +75.5% |
| Tetris | 44,044 | 81,169 | +84.3% | 25,773 | 38,564 | +49.6% |
| Super Mario Bros. 3 | 14,921 | 27,364 | +83.4% | 10,616 | 18,040 | +69.9% |
| Ice Climber | 19,044 | 34,686 | +82.1% | 13,921 | 22,936 | +64.8% |
| DuckTales | 15,574 | 28,321 | +81.8% | 11,433 | 18,462 | +61.5% |
| Battletoads | 14,067 | 25,105 | +78.5% | 10,612 | 17,836 | +68.1% |
| Contra | 9,851 | 17,573 | +78.4% | 8,121 | 13,966 | +72.0% |
| Paperboy | 27,877 | 49,650 | +78.1% | 18,703 | 29,970 | +60.2% |
| Super Mario Bros. | 34,569 | 61,517 | +78.0% | 21,322 | 33,113 | +55.3% |
| Mega Man II | 22,713 | 39,844 | +75.4% | 15,106 | 22,901 | +51.6% |
| Ninja Gaiden | 21,208 | 36,758 | +73.3% | 14,677 | 22,388 | +52.5% |
| Bubble Bobble | 18,433 | 31,515 | +71.0% | 12,965 | 21,676 | +67.2% |
| Marble Madness | 30,151 | 50,871 | +68.7% | 19,036 | 28,874 | +51.7% |
| Adventure Island | 24,660 | 41,434 | +68.0% | 16,502 | 24,876 | +50.7% |
| Mega Man | 19,316 | 32,337 | +67.4% | 13,960 | 21,676 | +55.3% |
| Wizards & Warriors | 15,744 | 25,649 | +62.9% | 10,965 | 16,648 | +51.8% |
| Castlevania | 12,534 | 20,322 | +62.1% | 9,659 | 14,178 | +46.8% |
| Gradius | 27,625 | 44,355 | +60.6% | 18,127 | 26,201 | +44.5% |
| Donkey Kong | 23,506 | 37,614 | +60.0% | 16,243 | 24,773 | +52.5% |
| Kid Icarus | 16,036 | 25,636 | +59.9% | 11,601 | 17,878 | +54.1% |
| Metroid | 13,810 | 22,036 | +59.6% | 10,718 | 16,807 | +56.8% |
| Baseball Stars | 27,668 | 43,204 | +56.2% | 17,381 | 25,381 | +46.0% |
| Rygar | 26,158 | 40,641 | +55.4% | 17,123 | 23,623 | +38.0% |
| Blaster Master | 13,799 | 20,271 | +46.9% | 10,334 | 15,314 | +48.2% |
| Rad Racer | 24,396 | 34,900 | +43.1% | 15,520 | 20,747 | +33.7% |
| The Legend of Zelda | 15,132 | 21,474 | +41.9% | 10,726 | 14,663 | +36.7% |
| R.C. Pro-Am | 10,173 | 13,496 | +32.7% | 7,704 | 10,235 | +32.9% |
| Life Force | 10,045 | 12,598 | +25.4% | 7,587 | 9,099 | +19.9% |
| Castlevania III: Dracula's Curse | 4,856 | 5,598 | +15.3% | 3,373 | 3,576 | +6.0% |
| Mike Tyson's Punch-Out!! | 9,630 | 11,005 | +14.3% | 6,707 | 6,970 | +3.9% |
