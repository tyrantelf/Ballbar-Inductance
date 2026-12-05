# Ballbar PCB Fabrication & Assembly Ordering Guide (`ballbar_alt`)

## Exported Manufacturing Files

| File | Fab Target | Contents |
| :--- | :--- | :--- |
| [`ballbar_alt_gerbers.zip`](./ballbar_alt_gerbers.zip) | JLCPCB & PCBWay | `14` files: `F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu`, `F/B.Mask`, `F/B.Paste`, `F/B.Silkscreen`, `Edge.Cuts`, `PTH.drl`, `NPTH.drl`, `.gbrjob` |
| [`ballbar_alt_bom_jlcpcb.csv`](./ballbar_alt_bom_jlcpcb.csv) | JLCPCB | `33` unique lines / `63` populated components (`LCSC Part #` included, `14` DNP / bare-pad footprints excluded) |
| [`ballbar_alt_cpl_jlcpcb.csv`](./ballbar_alt_cpl_jlcpcb.csv) | JLCPCB | `63` `Top`-side pick-and-place entries (`1:1` match with BOM) |
| [`ballbar_alt_bom_pcbway.csv`](./ballbar_alt_bom_pcbway.csv) | PCBWay | `33` unique lines / `63` parts with `Qty`, `Type` (`J3` flagged `SMD+TH Shield`), and `LCSC Part #` |
| [`ballbar_alt_cpl_pcbway.csv`](./ballbar_alt_cpl_pcbway.csv) | PCBWay | `63` `Top`-side centroid entries (`mm` numeric format) |
| [`ballbar_alt_pos_kicad_raw.csv`](./ballbar_alt_pos_kicad_raw.csv) | Reference | Raw un-filtered KiCad front-side `.pos` CSV export |

---

## Board Fabrication Specifications (Use for Both Fabs)

- **Dimensions:** `44.0 × 12.0 mm` (`Single PCB`)
- **Layers:** `4` layers (`F.Cu / In1.Cu / In2.Cu / B.Cu`)
- **PCB Thickness:** `1.0 mm` *(critical — required to fit inside the `Ø14.0 mm` CF/G10 bore above the `501025` LiPo)*
- **Copper Weight:** `1 oz` outer (`F.Cu` / `B.Cu`), `0.5 oz` inner (`In1.Cu` / `In2.Cu`) *(note: set `0.5 oz` inner copper and `ENIG` explicitly in the fab quote UI regardless of KiCad Board Setup stackup metadata)*
- **Min Trace / Space:** `≥ 0.13 mm` trace / `0.127 mm` (`5 mil`) clearance
- **Min Via Hole / Pad:** `0.20 mm` drill / `0.45 mm` pad *(within standard 4-layer capability at `5:1` aspect ratio)*
- **Via Covering:** **Epoxy Filled & Capped (VIPPO / via-in-pad)** *(strongly recommended because `U1` WSON-12 and `U5` QFN-56 exposed pads contain thermal vias in-pad; on JLCPCB, via-in-pad is a paid option on 4-layer boards or included free on 6-layer boards — if selecting standard tented 4-layer vias instead, monitor `U1`/`U5` reflow for solder wicking/voiding under the center ground pads)*
- **Surface Finish:** **ENIG** *(recommended for flat `0.4 mm`-pitch `U5` QFN-56, `U1` WSON-12, and hand-soldered wire/recovery pads; Lead-Free HASL also works)*
- **Solder Mask / Silkscreen:** Green / White *(or any standard mask)*
- **Impedance Control:** Not required (`0.19 mm` `~50 Ω` RF feed over solid `In1.Cu` `/GND`; `/RF_PI_IN` `7.73 mm` 100% over solid `In1.Cu` `/GND` outside the `ANT1` keepout, `/RF_ANT` `1.78 mm`; `L1` is `0 Ω` bypass with DNP matching pads `C21`/`C22`/`C28`)

---

## Option A: Ordering from JLCPCB (Recommended for Cost)

1. Open **JLCPCB Quote** → **Add Gerber File** → upload `ballbar_alt_gerbers.zip`.
2. Set PCB parameters:
   - **Layers:** `4`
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
5. On the **Bill of Materials** screen, confirm all `33` rows match their `Cxxxxxx` LCSC part numbers (`C19702` `10 µF 10 V 0603` for `C4 & C12`, `C25792` `47 kΩ` for `R22`, `C51118` `AP2112K-3.3TRG1` for `U3`) and are selected for assembly.
6. **CRITICAL — Inspect JLCPCB 3D / 2D Placement Preview Before Paying:**
   KiCad footprints and LCSC/EasyEDA models can differ by `90°` or `180°`. Verify and rotate any misaligned parts in JLCPCB's placement viewer before checkout, especially polarized/keyed and custom-footprint components:
   - **ICs / Regulators:** `U1` (`LDC1612DNTR`), `U2` (`LR4054A-T`), `U3` (`AP2112K-3.3TRG1`, `C51118`), `U4` (`USBLC6-2SC6`), `U5` (`ESP32-S3FH4R2`), `U6` (`TMP112AIDRLR`)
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

- **Intentional DNP & Bare-Pad Footprints Excluded from Assembly (`14` footprints):**
  - **Bare wire solder pads (`5`, `ballbar_alt:WirePads_2P_P2.0mm`):**
    - `J1` (`COIL0_PADS`), `J2` (`COIL1_PADS`) — Coil 0 / Coil 1 twisted-pair wire pads (`F.Cu`)
    - `J4` (`BATT_PADS`) — `501025` LiPo wire pads (`B.Cu`)
    - `J5` (`NTC_EXT1_PADS`), `J6` (`NTC_EXT2_PADS`) — external 100K NTC 3950 thermistor pads (`B.Cu`)
  - **RF matching / tuning pads (`3`, `F.Cu`):** `C21`, `C22`, `C28` — optional pi-network / antenna tuning shunt pads (unpopulated by default; `L1` is `0 Ω`)
  - **Optical fiducials (`2`, `F.Cu`):** `FID1` & `FID2` (`Fiducial:Fiducial_1mm_Mask2mm`)
  - **Bottom-side recovery / UART test pads (`4`, `B.Cu`, `TestPoint_Pad_D1.0mm`):**
    - `TP1` = `/ESP_EN` (`CHIP_PU`), `TP2` = `/UART_TX` (`U0TXD`), `TP3` = `/UART_RX` (`U0RXD`), `TP4` = `/GND` (use with `SW1` boot button for serial UART recovery)
- **Custom Footprints (`ballbar_alt.pretty`):**
  - `J3` uses custom datasheet-matched footprint `ballbar_alt:GT-USB-7055AB` (exact mid-mount shield tabs, signal pads, and NPTH locator holes) and `ANT1` uses `ballbar_alt:RFECA3216060A1T` (3-pad end-feed footprint with `8.0 × 3.0 mm` `ANT1` ground keepout, `F.Mask`/`F.Paste` restricted to the `0.70 mm` solderable tip on Pads 1 & 3, and direct `0.70 mm` `/GND` bridge + stitching vias at the keepout edge). Still visually confirm `J3` and `ANT1` alignment in the fab's placement preview before checkout.
- **Mechanical Insulation Above `501025` LiPo:**
  - Before installing the assembled PCB into the housing above the `501025` LiPo cell, trim any protruding bottom-side `J3` USB-C shield legs flush and apply **Kapton (polyimide) tape** over the bottom side under `J3` (and nearby `B.Cu` solder joints) so sharp shield pins cannot puncture the LiPo pouch under shock or clamping pressure.
