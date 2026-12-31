# Identifying unmatched cartridges

Run this after the [licensed catalog audit](compatibility.md) to investigate
local files without a matching release. This separate inventory cannot add
coverage or change cartridge data.

```sh
python3 tests/catalog_triage_test.py
python3 tests/catalog_triage.py "$GAMES" --fetch --csv .cache/unmatched.csv
```

The fetch option downloads only checksum-pinned metadata. Later runs can
omit it and use a new output filename. The CSV uses the same archive SHA-256
and payload SHA-1 as the compatibility report, so rows can be joined without
relying on filenames.

First the tool applies the same identification rules as the licensed
[NesCartDB catalog](https://github.com/TASEmulators/BizHawk/blob/c6987c8e432adf1112abcd1bc7f81f3aa1793536/Assets/gamedb/NesCarts.xml).
For the remaining files it checks size and SHA-1 in two additional datasets.

* [No-Intro](https://github.com/libretro/libretro-database/blob/ebd053693daaf0b355afad39ef9a0d4d0c892f2f/metadat/no-intro/Nintendo%20-%20Nintendo%20Entertainment%20System.dat)
  identifies the declared program and graphics chips via headerless .unh
  entries. The report preserves all matching labels and distinguishes
  explicit Japan, prototype and unlicensed tags.
* [TOSEC](https://github.com/libretro/libretro-database/blob/ebd053693daaf0b355afad39ef9a0d4d0c892f2f/metadat/tosec/Nintendo%20-%20Nintendo%20Entertainment%20System.dat)
  identifies the full decompressed .nes image, including its header, any
  trainer and any copier footer. A TOSEC match can describe a modified,
  incomplete or misidentified copy. Inspect its preserved tags before use.

The original 706-file inventory yielded 85 unmatched files after the
UNROM bank-window corrections. No-Intro identified 19 unlicensed payloads,
eight Japanese releases and two prototypes. Another 19 images matched
TOSEC alone. The remaining 37 had no exact match in either check.
These figures describe this collection only.
