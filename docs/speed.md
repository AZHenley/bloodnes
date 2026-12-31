# Speed by game

[README comparison](../README.md#speed-and-compatibility) · [Native trials](head-to-head.csv) · [Chrome trials](browser-rates.json) · [Cartridge hashes and script IDs](../tests/speed_games.csv)

Bloodnes improved on all 50 games, with [gains of 90% on desktop and 110%
in Chrome](#before-and-after). On desktop it beat Nestopia on 49 games.
*Castlevania III* was the exception at 4,344 FPS versus 4,759 for Nestopia.
In Chrome, Bloodnes led JSNES on 36 games. FCEUmm was fastest on desktop.

Each cell shows the median FPS of four 1,500-frame runs on an Apple M5 Max.
Bold marks the fastest emulator in each group. The first four FPS columns measure
[native runs](testing.md#readme-comparison) including process startup. The last
two measure [warmed-up Chrome](web.md#speed) with no display pacing.
Both groups use the same cartridges and inputs. Games may reach different scenes.

| Game | Bloodnes | Nestopia | Mesen 2 | FCEUmm | Bloodnes Wasm | JSNES |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | 8,239 | 4,375 | 912 | **18,109** | **6,071** | 4,939 |
| Adventure Island | 11,441 | 4,647 | 942 | **21,993** | **8,501** | 7,841 |
| Balloon Fight | 15,574 | 4,683 | 954 | **25,609** | **11,687** | 10,277 |
| Baseball Stars | 8,383 | 4,859 | 1,007 | **23,188** | **6,200** | 4,943 |
| Batman | 12,090 | 3,956 | 932 | **24,008** | **9,228** | 6,643 |
| Battletoads | 7,047 | 4,916 | 852 | **17,624** | **5,018** | 3,537 |
| Bionic Commando | 7,789 | 4,612 | 873 | **22,765** | 5,611 | **6,366** |
| Blaster Master | 8,376 | 4,383 | 887 | **14,695** | **6,231** | 2,804 |
| Bubble Bobble | 6,383 | 4,093 | 903 | **21,346** | 4,832 | **6,630** |
| Castlevania | 6,305 | 4,095 | 849 | **13,594** | **4,545** | 3,244 |
| Castlevania III: Dracula's Curse | 4,344 | 4,759 | 733 | **5,214** | **2,886** | 204 |
| Chip 'n Dale: Rescue Rangers | 7,690 | 4,548 | 917 | **16,638** | **5,348** | 4,062 |
| Contra | 5,507 | 4,242 | 841 | **13,716** | **4,048** | 4,047 |
| Crystalis | 9,259 | 3,500 | 915 | **20,781** | **7,129** | 5,384 |
| Donkey Kong | 8,318 | 5,150 | 944 | **20,426** | **5,909** | 5,866 |
| Double Dragon II: The Revenge | 6,542 | 3,658 | 970 | **20,247** | 4,854 | **6,449** |
| Dr. Mario | 9,189 | 4,223 | 912 | **18,581** | 6,889 | **6,983** |
| Dragon Warrior | 13,604 | 5,167 | 995 | **23,595** | **10,334** | 5,541 |
| DuckTales | 6,707 | 4,260 | 886 | **14,980** | **4,714** | 4,353 |
| Excitebike | 6,297 | 4,593 | 941 | **15,593** | 4,493 | **4,969** |
| Final Fantasy | 15,081 | 5,333 | 1,002 | **25,781** | **11,592** | 8,000 |
| Golf | 8,196 | 4,453 | 838 | **21,451** | 5,965 | **7,545** |
| Gradius | 5,872 | 4,427 | 907 | **14,214** | 4,340 | **6,948** |
| Ice Climber | 7,663 | 4,995 | 925 | **19,512** | 5,360 | **5,381** |
| Kid Icarus | 6,900 | 4,531 | 898 | **16,346** | **4,988** | 4,168 |
| Kirby's Adventure | 5,482 | 2,781 | 826 | **13,190** | **4,155** | 2,810 |
| Kung Fu | 8,072 | 4,450 | 922 | **17,775** | 5,784 | **5,846** |
| Life Force | 5,925 | 4,578 | 914 | **15,458** | 4,312 | **5,517** |
| Marble Madness | 13,614 | 5,444 | 948 | **26,769** | **10,428** | 7,326 |
| Mega Man | 10,268 | 4,500 | 884 | **20,324** | **7,526** | 5,013 |
| Mega Man II | 13,057 | 4,901 | 939 | **21,160** | **9,696** | 6,522 |
| Mega Man III | 5,758 | 2,952 | 886 | **13,881** | **4,223** | 3,370 |
| Metal Gear | 9,532 | 5,045 | 939 | **18,167** | **7,097** | 4,152 |
| Metroid | 6,825 | 4,690 | 892 | **18,278** | 4,932 | **6,151** |
| Mike Tyson's Punch-Out!! | 8,166 | 4,295 | 865 | **11,592** | **5,990** | 2,627 |
| Ninja Gaiden | 7,658 | 4,488 | 928 | **14,284** | **5,626** | 4,355 |
| Paperboy | 12,291 | 5,173 | 943 | **24,486** | **9,476** | 8,921 |
| R.C. Pro-Am | 6,358 | 4,143 | 925 | **14,215** | 4,709 | **6,212** |
| Rad Racer | 13,664 | 5,165 | 977 | **25,970** | **10,370** | 9,138 |
| River City Ransom | 6,432 | 3,851 | 991 | **19,857** | **4,610** | 4,172 |
| Rygar | 11,754 | 5,188 | 965 | **22,046** | **8,884** | 5,602 |
| StarTropics | 10,428 | 3,421 | 945 | **20,563** | **7,855** | 6,397 |
| Super Mario Bros. | 12,932 | 5,337 | 965 | **23,274** | **9,557** | 8,736 |
| Super Mario Bros. 2 | 4,446 | 3,385 | 938 | **18,882** | 3,350 | **4,826** |
| Super Mario Bros. 3 | 6,974 | 3,184 | 870 | **16,915** | **5,331** | 3,934 |
| Tecmo Super Bowl | 5,768 | 2,879 | 826 | **15,738** | **4,298** | 3,955 |
| Teenage Mutant Ninja Turtles | 6,250 | 4,311 | 854 | **13,352** | **4,582** | 2,873 |
| Tetris | 16,701 | 5,339 | 910 | **27,196** | **12,610** | 10,493 |
| The Legend of Zelda | 9,452 | 4,967 | 961 | **17,220** | **6,949** | 3,858 |
| Wizards & Warriors | 6,575 | 4,392 | 926 | **14,084** | **4,812** | 3,228 |
| Zelda II: The Adventure of Link | 7,007 | 4,519 | 939 | **20,884** | 5,192 | **6,242** |

## Before and after

We ran all 50 games on AC power on the same Apple M5 Max, first on
[`dd6a9b5`](https://github.com/AZHenley/bloodnes/tree/dd6a9b5) and again on
[`d81446f`](https://github.com/AZHenley/bloodnes/tree/d81446f). Each game uses
the same 1,500-frame input on both builds. The two benchmark sessions ran
separately, so small differences may reflect run-to-run variation.
[Previous native trials](https://github.com/AZHenley/bloodnes/blob/9d7dada/docs/head-to-head.csv)
and [previous Chrome trials](https://github.com/AZHenley/bloodnes/blob/9d7dada/docs/browser-rates.json)
preserve the original measurements.

Unchanged scanlines can be reused across frames. The benefit depends on
how often the scene changes, including time spent on menus. See the
[optimization details](performance.md#how-the-50-game-build-saves-work)
and [output checks](testing.md#verify-an-optimization).

The games below are ordered by their largest original speed disadvantage
relative to Nestopia on desktop or JSNES in Chrome. A positive percentage
means the new Bloodnes build produced more frames per second.

| Game | Native before | Native after | Change | Wasm before | Wasm after | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Geometric mean** | 4,333 | 8,239 | +90.2% | 2,890 | 6,071 | +110.1% |
| Castlevania III: Dracula's Curse | 1,156 | 4,344 | +275.9% | 778 | 2,886 | +271.2% |
| Gradius | 3,643 | 5,872 | +61.2% | 2,417 | 4,340 | +79.5% |
| Balloon Fight | 5,956 | 15,574 | +161.5% | 3,870 | 11,687 | +201.9% |
| Tetris | 6,347 | 16,701 | +163.2% | 4,001 | 12,610 | +215.2% |
| Golf | 4,388 | 8,196 | +86.8% | 2,961 | 5,965 | +101.5% |
| Super Mario Bros. | 5,574 | 12,932 | +132.0% | 3,574 | 9,557 | +167.4% |
| Mike Tyson's Punch-Out!! | 1,670 | 8,166 | +389.1% | 1,144 | 5,990 | +423.6% |
| Bubble Bobble | 4,040 | 6,383 | +58.0% | 2,765 | 4,832 | +74.8% |
| R.C. Pro-Am | 3,821 | 6,358 | +66.4% | 2,540 | 4,709 | +85.4% |
| Paperboy | 5,656 | 12,291 | +117.3% | 3,711 | 9,476 | +155.4% |
| Double Dragon II: The Revenge | 4,014 | 6,542 | +63.0% | 2,696 | 4,854 | +80.0% |
| Zelda II: The Adventure of Link | 4,050 | 7,007 | +73.0% | 2,706 | 5,192 | +91.8% |
| Rad Racer | 6,015 | 13,664 | +127.1% | 3,905 | 10,370 | +165.6% |
| Metroid | 4,190 | 6,825 | +62.9% | 2,733 | 4,932 | +80.5% |
| Adventure Island | 5,307 | 11,441 | +115.6% | 3,487 | 8,501 | +143.8% |
| Kung Fu | 4,246 | 8,072 | +90.1% | 2,805 | 5,784 | +106.2% |
| Life Force | 3,750 | 5,925 | +58.0% | 2,512 | 4,312 | +71.6% |
| Dr. Mario | 4,608 | 9,189 | +99.4% | 3,219 | 6,889 | +114.0% |
| Donkey Kong | 4,463 | 8,318 | +86.4% | 2,899 | 5,909 | +103.8% |
| Bionic Commando | 4,300 | 7,789 | +81.1% | 2,966 | 5,611 | +89.1% |
| Super Mario Bros. 2 | 3,232 | 4,446 | +37.6% | 2,273 | 3,350 | +47.4% |
| Ice Climber | 4,394 | 7,663 | +74.4% | 2,818 | 5,360 | +90.2% |
| Final Fantasy | 6,320 | 15,081 | +138.6% | 4,043 | 11,592 | +186.7% |
| Excitebike | 3,930 | 6,297 | +60.2% | 2,643 | 4,493 | +70.0% |
| Baseball Stars | 4,478 | 8,383 | +87.2% | 3,057 | 6,200 | +102.8% |
| StarTropics | 4,996 | 10,428 | +108.7% | 3,476 | 7,855 | +126.0% |
| Batman | 5,569 | 12,090 | +117.1% | 3,672 | 9,228 | +151.3% |
| Marble Madness | 6,304 | 13,614 | +115.9% | 4,193 | 10,428 | +148.7% |
| Mega Man II | 5,845 | 13,057 | +123.4% | 3,770 | 9,696 | +157.2% |
| DuckTales | 3,850 | 6,707 | +74.2% | 2,612 | 4,714 | +80.5% |
| Dragon Warrior | 5,842 | 13,604 | +132.8% | 3,782 | 10,334 | +173.2% |
| Crystalis | 4,904 | 9,259 | +88.8% | 3,297 | 7,129 | +116.3% |
| Tecmo Super Bowl | 3,667 | 5,768 | +57.3% | 2,467 | 4,298 | +74.2% |
| Kid Icarus | 3,958 | 6,900 | +74.3% | 2,642 | 4,988 | +88.8% |
| Contra | 3,836 | 5,507 | +43.5% | 2,582 | 4,048 | +56.8% |
| Ninja Gaiden | 4,187 | 7,658 | +82.9% | 2,799 | 5,626 | +101.0% |
| River City Ransom | 4,052 | 6,432 | +58.7% | 2,779 | 4,610 | +65.9% |
| Rygar | 5,579 | 11,754 | +110.7% | 3,791 | 8,884 | +134.4% |
| Chip 'n Dale: Rescue Rangers | 4,191 | 7,690 | +83.5% | 2,716 | 5,348 | +96.9% |
| Mega Man | 5,154 | 10,268 | +99.2% | 3,426 | 7,526 | +119.7% |
| Super Mario Bros. 3 | 4,358 | 6,974 | +60.0% | 2,911 | 5,331 | +83.2% |
| Mega Man III | 3,837 | 5,758 | +50.1% | 2,567 | 4,223 | +64.5% |
| Castlevania | 3,762 | 6,305 | +67.6% | 2,503 | 4,545 | +81.6% |
| Battletoads | 4,278 | 7,047 | +64.7% | 2,791 | 5,018 | +79.7% |
| Metal Gear | 4,888 | 9,532 | +95.0% | 3,273 | 7,097 | +116.8% |
| Wizards & Warriors | 4,044 | 6,575 | +62.6% | 2,675 | 4,812 | +79.9% |
| The Legend of Zelda | 5,081 | 9,452 | +86.0% | 3,409 | 6,949 | +103.8% |
| Teenage Mutant Ninja Turtles | 3,877 | 6,250 | +61.2% | 2,643 | 4,582 | +73.3% |
| Kirby's Adventure | 3,768 | 5,482 | +45.5% | 2,598 | 4,155 | +59.9% |
| Blaster Master | 4,943 | 8,376 | +69.4% | 3,337 | 6,231 | +86.7% |
