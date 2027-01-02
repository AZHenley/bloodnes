# Hardware support

[Bloodnes](../README.md) · [All guides](README.md)

[Cartridges](#cartridges) · [Disk System](#disk-system) · [Regional timing](#regional-timing) · [Controller ports](#controller-ports) · [CPU and power-on settings](#cpu-and-power-on-settings) · [Video](#video)

## Cartridges

Use `bin/bloodnes info FILE` to identify the cartridge mapper, the hardware
that controls which memory the NES can access. See the [compatibility report](compatibility.md)
for which cartridges have been tested.

Bloodnes implements 73 mapper IDs. Support varies by board.

0, 1, 2, 3, 4, 5, 7, 9, 10, 11, 13, 16, 18, 19, 21, 22, 23, 24, 25, 26, 28,
31, 32, 33, 34, 37, 47, 48, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 75, 76,
77, 78, 79, 80, 82, 85, 86, 87, 88, 89, 92, 93, 94, 95, 96, 97, 101, 105, 113,
118, 119, 140, 152, 153, 154, 159, 180, 184, 185, 206, 207, 210 and 232.

Each ROM chip must be a multiple of 8 KiB. That includes the [NES 2.0](https://www.nesdev.org/wiki/NES_2.0)
sizes that need header byte 9, such as Galaxian's 8 KiB program chip.

### Board variants and bank switching

[Irem H3001](https://www.nesdev.org/wiki/INES_Mapper_065) implements the
documented $9000 program window swap. The three comparison cores leave the
windows unchanged in this test. Hardware confirmation is still needed.
Sunsoft 3 counts down past zero. [Sunsoft 4](https://www.nesdev.org/wiki/INES_Mapper_068)
can fetch nametables from graphics ROM. External add-on cartridges are
unsupported. VRC3 provides 8-bit and 16-bit interrupt modes. VRC7 supports
both register layouts, banking, RAM control and interrupts. Its FM expansion
audio is missing.

Taito 33 and 48 switch two program banks. Mapper 48 counts filtered PPU
address edges for scanline interrupts. The [X1 boards](https://www.nesdev.org/wiki/INES_Mapper_080)
use 128 bytes of mirrored RAM on 80 and 207, or three independently
protected regions totaling 5 KiB on 82. Mapper 207 selects nametables
through its graphics registers.

[PAL-ZZ](https://www.nesdev.org/wiki/INES_Mapper_037) and
[NES-EVENT](https://www.nesdev.org/wiki/INES_Mapper_105) have synthetic bank and reset tests.
The tournament timer uses the 375-second setting. For [DxROM](https://www.nesdev.org/wiki/INES_Mapper_206)
the loader recognizes specific legacy MMC3 dumps by checksum, including R.B.I. Baseball
and Ring King. Their old mapper 4 snapshots are incompatible. Gauntlet shipped
on both boards with identical data, so its declared mapper takes precedence.

On [MMC1](https://www.nesdev.org/wiki/MMC1), submapper 5 fixes the program
bank and submapper 7, the Kaiser KS-7058, keeps the nametable arrangement
from the header. Old submapper 7 snapshots are incompatible.

[Jaleco 87 and 101](https://www.nesdev.org/wiki/INES_Mapper_087),
[Jaleco 140](https://www.nesdev.org/wiki/INES_Mapper_066) and
[Sunsoft-1](https://www.nesdev.org/wiki/Sunsoft_1) have synthetic coverage
of bank selection and the `$6000–$7FFF` register window.

[Mapper 47](https://www.nesdev.org/wiki/INES_Mapper_047) uses a paired
outer bank and MMC3 write protection. Both games on the US mapper 47
cartridge and all three on the PAL mapper 37 cartridge have gameplay tests.

[Irem G-101](https://www.nesdev.org/wiki/INES_Mapper_032) supports the two
program layouts and [Major League's fixed wiring](https://www.nesdev.org/wiki/Submapper#032:_Irem_G101).
[Konami VRC1](https://www.nesdev.org/wiki/VRC1) has three switchable
program windows and two split graphics bank selectors. Both Famicom
boards have synthetic checks in `tests/outer_banks.py`. Real cartridge
verification is still pending.

[VRC2 and VRC4](https://www.nesdev.org/wiki/INES_Mapper_023) support all
nine documented wiring variants on 21, 22, 23 and 25. Use NES 2.0
submappers for exact pin selection. Legacy headers combine address
pairs where ambiguous. See the [VRC checks](../RESUME.md#vrc2-and-vrc4).

[Jaleco SS88006](https://www.nesdev.org/wiki/INES_Mapper_018) supports
split bank writes, PRG RAM protection and 4, 8, 12 and 16-bit interrupts.
The separate speech chips are unsupported. [Namco 175 and 340](https://www.nesdev.org/wiki/INES_Mapper_210)
use mapper 210 submappers 1 and 2. Legacy battery-backed images select
the 175, including the mirrored 2 KiB save RAM in Family Circuit ’91.
The 340 switches mirroring through its first PRG selector. All three
bank and mirroring diagnostics in `tests/outer_banks.py` agreed with
Mesen 2. Commercial gameplay on these boards remains unverified.

[Bandai FCG](https://www.nesdev.org/wiki/INES_Mapper_016) distinguishes
direct counters at $6000 (submapper 4) from latched ones at $8000
(submapper 5). Unspecified mapper 16 accepts both ranges. Mapper 153
and the old 512 KiB CHR-RAM layout of Famicom Jump II use parallel save
RAM. The game must set all four outer selectors alike. Bloodnes uses
the first selector. Mapper 159 uses the 128-byte X24C01 protocol and
mapper 16 supports the 256-byte 24C02. Serial state survives snapshots.
Writes commit immediately without modeling the chip's programming delay.
Datach requires a separate barcode interface and is unsupported.

Namcot 108 boards (76, 88, 95 and 154) vary in pattern bank size,
pattern address lines and single-screen control. [Mapper 95](https://www.nesdev.org/wiki/INES_Mapper_095)
drives nametable selection with CHR A15. Mapper 77 combines a switchable
pattern ROM window, 6 KiB of pattern RAM and four-screen nametables.
Mapper 96 follows nametable address transitions for Oeka Kids graphics.
Tablet input is separate and unsupported. Jaleco 72 and 92 latch on
rising control bits. External recorded speech is unsupported.

For [mapper 185](https://www.nesdev.org/wiki/CNROM), NES 2.0 submappers
4–7 specify chip select pins. The legacy fallback recognizes the eight
catalog payloads, then estimates the pins for unknown images. Disabled
pattern reads approximate an undriven bus with the low address byte.

### Expansion audio

[Namco 163](https://www.nesdev.org/wiki/Namco_163) on mapper 19
supports banked patterns and nametables, CPU cycle IRQs, protected
external RAM and a shared 128-byte [wavetable and register file](https://www.nesdev.org/wiki/Namco_163_audio).
A battery keeps both memories. The save file holds the external RAM and
then the 128 chip bytes. Older 8 KiB files still load. Use NES 2.0 to
declare a board without external RAM, which saves the chip bytes alone.
Legacy images assume external RAM. Battery boards [hold the chip in reset](https://www.nesdev.org/wiki/Namcot_163_family_pinout)
at power-on. This halts the sound, so a save stays intact until the
program turns it on. Submappers 1 and 2 disable sound.
The default gain assumes a 12 dB boost. The analog output, power-on
contents and debug pins have no hardware validation here. Mixed CHR
ROM and RAM on this mapper is unsupported.

The Namco 163 plays [one channel at a time](https://www.nesdev.org/wiki/Namco_163_audio#Channel_Update),
15 CPU cycles each. PCM averages the last eight turns. This cancels the
rotation of two to four channels and keeps the real 14.9 kHz tone of
eight channels at about half its level.

[VRC6](https://www.nesdev.org/wiki/VRC6) on 24 and 26 includes PRG,
CHR and nametable banking, RAM enable, cycle and scanline IRQs and both
[pulses plus the saw channel](https://www.nesdev.org/wiki/VRC6_audio).
Analog mix levels are approximate.

[Sunsoft 5B](https://www.nesdev.org/wiki/Sunsoft_5B_audio) sound on mapper 69
includes three tones, noise and the 32-step envelope. FME-7 cartridges use
the same mapper without the sound chip, so it starts on the first write to
`$C000–$FFFF`. From then on, snapshots carry the chip state. Volume 12 plays
1.3 dB below a full APU pulse, as [measured on a Gimmick! cartridge](https://forums.nesdev.org/viewtopic.php?t=17741).
The cartridge's amplifier also filters the sound and [compresses loud mixes](https://forums.nesdev.org/viewtopic.php?p=225012#p225012).
Neither is modeled. Against a cartridge recording, one channel is within
0.1 dB at volume 14 and 1.3 dB too loud at 15. Three channels at 15 are
7.6 dB too loud and can saturate the output over a loud APU. Tones above
24 kHz play as their mean level. The harmonics of lower tones can alias.

Run `python3 tests/expansion.py DIR` with the local [audio diagnostics](https://github.com/bbbradsmith/nes-audio-tests/tree/99ef107f3f3ffe19f72937507ca0820a4f5c34cd/build)
to check pitch, silence, relative level and replay after state import.

### Graphics and program banks

NES 2.0 submapper 2 selects AND-type [bus conflicts](https://www.nesdev.org/wiki/Bus_conflict)
on mappers 2, 3, 7, 11 and 34.

[Action 53](https://www.nesdev.org/wiki/INES_Mapper_028) supports
switchable 8 KiB CHR RAM pages and 16 or 32 KiB PRG windows.
[Mapper 78](https://www.nesdev.org/wiki/INES_Mapper_078) implements
both mirroring variants. Unspecified headers use single-screen
mirroring unless the old alternative nametable flag selects H/V.
[Inverted UNROM](https://www.nesdev.org/wiki/UxROM) switches the upper
PRG window on mapper 180.

[Oversize](https://www.nesdev.org/wiki/Oversize) images reach all their
banks on [AxROM](https://www.nesdev.org/wiki/AxROM) up to 512 KiB of PRG,
on [GxROM](https://www.nesdev.org/wiki/GxROM) up to 512 KiB of PRG and
128 KiB of CHR, and on mappers 2, 3, 34, 101 and 180, which use the whole
register byte.

### Cartridge RAM and saves

NES 2.0 headers can specify absent or mirrored PRG RAM. Mappers 28, 67,
75, 78, 180 and 206 have none unless an NES 2.0 size or the iNES battery
bit declares it. [MMC1](https://www.nesdev.org/wiki/MMC1)
supports SNROM RAM disable and banked 16 or 32 KiB work RAM. This
assumes both CHR selectors agree on the shared address lines.
FME-7 selects RAM pages through register 8. Old snapshots and battery
files with 8 KiB of work RAM cannot be loaded for newly banked games
that declare larger capacities. Mixed volatile and battery RAM generally
share one save file. On [MMC5](https://www.nesdev.org/wiki/MMC5#PRG-RAM_configurations)
boards with an explicit 8 KiB battery chip and 8 KiB volatile chip,
the next desktop save writes only the first 8 KiB. Older combined saves
load from their first half. [SOROM](https://www.nesdev.org/wiki/MMC1#SxROM_board_types)
puts the battery on the second chip, selected while CHR bit 3 is set, so
saves hold that chip and combined saves load from their second half.
Earlier 8 KiB SOROM saves hold the volatile chip. Full snapshots still
preserve both chips.
Legacy MMC5 headers use a 64 KiB superset because they omit chip sizes.

Mappers 3, 4, 11, 19, 24, 26, 66 and 78 use the NES 2.0 volatile CHR RAM size
for banked pattern memory up to 128 KiB. Mapper 4 images over 512 KiB
can use the [1 MiB flash board extension](https://forums.nesdev.org/viewtopic.php?p=206031).
See the [board report tests](../RESUME.md#holy-mapperel) for coverage.

### RAMBO-1 interrupts

Mapper 64 follows [measurements of a Tengen chip](https://github.com/teaguecl/nes_tengen_rambo1_research)
on a jig and in an NTSC console. The [NESdev page](https://www.nesdev.org/wiki/RAMBO-1)
links them as newer than its own text. An A12 rise counts after 16 CPU
cycles low. If A12 has already been low that long at a `$C001` write,
the next rise is ignored. In cycle mode, latch L gives its first
interrupt 4(L+1)+2 cycles after the write, then one every 4(L+1) cycles.
Leaving scanline mode with A12 high, or low for fewer than 16 cycles,
brings that first interrupt 4 cycles sooner. A zero latch interrupts once
per `$C001` write.

The project's [test ROMs](https://github.com/teaguecl/nes_tengen_rambo1_research/tree/main/rom)
G2 to G6 pass. G1 fails because the power-on banks, latch and pending
IRQ are not modeled.

### MMC6 detection and MMC5 limitations

For legacy mapper 4 headers, the two known US HKROM payloads select
MMC6 by combined PRG and CHR checksum. Explicit NES 2.0 submappers take
precedence. Old MMC3 snapshots of these two games are incompatible.

NES 2.0 mapper 4 submapper 3 selects [Acclaim's MC-ACC](https://www.nesdev.org/wiki/NES_2.0_submappers#004:_3_MC-ACC).
Its interrupt counter ignores the length of A12 pulses and clocks on the
first of every eight falls. Legacy headers cannot name this chip and get
the Sharp MMC3 counter.

MMC5 has bank switching, ExRAM, fill mode, extended attributes, a
multiplier and scanline interrupts. The [scanline detector](https://www.nesdev.org/wiki/MMC5#Scanline_detection_and_IRQ)
watches three identical nametable reads and clocks on the next read,
normally the attribute fetch at dot 4. MMC5 audio remains unsupported.
The reset button changes only the registers that have
[reset detection](https://www.nesdev.org/wiki/MMC5#Configuration).
Nametables, fill mode, the multiplier and most banks keep their values.

The [vertical split registers](https://www.nesdev.org/wiki/INES_Mapper_005#Vertical_Split_Mode_($5200))
select an ExRAM region on the left or right, a vertical scroll origin
and a 4 KiB pattern bank. Bloodnes models the commercial CL wiring,
which retains the PPU's fine Y bits. It derives the split column from
the normal background fetch schedule. Fine horizontal scrolling,
rendering interrupted mid-row and unusual fetch patterns need hardware
verification. In eight synthetic scenes, the color boundaries matched
Nestopia in seven, FCEUmm in two and Mesen 2 in one. The case with
three pixels of horizontal scrolling differed from all three. These
comparisons do not decide which behavior matches a console.

## Disk System

The native player and agent accept headered and raw `.fds` images with
one to eight 65,500-byte sides. Supply your own 8 KiB BIOS in the working
directory as `disksys.rom` or set its path before launching.

```sh
export BLOODNES_FDS_BIOS="/path/to/disksys.rom"
bin/bloodnes play "/path/to/disk.fds"
```

Side 1 starts inserted. Press F2 to eject or reinsert it. Press F3 to
insert the next side. For a disk-change prompt, eject first and wait for
the game to detect removal. In an agent session use `nes.request("disk")`
for drive status, `nes.request("disk", side=0)` to eject and a one-based
side number to insert. The player stores changed tracks in a private
`.track` sidecar on exit. Keep this and any disk snapshots private since
they include disk content. The source image and BIOS stay unchanged.

This support is experimental. The [disk controller](https://www.nesdev.org/wiki/FDS)
models block gaps, checksums, read and write transfers, IRQs and a
wavetable channel. The drive seek time and audio mix are approximate.
The diagnostic in `tests/fds.py` boots original code, loads it into RAM
and checks mid-transfer replay. Commercial BIOS and game behavior,
unusual disk layouts and physical drive timing still need verification.

## Regional timing

Bloodnes uses NTSC by default. It reads PAL from NES 2.0 byte 12 and
clean iNES byte 9. Known PAL-only legacy payloads also select PAL. Use `BLOODNES_REGION=pal` or `BLOODNES_REGION=ntsc`
for a regionless or dual-region game. `bin/bloodnes info FILE` shows the selected
region. Snapshots require the same region on restore.

PAL mode uses [312 lines and 16 PPU dots per five CPU cycles](https://www.nesdev.org/wiki/Cycle_reference_chart),
50 Hz pacing, PAL emphasis bits, audio periods and frame interrupts. The
library runner scores ten PAL APU programs from their displayed verdicts.
The desktop and Zapper use the [2C07 black border](https://www.nesdev.org/wiki/PPU_rendering#PAL).
Use `nes.image(display=True)` or the `display` operation for that picture.
The default `image` and frame hashes retain the raw 256×240 picture.
PAL video, OAM refresh, DMA edge cases and startup alignment still need
comparison with physical consoles. Dendy timing is unsupported.

## Controller ports

The ports follow the front-loading NES-001. A pad shifts once per
[unbroken run of reads](https://www.nesdev.org/wiki/DMA#Register_conflicts)
of its port. `LSR $4016,X` reads on two adjacent cycles and takes one bit.
The AV Famicom behaves the same. An RF Famicom shifts on every read cycle.

## CPU and power-on settings

Normal play uses the FF behavior of immediate LAX ($AB). This
undocumented instruction loads the supplied byte into both A and X.
[Reported hardware behavior](https://www.nesdev.org/wiki/Talk%3AProgramming_with_unofficial_opcodes)
can vary. Snapshots automatically resume with their saved behavior.
Setting `BLOODNES_LXA=EE` or `BLOODNES_LXA=FF` explicitly locks the
session to that model and rejects incompatible snapshots.

The [single-step traces](https://github.com/SingleStepTests/65x02/tree/main/nes6502)
expect EE. `tests/cpu.sh` uses that model for all 256 files by default.
For a direct comparison with the console, `BLOODNES_LXA=FF tests/cpu.sh`
reports 4,422 differences confined to $AB. Neither run skips any cases.
The native tests independently check the console behavior for all
65,536 accumulator and operand combinations.

The [DMC interrupt](https://www.nesdev.org/wiki/APU_DMC) reaches the CPU on
the cycle after the last sample byte is fetched. If that cycle ends an
instruction, one more instruction runs before the handler. This cycle is
inferred, since no known console test measures it. The
[logic traced from the chip](https://github.com/emu-russia/breaks/blob/ae0f1726ce972065adcbc236b2d22db31be752f6/HDL/APU/dpcm.v#L323-L327)
can set the flag only on a put, the second half of an APU cycle, so never
during the fetch. [Test 19 of 7-dmc_basics](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/apu_test/source/7-dmc_basics.s#L169-L182)
reads the flag before the second put after the fetch, which leaves the
first. Mesen 2 agrees. Nestopia accepts the interrupt one cycle earlier,
and AccuracyCoin passes with either timing.

Bit 5 of a [$4015 read](https://www.nesdev.org/wiki/APU#Status) is
open bus. When sample DMA stalls the read, the bit comes from the sample
byte, the last value on the CPU's data bus.

Each PCM sample is the mean of the five APU channels over the 1/48,000 s
that follows it. One reading per sample would fold everything above 24 kHz
into false tones and loud noise. Against a
[recording of a front-loading NES](https://github.com/christopherpow/nes-test-roms/tree/95d8f621ae55cee0d09b91519a8989ae0e64753b/volume_tests)
noise still plays 1 to 3.4 dB too loud. The console's
[14 kHz low-pass filter](https://www.nesdev.org/wiki/APU_Mixer) is not
modeled. Sound chips on cartridges are still read once per sample.

Power-on palette RAM defaults to [a measured NTSC sample](https://github.com/christopherpow/nes-test-roms/blob/95d8f621ae55cee0d09b91519a8989ae0e64753b/blargg_ppu_tests_2005.09.15b/source/power_up_palette.asm).
Real units can differ. Use `BLOODNES_POWER_PALETTE=zero` to replay movies
recorded with the old startup colors. Reset preserves palette RAM.

Reset silences the APU and cancels any requested OAM or sample transfer.
The triangle and the sample level return to their
[documented reset state](https://www.nesdev.org/wiki/CPU_power_up_state#APU).

CPU work RAM starts at zero. Set `BLOODNES_POWER_RAM=striped` to alternate
four zero bytes and four $FF bytes throughout the 2 KiB at power-on.
This reproduces the [replay archive's startup convention](https://github.com/alyosha-tas/NES_replay_files/tree/841749f770847cbcb5d3af38c3bb72cec46f2b48)
for games such as Marble Madness and Rad Racer. For the Golf recording
use `BLOODNES_POWER_RAM=ones` to fill all 2 KiB with $FF. Neither setting
changes cartridge RAM or overwrites memory during a soft reset.

The reset button follows the [front-loading NES-001](https://www.nesdev.org/wiki/PPU_power_up_state),
where it also resets the PPU. The picture restarts on scanline 0, and the
first frame has its full length whatever the startup settings below.
PPUCTRL, PPUMASK, the scroll latches and the PPUDATA buffer are cleared.
RAM, OAM, palettes and nametables stay. The console also ignores some PPU
writes for about one frame. Bloodnes accepts them at once. Disk System
images follow the Famicom, where the picture keeps running.

For NTSC movie replay the first opcode normally starts on scanline 0
at PPU dot 21, with even frame parity. Set `BLOODNES_POWER_DOT` (0–340)
and `BLOODNES_POWER_ODD` (0 or 1) to change this alignment. Parity
determines which rendered frames lose one dot. The CPU still starts
after seven clocks. Save states retain the alignment. The setting that
reproduces a recording can be ambiguous and does not establish the
power-on phase of the console used for the recording.
On a front-loading NES-001 the CPU and the PPU leave reset together. That
PPU [ignores writes](https://www.nesdev.org/wiki/PPU_power_up_state) to
PPUCTRL, PPUMASK, PPUSCROLL and PPUADDR for about 29,658 CPU cycles.
Bloodnes accepts them at once. Set `BLOODNES_POWER_PPU=reset` to check
that a program waits long enough. In the WebAssembly API, pass
`{ppu: 'reset'}` to the Bloodnes constructor for the same check.
The console also draws its first frame
at full length, which is `BLOODNES_POWER_ODD=1`.

## Zapper

The [Zapper](https://www.nesdev.org/wiki/Zapper) reads a full white, light
gray or dark gray field as lit for 26, 24 or 19 scanlines, as measured on a
CRT. A target with fewer lit rows reads lit for less time.

## Video

Sprite fetches use the copies that evaluation made in secondary OAM. A
write to OAM in blanking reaches the picture at the next evaluation.

The [pre-render line](https://www.nesdev.org/wiki/PPU_rendering#Pre-render_scanline_(-1_or_261))
fetches the sprites that scanline 239 left there and compares them as
scanline 5 (55 on PAL). A game that clears OAM with zeros can show
[one corner pixel](https://forums.nesdev.org/viewtopic.php?t=26291) on
scanline 0. It alternates between the right and left edge as NTSC frames
skip a dot. If scanline 239 ends with the picture off, those copies
[fade](https://www.nesdev.org/wiki/PPU_OAM#Dynamic_RAM_decay) and the line
fetches empty slots. Rendering switched on or off inside a line's sprite
clear, evaluation or fetch is still approximate.

On the NTSC PPU, [disabling rendering during sprite evaluation](https://forums.nesdev.org/viewtopic.php?t=18414)
leaves OAMADDR one byte past the current primary OAM address. A later
sprite DMA can start there if the game omits a write to $2003, as in
T&C Surf Designs. Bloodnes models the address visible after blanking.
The precise electrical timing of the increment is still uncertain.

A PPUCTRL write changes the nametable and NMI bits at once. The pattern
table and sprite size bits pass a second latch and reach the fetches four
dots after the write cycle begins. The timing follows the `bkg_pat_out`,
`spr_pat_out` and `spr_size_out` nodes of the [Visual 2C02](https://www.nesdev.org/wiki/Visual_2C02).

When a PPUMASK write leaves rendering enabled, Bloodnes applies the new
layer and color settings four dots after the write cycle begins. This
matches the last three background pixels on row 183 of Rollerblade Racer
in both Lemurs and Mesen 2. The [documented delay](https://www.nesdev.org/wiki/PPU_programmer_reference#PPUMASK)
is approximate. The exact boundary still needs a console measurement.

Bloodnes tracks NTSC [color emphasis](https://www.nesdev.org/wiki/Colour_emphasis)
per pixel, including changes within a scanline. Desktop video, PNG
captures and Zapper sensing share the same display colors. Frames with
emphasis use RGB PNGs. Other frames keep the indexed format. Agent
`image_crc` and the `run` and `replay` video checksums still cover the raw
palette indices. Use the PNG when comparing tints. See the
[color tests](../RESUME.md#ntsc-color-emphasis) for calibration limits.

PPUDATA reaches palette RAM only while the PPU is not rendering. Colors
still being uploaded when the [pre-render line](https://www.nesdev.org/wiki/PPU_rendering#Pre-render_scanline_(-1_or_261))
starts are lost.

A second PPUADDR write during rendering copies t into v four dots after
the write cycle begins. When the copy lands on a scroll increment, both
registers keep the [bitwise AND of the two addresses](https://www.nesdev.org/wiki/PPU_glitches#PPU-internal_bus_conflicts).
Console recordings of `split_scroll_delay.nes` show the resulting jump to
the [top of a nametable](https://forums.nesdev.org/viewtopic.php?p=230336#p230336).
Tests on an [NTSC console](https://forums.nesdev.org/viewtopic.php?p=231274#p231274) confirm the coarse X case.
