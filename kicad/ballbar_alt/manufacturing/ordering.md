# Ballbar PCB Fabrication & Assembly Ordering Guide (`ballbar_alt`)

## Exported Manufacturing Files

| File | Fab Target | Contents |
| :--- | :--- | :--- |
| [`ballbar_alt_gerbers.zip`](./ballbar_alt_gerbers.zip) | JLCPCB & PCBWay | `14` files: `F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu`, `F/B.Mask`, `F/B.Paste`, `F/B.Silkscreen`, `Edge.Cuts`, `PTH.drl`, `NPTH.drl`, `.gbrjob` |
| [`ballbar_alt_bom_jlcpcb.csv`](./ballbar_alt_bom_jlcpcb.csv) | JLCPCB | `32` unique lines / `63` populated components (`LCSC Part #` included, `13` DNP / bare-pad footprints excluded) |
| [`ballbar_alt_cpl_jlcpcb.csv`](./ballbar_alt_cpl_jlcpcb.csv) | JLCPCB | `63` `Top`-side pick-and-place entries (`1:1` match with BOM) |
| [`ballbar_alt_bom_pcbway.csv`](./ballbar_alt_bom_pcbway.csv) | PCBWay | `32` unique lines / `63` parts with `Qty`, `Type` (`J3` flagged `SMD+TH Shield`), and `LCSC Part #` |
| [`ballbar_alt_cpl_pcbway.csv`](./ballbar_alt_cpl_pcbway.csv) | PCBWay | `63` `Top`-side centroid entries (`mm` numeric format) |
| [`ballbar_alt_pos_kicad_raw.csv`](./ballbar_alt_pos_kicad_raw.csv) | Reference | Raw un-filtered KiCad front-side `.pos` CSV export |

---

## Board Fabrication Specifications (Use for Both Fabs)

- **Dimensions:** `50.0 × 12.0 mm` (`Single PCB`)
- **Layers & Stackup:** `4` layers (`F.Cu / In1.Cu / In2.Cu / B.Cu`) — select **`JLC04101H-3313`** stackup (`~0.10 mm` 3313 prepreg between `F.Cu` and `In1.Cu` `/GND` so the `0.19 mm` RF microstrip stays near `50 Ω`)
- **PCB Thickness:** `1.0 mm` *(critical — required to fit inside the `Ø14.0 mm` CF/G10 bore above the protected `401035` LiPo and `0.35 mm` G10 insulator shield)*
- **Copper Weight:** `1 oz` outer (`F.Cu` / `B.Cu`), `0.5 oz` inner (`In1.Cu` / `In2.Cu`) *(note: set `0.5 oz` inner copper and `ENIG` explicitly in the fab quote UI regardless of KiCad Board Setup stackup metadata)*
- **Min Trace / Space:** `≥ 0.13 mm` trace / `0.127 mm` (`5 mil`) clearance
- **Min Via Hole / Pad:** `0.20 mm` drill / `0.45 mm` pad *(within standard 4-layer capability at `5:1` aspect ratio)*
- **Via Covering:** **Epoxy Filled & Capped (VIPPO / via-in-pad)** *(strongly recommended because `U1` WSON-12 and `U5` QFN-56 exposed thermal pads contain thermal vias; all non-EPAD SMD pads are 100% free of drill-in-pad — if selecting standard tented 4-layer vias instead, monitor `U1`/`U5` reflow for solder wicking/voiding under the center thermal pads)*
- **Surface Finish:** **ENIG** *(recommended for flat `0.4 mm`-pitch `U5` QFN-56, `U1` WSON-12, and hand-soldered wire/recovery pads; Lead-Free HASL also works)*
- **Solder Mask / Silkscreen:** Green / White *(or any standard mask)*
- **Impedance Control:** Controlled-impedance paid add-on not required when using **`JLC04101H-3313`** (`0.19 mm` `~50 Ω` RF feed over solid `In1.Cu` `/GND`; `/RF_PI_IN` 100% over solid `In1.Cu` `/GND` outside the `ANT1` keepout, `/RF_ANT` straight through-feed; `L1` is `0 Ω` bypass with DNP matching pads `C21`/`C22` whose `F.Paste` is disabled)*

---

## Option A: Ordering from JLCPCB (Recommended for Cost)

1. Open **JLCPCB Quote** → **Add Gerber File** → upload `ballbar_alt_gerbers.zip`.
2. Set PCB parameters:
   - **Layers:** `4`
   - **Stackup:** **`JLC04101H-3313`**
   - **PCB Thickness:** `1.0 mm`
   - **Outer Copper Weight:** `1 oz` | **Inner Copper Weight:** `0.5 oz`
   - **Via Covering:** **Epoxy Filled & Capped** *(or **Tented** if accepting standard 4-layer process; see thermal-via note above)*
   - **Surface Finish:** **ENIG** (or HASL Lead-Free)
3. Enable **PCB Assembly**:
   - **PCBA Type:** **Economic** *(supported because all `63` assembled parts are on **Top Side** only)*
   - **Assembly Side:** **Top Side**
   - **Tooling Holes:** Added by **JLCPCB**
   - *Note:* `J3` (`GT-USB-7055AB`, `C22383826`) has `4` through-hole shield tabs alongside its SMD signal pins; JLCPCB Economic will either add a small manual/wave solder charge for `J3` shield tabs or prompt during review.
4. Upload **BOM** (`ballbar_alt_bom_jlcpcb.csv`) and **CPL** (`ballbar_alt_cpl_jlcpcb.csv`).
5. On the **Bill of Materials** screen, confirm all `32` rows match their `Cxxxxxx` LCSC part numbers (including Rev 5 updates: `U3` = `TLV75733PDRVR` WSON-6 `C2868428`, `U4` = ST `USBLC6-2SC6` `C7519`, `U6` = TI `TMP112AIDRLR` `C28927` *[low stock watch — verify availability or substitute compatible `TMP112AIDRL` reel]*, `C5` = `10 µF 0603` `C19702`, `C3` = `1 µF` `C52923`, `R7` = `1 kΩ` `C11702`, `R18/R19` = `470 kΩ 1%` `C137976`, `R11/R21` = `100 kΩ 1%` `C25741`, `R22` = `47 kΩ` `C25792`) and are selected for assembly.
6. **CRITICAL — Inspect JLCPCB 3D / 2D Placement Preview Before Paying:**
   KiCad footprints and LCSC/EasyEDA models can differ by `90°` or `180°`. Verify and rotate any misaligned parts in JLCPCB's placement viewer before checkout, especially polarized/keyed and custom-footprint components:
   - **ICs / Regulators:** `U1` (`LDC1612DNTR`), `U2` (`LR4054A-T`), `U3` (`TLV75733PDRVR`, `C2868428`), `U4` (ST `USBLC6-2SC6`, `C7519`), `U5` (`ESP32-S3FH4R2`), `U6` (`TMP112AIDRLR`, `C28927`)
   - **Transistors / Diodes / Oscillators / Custom Footprints:** `Q1` & `Q2` (`AO3401A`, `C15127`), `D1` (`B5819W`), `D2`, `D3`, `Y1`, `Y2`, `J3` (`ballbar_alt:GT-USB-7055AB`), `ANT1` (`ballbar_alt:RFECA3216060A1T`)

---

## Option B: Ordering from PCBWay

1. Open **PCBWay Instant Quote** → **PCB + Assembly** → upload `ballbar_alt_gerbers.zip`.
2. Set PCB parameters: **4 Layers**, **1.0 mm** thickness, **`5/5 mil` (`0.127 mm`)** min track/space, **`0.20 mm`** min hole, **Epoxy Filled & Capped vias (VIPPO)** *(or Tented)*, **ENIG** (or Lead-Free HASL).
3. On the **Assembly** tab:
   - **Assembly Type:** **Turnkey**
   - **Side:** **Top** only (`63` placements; `J3` has `4` shield through-hole pins)
   - **BOM File:** `ballbar_alt_bom_pcbway.csv`
   - **Centroid File:** `ballbar_alt_cpl_pcbway.csv`
4. Wait for PCBWay engineer DFM/BOM confirmation (the `LCSC Part #` column identifies exact MPNs/LCSC codes) and approve their placement preview before payment.

---

## Pre-Order & Assembly Checklist

- **Intentional DNP & Bare-Pad Footprints Excluded from Assembly (`13` footprints):**
  - **Bare wire solder pads (`5`, `ballbar_alt:WirePads_2P_P2.0mm`):**
    - `J1` (`COIL0_PADS`), `J2` (`COIL1_PADS`) — Coil 0 / Coil 1 twisted-pair wire pads (`F.Cu`)
    - `J4` (`BATT_PADS`) — protected `401035` LiPo wire pads (`B.Cu`, clear of cell envelope `X > 136.5 mm`; confirm PCM has UVLO `>= 2.75 V` & OC cutoff `>= 1.0 A`)
    - `J5` (`NTC_EXT1_PADS`), `J6` (`NTC_EXT2_PADS`) — external 100K NTC 3950 thermistor pads (`B.Cu`, `X > 136.5 mm`; route `J6` wires strictly forward along `B.Cu` over the ground plane, never back over `ANT1`)
  - **RF matching / tuning pads (`2`, `F.Cu`):** `C21`, `C22` — optional L/shunt tuning pads (`F.Paste` omitted, unpopulated by default; `L1` is `0 Ω`)
  - **Optical fiducials (`2`, `F.Cu`):** `FID1` & `FID2` (`Fiducial:Fiducial_1mm_Mask2mm`)
  - **Bottom-side recovery / UART test pads (`4`, `B.Cu`, `TestPoint_Pad_D1.0mm`):**
    - `TP1` = `/ESP_EN` (`CHIP_PU`), `TP2` = `/UART_TX` (`U0TXD`), `TP3` = `/UART_RX` (`U0RXD`), `TP4` = `/GND` (use with `SW1` boot button for serial UART recovery)
- **Custom Footprints (`ballbar_alt.pretty`):**
  - `J3` uses custom datasheet-matched footprint `ballbar_alt:GT-USB-7055AB` (vertical top-mount shield tabs, signal pads, NPTH locator holes, and notched courtyard), `U5` uses custom datasheet-matched `QFN-56-1EP_7x7mm_P0.4mm_EP5.5x5.5mm_ESP32S3FH4R2` (`5.50 × 5.50 mm` EPAD with `4×4` segmented paste and 9 thermal vias), and `ANT1` uses `ballbar_alt:RFECA3216060A1T` (`F.Mask`/`F.Paste` restricted to solderable tips on Pads 1 & 3). Still visually confirm `J3`, `U5`, and `ANT1` alignment in the fab's placement preview before checkout.
- **LDC1612 Coil Tank `R_P` Verification (`R_P >= 0.8–1.0 kΩ`):**
  - During bench bring-up of the hand-wound `27`-turn `30 AWG` coil tanks (`Ch0 = 1 nF`, `Ch1 = 2 nF`), verify parallel tank resistance **`R_P >= 0.8–1.0 kΩ`** (`Q >= 10`) inside the ferrite shield so `LDC1612` (`U1`) drive current stays safely within datasheet limits (`IDRIVE` auto-calibration / manual `IDRIVE` tuning).
- **Mechanical Insulation Above Protected `401035` LiPo & Collar Relief:**
  - Use a **protected `401035` LiPo cell** (`4.0 × 10.0 × 35.0 mm`, overall PCM length `<= 36.5 mm`, UVLO `>= 2.75 V`, overcurrent trip `>= 1.0 A`) with the **`0.35 mm` rigid G10 insulator shield** bonded above it (`>= 1.05 mm` air/Delrin gap below `PCB B.Cu`), and trim any protruding bottom-side `J3` USB-C shield legs flush + apply **Kapton (polyimide) tape** under `J3` so sharp pins cannot puncture the LiPo pouch under shock or clamping pressure.
  - `battery_tray.stl` includes integrated underside PCB support ribs under `J3` (`z = 57.5..59.5` and `66.5..68.5 mm`) resting on the `0.35 mm` G10 battery shield, transferring USB-C plug insertion force (`5–20 N`) cleanly to the enclosure wall.
  - `rf_radome_sleeve.stl` mates via a flush `Ø14.00 mm` ID half-lap spigot (`z = 52.5..55.5 mm`) with an open-front USB-C slot (`z = 52.5..67.9 mm`, `w = 3.80 mm`) allowing rear-to-front slide-on assembly over vertical `J3`, plus a `2.6 × 2.6 mm` top boot-access pinhole over `SW1` (`z = 90.0 mm`).
- **Pre-Assembly Verification & Bring-Up Notes:**
  - **`SW1` (`TS-1187A-B-A-B`, `C318884`) Terminal Continuity Check:** Before reflow, ohm-check a loose switch to confirm opposite `6.0 mm` lead pairs (`1` vs `2` on `SW_Push_1P1T_XKB_TS-1187A`) are open at rest and close only when pressed (do not assemble if rotated internally, which would short `/ESP_BOOT` to `/GND`).
  - **`J3` (`GT-USB-7055AB`) Pin-in-Paste (`F.Paste`):** `F.Paste` is enabled on the `4` oval through-hole shield slots for JLCPCB SMT pin-in-paste; confirm acceptance during JLCPCB DFM review.
  - **RF Matching (`L1`, `C21`, `C22`):** `L1 = 0 Ω` bypass with `C21`/`C22` DNP are baseline pads; VNA-tune a CLC π-network during bring-up if return loss or harmonic suppression needs optimization inside the `Ø14 mm` G10 radome.
