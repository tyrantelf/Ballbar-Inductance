# Ballbar Alt (`124.30 mm` Wireless `LDC1612` + `ESP32-S3` Telescoping Ballbar)

> [!WARNING]
> This project is still highly under development AND mostly created using AI. I would _highly_ recommend you avoid treating it as a real piece of hardware until I finish building one and verify its capabilities.

Open-hardware mechanical CAD, KiCad 10 4-layer electronics, and interactive 3D assembly viewer for a **`124.30 mm`** nominal ball-center-to-ball-center telescoping CNC ballbar (`±1.75 mm` mechanical stroke, `Ø16.0 mm` OD).

## Visual Overview

### Assembled Device (Exterior)
![Assembled Ballbar Exterior](docs/images/device_full.png)

### Internal Cutaway (Coils, Target, Bushings, PCB & LiPo)
![Ballbar Half-Cutaway](docs/images/device_cutaway.png)

### Unified 4-Layer PCB (3D Render)
![Unified 4-Layer PCB 3D Render](docs/images/pcb_render.png)

### PCB Layout & Functional Diagram
![PCB Layout and Block Diagram](docs/images/pcb_diagram.svg)

See also: [Full KiCad Schematic (SVG)](docs/images/pcb_schematic.svg)

## Architecture Overview

- **Sensing Core:** Dual-coaxial differential coils (`2 × 27` turns `30 AWG`) driven by an **`LDC1612DNTR`** + `40 MHz` CMOS oscillator (`Ch0 = 1 nF C0G`, `Ch1 = 2 nF C0G` frequency separation) tracking a `Ø8.0 × 6.0 × 12.0 mm` `C110` copper target sleeve bonded to a `Ø6.00 mm` `ZrO₂` ceramic rod.
- **Wireless & Power:** Unified **`50.0 × 12.0 × 1.0 mm`** 4-layer PCB (`ESP32-S3FH4R2`, `2.4 GHz` chip antenna inside an extended `G10` fiberglass rear radome sleeve with `+7.0 mm` clearance to the rear end cap, `TMP112AIDRLR` temperature sensor, `LR4054A-T` charger + `TLV75733PDRVR` WSON-6 3.3 V LDO, flush `USB-C`, protected `401035` LiPo + `0.35 mm` rigid `G10` shield).
- **Bearings:** Straddle-bearing geometry (`6.0 mm` front & rear bearing zones spaced `28.5 mm` apart) supporting polymer bushings or drop-in MSLA resin counter-wound spiral flexure cartridges.

## Repository Structure

| Path | Contents |
| :--- | :--- |
| `kicad/ballbar_alt/` | KiCad 10 4-layer schematic, PCB, `.kicad_dru` rules, custom footprints (`ballbar_alt.pretty/`), and STEP 3D models (`3dmodels/`). |
| `kicad/ballbar_alt/manufacturing/` | Ready-to-order Gerbers (`ballbar_alt_gerbers.zip`), JLCPCB & PCBWay BOM/CPL CSVs (`32` unique BOM lines / `63` Top-side placements), and [ordering.md](kicad/ballbar_alt/manufacturing/ordering.md). |
| `models/parts/` | Printable/machinable mechanical STLs and `full_assembly.stl`. |
| `models/flexure/` | Drop-in `6.00 mm` MSLA/SLA resin counter-wound spiral flexure cartridge STLs (`0.45 mm` nominal, `0.35 mm` soft, `1.40 mm` spacers, `6.00 mm` preview, bench test jig). |
| `models/*.glb` & `viewer/` | Pre-built glTF 2.0 assembly + PCB models and interactive Three.js CAD viewer (vendored Three.js included). |
| `docs/images/` | Device exterior & cutaway renders, PCB 3D render, annotated PCB architecture diagram, and schematic SVG. |
| `ldc1612_sensor_viewer.html` | Self-contained offline single-file 3D HTML viewer (open directly in any browser without a server). |

## Quick Commands

- **View interactive 3D assembly locally** *(zero external install required)*:
  ```bash
  python serve.py
  ```
- **Regenerate mechanical CAD STLs & glTF assembly** *(requires KiCad 10 `kicad-cli` to re-export `models/ballbar_alt_pcb.glb`)*:
  ```bash
  python generate_models.py
  ```
- **Regenerate MSLA resin flexure STLs**:
  ```bash
  python generate_flexure.py
  ```
- **Build standalone single-file HTML viewer (`ldc1612_sensor_viewer.html`)**:
  ```bash
  npm install
  python build_standalone.py
  ```
