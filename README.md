# heavy-sim-cockpit

**Open-source 4-module heavy equipment simulation cockpit** built for **Dirt Town**, Farming Simulator, Construction Simulator, and earthmoving sims—combining a **Symmetric Side Console V3 (`324 × 140 mm`, `22°` slope, forward-folding 7.0" touchscreen clamshell lid)** with **cordless dual Engcon MIG2/SVAB L8-style tiltrotator joysticks** (which also run **100% standalone without any dashboard** via USB-C, Bluetooth BLE, or a `C$10` dongle), **flanged-bearing cam gimbals** (with optional 5 mm metal `.DXF` upgrades), **14-bit magnetic encoders (`MT6701`)**, **modular 4-port USB-C hub & rear joystick charging**, and **JLCPCB pre-populated PCBs (`46 PASS / 0 FAIL` hardware contract) + Process-Grouped `3201PA-F` SLS Nylon / Optional SLA Knobs / Home ASA-PETG-CF (`42/42` single-solid STEPs & watertight STLs, `9/9` DFM & kinematic gates)**.

![Cockpit Overview](cad/renders/cockpit_overview.png)

---

## Key Capabilities, Honest 2-Rig Cost Breakdown & Standalone Modes

Commercial dual FarmSticks give you plastic ball-and-cup gimbals, dangling USB cables, and zero side console. **Candidly, outsourcing SLS Nylon + JLCPCB PCBA is not cheaper than buying retail Thrustmaster FarmSticks (`C$234/stick` full-BOM wireless with SLS+SLA).** The value add is what retail sticks cannot give you: **dual contactless magnetic thumb rollers per hand, flanged ball-bearing cam gimbals, real-scale `158 mm` mirrored Engcon grips with `75A` TPU comfort pads, and a folding 7" cab touchscreen dashboard**—or home-print Folder 1 & 2 in `PA-CF`/`PETG-CF` to beat **`~C$140–C$165/stick`**:

| Build Configuration *(Exact `bom/BOM.csv` Sum)* | 2 Rigs (4 Sticks ± 2 Dashboards) | 1 Rig (2 Sticks ± 1 Dashboard) | Per-Stick / Per-Rig (2-Rig) |
| :--- | :---: | :---: | :---: |
| **Sticks + 7" Dashboard — Full Wireless** *(JLCPCB SLS+SLA + PCBA)* | **C$1,314.25** *(~$949 USD)* | **C$735.85** *(~$531 USD)* | **C$657.13 / rig** |
| **Sticks + 7" Dashboard — Wired Day-1** *(JLCPCB SLS+SLA, no `21700`/leads)* | **C$1,256.65** *(~$907 USD)* | **C$707.05** *(~$511 USD)* | **C$628.33 / rig** *(saves C$57.60)* |
| **Sticks + 7" Dashboard — Full Wireless** *(Home `PA-CF`/`PETG-CF` + PCBA)* | **C$1,094.25** *(~$790 USD)* | **C$625.85** *(~$452 USD)* | **C$547.13 / rig** *(saves ~C$220)* |
| **Sticks + 7" Dashboard — Wired Day-1** *(Home `PA-CF`/`PETG-CF`, no `21700`)* | **C$1,036.65** *(~$748 USD)* | **C$597.05** *(~$431 USD)* | **C$518.33 / rig** *(lowest full rig)* |
| **4 Sticks Only (Standalone) — Full Wireless** *(JLCPCB SLS+SLA + PCBA)* | **C$936.65** *(~$676 USD)* | **C$547.55** *(~$395 USD)* | **C$234.16 / stick** |
| **4 Sticks Only (Standalone) — Wired Day-1** *(JLCPCB SLS+SLA, no `21700`)* | **C$879.05** *(~$635 USD)* | **C$518.75** *(~$375 USD)* | **C$219.76 / stick** |
| **4 Sticks Only (Standalone) — Full Wireless** *(Home `PA-CF`/`PETG-CF`)* | **C$716.65** *(~$517 USD)* | **C$437.55** *(~$316 USD)* | **C$179.16 / stick** *(~C$154* w/o dash prints)* |
| **4 Sticks Only (Standalone) — Wired Day-1** *(Home `PA-CF`/`PETG-CF`, no `21700`)* | **C$659.05** *(~$476 USD)* | **C$408.75** *(~$295 USD)* | **C$164.76 / stick** *(~C$140* w/o dash prints)* |

*Exact `BOM.csv` reconciliation (`47` rows): Full Wireless sums every row in [`bom/BOM.csv`](bom/BOM.csv) (`C$735.85` 1-Set / `C$1,314.25` 2-Set). Wired Day-1 subtracts `21700` cells + `JST-PH` leads (`-C$28.80` / `-C$57.60`); Sticks Only subtracts all `17` Dashboard-only rows (`-C$188.30` / `-C$377.60`; omitting console-only Folder 2/3 prints saves another `~C$50/set`); Home `PA-CF`/`PETG-CF` saves `-C$110` (1-Set) / `-C$220` (2-Set). **Extras not in `BOM.csv` totals:** shipping/tax, wire spools, and an external `5V/3A` power brick (only if your PC USB-C port doesn't supply `3 A`). Live JLCPCB checkout notes: `Folder 1` SLS (`~C$92/set`) + `Folder 2` SLA (`~C$34/set`, `Surface Finish: No` on `thumb_button_cap < 1 cm3`) = **`C$126.46/set` shipped**; `main_controller` Standard turnkey **`Qty 5` `~C$175.80`** (`~$127 USD`, covers 4 sticks + 1 spare; Economic w/o `U1` `~C$91.56` + `~C$40` loose `U1`); `grip_control_pcb` **`Qty 5` `C$77.75`** (`~$56 USD`); `mt6701_sensor_pod` **`Qty 20` Economic minus `U1` `~C$42`** (`Qty 5` was `C$29.82`) + **`20× MT6701CT-STD` `~C$42`** (`~C$2.10` ea). See [`bom/SOURCING.md`](bom/SOURCING.md).*

- **Standalone Sticks-Only Operation (No Dashboard Needed):**
  - Both joysticks run **100% standalone without the Side Console dashboard** via: **(1)** direct wired USB-C (`HeavySim Left Stick` `0x4855` / `HeavySim Right Stick` `0x4856`), **(2)** Bluetooth BLE wireless directly to PC (once `21700` batteries are added), or **(3)** `250 Hz` `ESP-NOW` via a single optional `C$10` `Seeed Studio XIAO ESP32-S3` USB dongle (`dongle_rx`), with **1-click re-pairing** to a dashboard later.
- **2-Rig Dashboard Optimization (`ESP32-S3-DevKitC-1` in `console_devkit_cradle_QTY1.step`):**
  - For 2 rigs (or budget builds), each Side Console needs **NO custom PCB**—**zip-tie mount** an off-the-shelf **`ESP32-S3-DevKitC-1`** (`N8R8` or `N16R8` — **avoid `N8R2`!**, `~C$12–C$15` ea = `~C$28` for 2 rigs) **through the cradle's `4× 5.0 × 2.4 mm` slots** (`console_devkit_cradle_QTY1.step`, `13.40 cm3`, `74.0 × 50.0 × 11.0 mm`, zero snap clips — fits all official & clone DevKitC-1 lengths) on the existing `62.0 × 42.0 mm` M3 standoffs at `Z = 12.0 mm`. This saves **`~C$65–C$100`** by keeping `main_controller` at 5 boards total, preserves **1:1 GPIO parity** (`THR` on `GPIO2`, `AUX` `POT2` on `GPIO5` `ADC1_CH4` off `GPIO3` JTAG strapping pin; **CRITICAL: tie unused `GPIO4` (`POT3`) to `GND`**; `v1.1` puts RGB LED on `GPIO38` vs. `v1.0` `GPIO48`), relies on the `PCF8574` breakout's on-board I2C pull-ups, and uses **zero firmware changes**—just **plug the internal hub USB-C cable into the DevKit's `USB` (OTG) port, NOT `UART`**.

- **Symmetric Side Console V3 & Folding 2-Piece 7" Clamshell Lid (`unit_console` + `console_display_7in`):**
  - **2-Piece Serviceable Lid & `VESA-75` Rear Pad:** Houses a **Waveshare `ESP32-S3-Touch-LCD-7`** (`800 × 480` `345-nit` capacitive IPS, `8 MB Flash / 8 MB PSRAM`) behind a `12 mm` sun-hood on dual **`40 × 36 mm` M5 friction hinges** with **`144°` hard rear hinge stops** (`58°` upright viewing tilt), `>= 7.0 mm` closed-lid glass clearance over all switches, and a removable rear `VESA-75` armor cover. Runs a Grounded-Earth cab UI with **3 Vehicle Mode Tabs** (**Excavator**, **Bulldozer**, **Wheel Loader**), live stick battery/air-gap pills, live cab lever bars (or auto-switching **Speed / Gear / RPM / Temp / Fuel** telemetry via `TEL`), and **12 huge virtual switches** (`Buttons 18..29`).
  - **3-Zone Tactile Control Deck (`22°` slope):**
    - *Left Lever Wing:* **`2×` permanent friction levers** (`THR` & `AUX` on `B10K` pots).
    - *Center Recessed `10 mm` Switch Tray:* **`OFF-ACC-ON` 3-pos rotary selector** w/ slim `27 × 13 mm` CAT wing-knob, **`19 mm` Illuminated Green `START`**, **`EC11` + slim `30 × 13.5 mm` CAT dial**, **`2×` `12 mm` flat-paddle toggles** (`Lights` ON-OFF & `Aux` (ON)-OFF-(ON)), and **`16 mm` Amber `QUICK` button**.
    - *Right Safety Wing:* **`40 mm` Mushroom E-Stop** and **Red Flip-Guard `MASTER`**.
  - **Universal Mounting (`0° / 25°` M4 + Desk-Edge Lip):** Fits **Desk Center** (silicone feet or bolt-on `240 mm` `console_desk_edge_lip` + under-desk M6 clamp), **Steering Wheel + 3rd 4040 Bracket** (`0°`/`25°` `60.1×60.1` & `75×75 mm` M4 or `VESA-75` lid mount), and **Gaming Chair Armrest** (`25°` rotated M4 pattern).
- **Modular 4-Port USB-C Bay & Single-Cable Rig:**
  - An internal **4-port USB-C 3.0 Hub** (`5V/3A`) feeds `main_controller`, routes 5V power up through the rear lid hinge notch to the 7" display, and populates the **`192.6 × 36.6 mm` modular rear cartridge** (**`L-CHG | PC-LINK | 5V-PWR | R-CHG`**) so one upstream `5V/3A` cable handles all **3 Windows USB HID controllers** (`HeavySim Left Stick`, `HeavySim Right Stick`, `HeavySim Side Console`), Serial telemetry, and dual stick charging.
- **Cordless Dual Engcon Grips & Flanged-Bearing Cam Gimbals (`unit_left`, `unit_right`):**
  - Real-scale **`158 mm` mirrored grips** (100% identical dimensions across Set 1 and Set 2—zero grip scaling) with `26°` thumb faceplates, **2× spring-return proportional thumb rollers** with bearings housed *inside* each wheel (`F683ZZ`), internal tactile switch backstop cradles (deepened collar overtravel), widened `0–18°` index trigger slot, 3 thumb buttons, a **pinky shift layer**, and **free `$0.00` built-in haptic readiness** (`4×` BOM/CPL-excluded `1.2 mm` `HAPTIC` pads `3V3 / GND / SDA / SCL` on `grip_control_pcb` + a `14.6 mm` OD / `10.6 mm` ID lower-palm cradle in `grip_left_back`/`grip_right_back` for one optional `10.0 × 3.4 mm` LRA/ERM coin motor via a `DRV2605L` `0x5A` breakout, `77.35 / 91.59 mm >= 50.0 mm` clear of magnets; note that Farming/Construction sims lack native DirectInput rumble and require an optional PC bridge or local center/Pinky Shift ticks, while a `Dayton TT25` chair bass-shaker handles full-rig shake).
  - **Flanged `F608-2RS` bearings**, removable shaft stubs + keyed cam hub couplers (`M8 × 35 mm`), swappable soft-center vs. linear PA12 Nylon cams, `625-2RS` followers, metal-insert spring anchors, raised `-X` tower arch (`Z = 87.5..91.5`) & shifted legs (`|Y| = 34..42`) clearing cam & arm across full `±20°`, and a `+Y` upper dry-clutch damper.
  - Contactless `14-bit` **`MT6701` SPI encoders** on every gimbal axis and thumb roller (`1.20 mm` nominal air gap, `>= 15 mm` non-ferrous keepout) backed by quick-slide protected **`21700` `5000 mAh`** battery holsters (`2×` per set—Console needs no battery).
- **Pre-Order Hardened PCBs (`46 PASS, 0 WARN, 0 FAIL`) & Zero-Breadboard Verification:**
  - All 3 boards pass KiCad 10 ERC/DRC (`0` errors/warnings/unconnected) and **`46/46` automated hardware contract checks** (`--strict`)—featuring `main_controller` (`45` SMT parts) with `U_LVL` (`SN74LV1T34DBVR`, `C100024`, `SOT-23-5`, `rot=270.00`) translating `3.3 V GPIO48` -> `V_SW` `RGB_DIN_5V` -> `330 Ω R_RGB` -> `SK6812-B` (`C5380881`, `SMD5050-4P`, `Rotation = 0.00`, zero MSL-5 baking fee), `33 Ω R_SCK` (`C23140`) SPI damping at `GPIO12`, `22 kΩ R_GATE` (`C31850`, `4.5×` faster USB hot-unplug bleed, `τ = 222 ms`), `J_CONSOLE` hand-solder exclusion (`HAND-SOLDER` silkscreen), on-board `4.7 kΩ` I2C pull-ups (`R_SDA`/`R_SCL`), `TP_TX0`/`TP_RX0`/`TP_GND` UART0 recovery pads, `grip_control_pcb` (`17` SMT parts + `4×` unpopulated BOM/CPL-excluded `HAPTIC` pads), Pin-1 silkscreen polarity marks across all 13 JST headers, and verified `JLCPCB_ROTATION_OFFSETS` across all `67` CPL placements (`45 + 17 + 5`).
  - Firmware & Wokwi simulation harden `100 kHz` I2C (`NXP PCF8574T` Standard-mode rating), `1 MHz` SPI (`MT6701` over `220 mm` shaft harness), valid `0x000000UL` exact-`0°` sensor angle decoding + 5-frame transient glitch hold (only `0xFFFFFFUL` or sustained CRC faults fail), and `>= 4.35 V` software USB/charging detection for charge-only `5 V` bricks / `L-CHG` & `R-CHG`.
  - Virtually test everything before ordering using **`49,152 / 49,152` Wokwi chip frames** (`firmware/diagram.json`), **`28 / 28` native unit tests** + **`5 / 5` PlatformIO firmware builds**, **`4 / 4` SPICE power-path checks**, **`ALL 9 DFM & KINEMATIC FITMENT CHECKS PASSED`**, and **JLCPCB 3D PCBA preview inspection**.

---

## Hardware Renders

| Symmetric Side Console V3 (2-Piece Lid & Rear I/O Bay) | Left Controller Operator View |
| :---: | :---: |
| ![Side Console 7-inch Touchscreen Hub](cad/renders/side_console_detail.png) | ![Left Controller Operator View](cad/renders/left_controller_operator.png) |

| Legacy Rear Reference / Stick & Console Layout | Left Controller Rear Mount & Battery Holster |
| :---: | :---: |
| ![Side Console Rear USB-C & Charging Ports](cad/renders/side_console_rear_ports.png) | ![Left Controller Rear Mount & Battery Holster](cad/renders/left_controller_rear_desk.png) |

| Exploded 2-Axis Removable-Shaft Gimbal | 158 mm Engcon Split Grips & Dual Rollers |
| :---: | :---: |
| ![Gimbal Exploded](cad/renders/gimbal_exploded.png) | ![Engcon Grips](cad/renders/grip_engcon_detail.png) |

---

## Repository Layout

| Directory | Contents |
| :--- | :--- |
| [`cad/`](cad/) | Parametric `build123d` Python source (`cad/src/`), `42/42` single-solid `.STEP` & watertight `.STL` parts, 9-gate DFM & kinematic verifier (`verify_assembly_fit.py`), process- and material-grouped print/order folders (`cad/ORDER_AND_PRINT/` Folders 1–6, `0_START_HERE_ORDER_GUIDE.md`), slicer-verified multi-plate `.3mf` projects in `cad/PRINT_PLATES/` (`H3C` 11-plate + `U1` 3-plate), optional 5 mm metal `.DXF` & `75A` TPU comfort-pad exports, and renders |
| [`pcb/`](pcb/) | KiCad 10 schematics, routed 2-layer PCBs, `46/46` hardware contract verifier (`verify_hardware_contract.py --strict`), zero-error ERC/DRC reports, SVGs, and JLCPCB Gerbers + LCSC BOM + CPL (`main_controller` 45 SMT, `mt6701_sensor_pod` 5 SMT, `grip_control_pcb` 17 SMT + 4 `HAPTIC` pads = 67 placements) |
| [`firmware/`](firmware/) | 5-target PlatformIO ESP32-S3 firmware (`unit_left`, `unit_right`, `unit_console`, `console_display_7in`, optional `dongle_rx`), Wokwi console simulator (`diagram.json`, `wokwi.toml`, `49,152` verified frames), TinyUSB 3-interface composite HID, LVGL 7" cab UI, Web Configurator/OTA, and `28` native unit tests |
| [`bom/`](bom/) | Complete 1-Set & 2-Set itemized [`BOM.csv`](bom/BOM.csv), 1-SKU-per-row formula-driven workbook [`HeavySim_Cockpit_BOM.xlsx`](bom/HeavySim_Cockpit_BOM.xlsx) + generator [`generate_bom_xlsx.py`](bom/generate_bom_xlsx.py) (with purchase tracking), [`SOURCING.md`](bom/SOURCING.md), and dotted-line `scr-table` procurement tracker (`/s/table/heavysim`, base `heavysim-cockpit`) |
| [`docs/`](docs/) | [`ASSEMBLY_GUIDE.md`](docs/ASSEMBLY_GUIDE.md), [`WIRING_GUIDE.md`](docs/WIRING_GUIDE.md), [`SPEC_CONTRACT.md`](docs/SPEC_CONTRACT.md), and [`LESSONS_LEARNED.md`](docs/LESSONS_LEARNED.md) |

---

## Live BOM & Procurement (`scr-table` Dotted-Line Reference)

This repository keeps a loose **dotted-line boundary** between versioned engineering files and live purchasing state:

- **Git is the source of truth for design:** The private `scr-git` repo `heavy-sim-cockpit` (plus the GitHub mirror) tracks `cad/`, `cad/PRINT_PLATES/`, `pcb/`, `firmware/`, `docs/`, `bom/BOM.csv`, and the formula-driven workbook [`bom/HeavySim_Cockpit_BOM.xlsx`](bom/HeavySim_Cockpit_BOM.xlsx).
- **`scr-table` tracks live procurement:** Base `heavysim-cockpit` (`base_07a4283ba0fe503c`) stores purchasing state across three tables—`bom-parts` (`71` 1-SKU rows, `57` baseline), `orders` (batch orders & invoice attachments), and `build-scenarios` (`6` presets)—cross-linked with `household-inventory`. The dedicated procurement UI at `/s/table/heavysim` provides purchase checkboxes, actual cost tracking, supplier URL health checks, and invoice uploads.
- **Standalone & offline-safe:** Neither system hard-blocks the other if offline; cloning this repo alone remains completely usable via [`bom/HeavySim_Cockpit_BOM.xlsx`](bom/HeavySim_Cockpit_BOM.xlsx) and [`bom/BOM.csv`](bom/BOM.csv).

---

## Quick Start

1. **Run Pre-Order Verification & Fit Tests:**
   - Run `python pcb/scripts/verify_hardware_contract.py --strict` (`46 PASS, 0 WARN, 0 FAIL`), `python cad/verify_assembly_fit.py` (`ALL 9 DFM & KINEMATIC FITMENT CHECKS PASSED`), `cd firmware && pio test -e native` (`28 / 28` tests), `4 / 4` SPICE power-path checks, and try the interactive Wokwi console simulator (`firmware/diagram.json`, `49,152 / 49,152` chip frames).
   - Print `cad/ORDER_AND_PRINT/5_PRINT_AT_HOME_FIRST_FIT_TESTS/tolerance_test_block_QTY1.stl` and `grip_fit_test_left_QTY1.stl` at home in PETG/ASA to verify bearing bores and `158 mm` grip ergonomics.
2. **Order JLCPCB PCBA + Folder 1 `3201PA-F` SLS Core & Print Grips/Housings at Home:**
   - Every file in `cad/ORDER_AND_PRINT/` ends with `_QTY<N>` showing the exact quantity for **1 complete cockpit set** (double each number if ordering 2 sets).
   - Upload the Gerber ZIP + BOM + CPL from `pcb/*/jlcpcb/` (`main_controller`: Standard PCBA turnkey `Qty 5` `~C$175.80` incl. `ESP32-S3-WROOM-1-N8R8` + `C5380881` zero-bake LED, or Economic DIY minus `U1`; `grip_control_pcb`: Economic `Qty 5` `C$77.75` w/ 4 free `HAPTIC` pads; `mt6701_sensor_pod`: Economic `Qty 20` minus `U1` `~C$42` + `20× MT6701CT-STD` `~C$42`) together with **1 single 10-file drag-and-drop upload** from `cad/ORDER_AND_PRINT/1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/` (`203.70 cm3`/set `SLS(Nylon)` -> `3201PA-F Nylon` -> `Grayish Black`, Thread `No`, Box `With JLC3DP Logo`, Customs `Plastic Enclosure -HS Code 392690`—zero batch splitting and never `.zip`). Optionally add Folder 2 smooth knobs (`2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/`, `24.22 cm3`/set; select `Surface Finish: No` on `thumb_button_cap < 1 cm3` -> live Folder 1+2 checkout = `C$126.46/set` shipped) or print Folder 1+2 at home in `PA-CF`/`PETG-CF` to save `~C$220` across 2 sets.
   - Print Folder 3 rigid parts (`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/`, `22` `.step` files, `2007.14 cm3`/set total) at home: the 4 `158 mm` grip shells (`Grips_ASA_or_PETG-CF_4_Files/`, `219.80 cm3`/set w/ built-in lower-palm haptic cradle, saving `~C$85/set` vs. SLS) and 18 enclosures/covers/faceplates/cradle (`Housings_and_Console_Batch_1_of_2..2_of_2/`, `1787.34 cm3`/set, incl. `console_faceplate_left` `16.79 cm3` w/ `64.0 mm` `±45°` lever slots and optional `console_devkit_cradle_QTY1.step` `13.40 cm3` for 2-rig `ESP32-S3-DevKitC-1` dashboards) in **Matte ASA, PETG-CF, or PETG** (`>= 5` perimeters)—saving `~$250–400/set` (`console_housing_QTY1.step` `324 × 140 mm` fits flat on a `350 mm` bed; snap `gimbal_wireless_port_plug_QTY2.step` into each stick's rear `9.0 × 7.0 mm` slot for Day-1 wired use and skip `QTY2` battery holsters until upgrading to wireless). Optional `75A–85A` TPU comfort pads (`23.02 cm3`/set, clean on multi-tool/U1 printers) live in `cad/ORDER_AND_PRINT/4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/`, and optional `5.0 mm` metal cam/arm `.dxf` files (`*_5mm_QTY4.dxf`) live in `cad/ORDER_AND_PRINT/6_OPTIONAL_METAL_LASER_CUT_5MM_DXF/`. See [`cad/ORDER_AND_PRINT/0_START_HERE_ORDER_GUIDE.md`](cad/ORDER_AND_PRINT/0_START_HERE_ORDER_GUIDE.md) and [`docs/ASSEMBLY_GUIDE.md`](docs/ASSEMBLY_GUIDE.md).
3. **Build & Flash the 5 Firmware Targets:**
   ```bash
   cd firmware
   pio test -e native
   pio run -e unit_left -e unit_right -e unit_console -e console_display_7in -e dongle_rx
   # Flash each hardware unit via USB-C:
   pio run -e unit_left -t upload
   pio run -e unit_right -t upload
   pio run -e unit_console -t upload
   pio run -e console_display_7in -t upload
   ```
4. **Pair, Calibrate & Dig:** Zip-tie `ESP32-S3-DevKitC-1` (`N8R8`/`N16R8`) onto `console_devkit_cradle_QTY1.step` through its `4× 5.0 × 2.4 mm` slots (plugging hub USB-C into its **`USB` (OTG) port, NOT `UART`**; hold `BOOT` + tap `RST` if first flash isn't auto-detected; remember the Waveshare 7" also has both `USB` and `UART` ports) or hand-solder `J_CONSOLE` onto a spare `main_controller`. Wire the V3 deck per [`docs/WIRING_GUIDE.md`](docs/WIRING_GUIDE.md) (**CRITICAL: tie unused `GPIO4` (`POT3`) to `GND` so `AUX LEVER 2` (`Ry`) never floats/jitters!**), plug `PC-LINK` into a `5V/3A` USB-C port, enter Hub pairing on DevKitC-1 by **holding `START` while plugging in USB-C** (`Boot-Hold Setup` -> **Pair Wireless Link**) or typing `PAIR` in Serial CLI (`115200` baud), tap **`PAIR`** on the 7" touchscreen, pair Left and Right sticks, verify green `0.5–1.8 mm` air-gap health in `HeavySim-Setup` (clearing any **`!MAG`** alert), and select **Excavator**, **Bulldozer**, or **Wheel Loader** in Dirt Town.

---

## License

MIT — see [`LICENSE`](LICENSE).
