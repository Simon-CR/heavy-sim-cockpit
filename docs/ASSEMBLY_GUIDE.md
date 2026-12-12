# Step-by-Step Assembly, Verification & Ordering Guide (`heavy-sim-cockpit` v1.0)

Welcome to the build manual for `heavy-sim-cockpit`. Everything is organized so you can **virtually verify firmware, power safety, and mechanical fitment before spending a dollar**, print quick fit tests at home, order pre-populated PCBs and Tier 1 SLS PA12 Nylon mechanical parts together from JLCPCB, print Tier 2 Matte Black ASA/PETG enclosures at home to save hundreds of dollars, snap the stick electronics together with keyed cables, and start digging in **Dirt Town** (plus Farming Simulator or Construction Simulator).

---

## Plain-English Hardware Glossary (10-Line Quick Reference)

1. **`SLS` vs. `SLA` vs. `FDM`:** `SLS` (powder nylon sintered by laser—strong, isotropic, zero layer delamination for gimbal parts); `SLA` (liquid resin—silky smooth for decorative knobs only, brittle under load); `FDM` (home filament printer using `PETG`, `ASA`, `PA-CF`, or `TPU` for housings, grips, and pads).
2. **`Standard` vs. `Economic PCBA`:** JLCPCB's two SMT assembly tiers (`main_controller` uses **Standard** for full turnkey assembly; `grip_control_pcb` & `mt6701_sensor_pod` use **Economic Top-Side** to cut fees). On `mt6701_sensor_pod`, if JLCPCB shows `0` stock for `U1` (`MT6701CT-STD`), simply **uncheck `U1`** during upload, order the board with its 4 passives/connector, and hand-solder the `1.27 mm` `SOIC-8` chip yourself.
3. **`GPIO`:** A General-Purpose Input/Output pin on the ESP32-S3 microcontroller (numbered `GPIO1..GPIO48`) that reads a button, lever pot, or sensor.
4. **`I2C` / `SPI`:** Two digital wiring buses—`I2C` (`2` data wires `SDA/SCL` at `100 kHz`) reads the `PCF8574` button expander chips; `SPI` (`SCK/MISO/CS` at `1 MHz`, `SPI_MODE1`) reads the high-speed `MT6701` magnetic angle sensors.
5. **`B10K`:** A `10 kΩ` **linear-taper** rotary potentiometer (`B` = linear, `A` = audio/log—always buy `B10K` so lever travel maps 1:1 to throttle %).
6. **`EC11`:** The standard rotary encoder knob component with infinite detented clicks plus a built-in push switch (used for the `CAT RPM` dial).
7. **`NO` / `COM`:** Switch terminal labels—**`COM`** (Common) wires to `GND`, **`NO`** (Normally Open) wires to the `PCF8574` pin so pressing/flipping closes the circuit to `GND`.
8. **`HAPTIC` pads:** Four unpopulated `$0.00` solder pads (`3V3/GND/SDA/SCL`) on `grip_control_pcb` for a future `DRV2605L` + `10 mm` palm coin motor—**100% safe to ignore for Day 1**.
9. **`DevKitC-1 N8R8 / N16R8`:** Exact ESP32-S3 dev-board memory codes—`N8` = `8 MB` Flash, `R8` = `8 MB` Octal PSRAM (required!). **Avoid `N8R2` (`2 MB` Quad PSRAM)**, which crashes or fails to boot with the `qio_opi` PSRAM firmware build.
10. **`!MAG` on the 7" touchscreen:** Magnetic health alert meaning one or more `MT6701` sensors see a weak, too-strong, or missing magnet field—open `HeavySim-Setup` (`http://heavysim.local`) and inspect the `1.20 mm` sensor pod spacing (`0.5–1.8 mm` window).

---

## Phase 0: Pre-Order Verification & Simulation (Zero-Breadboard Path)

Before ordering PCBs or printing full housings, run through these virtual checks so you can buy hardware with 100% confidence:

### 0.1 Automated Contract, CAD, Power & Firmware Audits (`46/46` PCB + `9/9` CAD + `4/4` SPICE + `28` Firmware + Wokwi Chip Tests)
1. **Hardware-to-Firmware Audit (`46 PASS, 0 WARN, 0 FAIL`):**
   ```bash
   python pcb/scripts/verify_hardware_contract.py --strict
   ```
   Verifies across all 3 KiCad 10 boards (`main_controller`, `mt6701_sensor_pod`, `grip_control_pcb`) that every schematic matches its PCB layout (`0` ERC/DRC errors), every GPIO matches `firmware/include/cockpit_pins.h` (including `POT2` moved to `GPIO5` `ADC1_CH4` off `GPIO3`), `MT6701` Pin 2 (`MODE`) is pulled HIGH to `3.3 V` for 14-bit SPI, `33 Ω` `R_SCK` (`C23140`) bridges `GPIO12` to the 4-branch `SPI_SCK` star, `U_LVL` (`SN74LV1T34DBVR`, `C100024`) drives `R_RGB` -> `SK6812-B` (`C5380881`), `22 kΩ` `R_GATE` (`C31850`) provides fast `VBUS` bleed, on-board `4.7 kΩ` I2C pull-ups (`R_SDA`/`R_SCL`) are present on `main_controller`, `TP_TX0/TP_RX0/TP_GND` recovery pads are clear of the antenna keepout, `grip_control_pcb` preserves `17` SMT BOM/CPL parts while adding `4×` unpopulated BOM/CPL-excluded `1.2 mm` `HAPTIC` pads (`TP_H_3V3`, `TP_H_GND`, `TP_H_SDA`, `TP_H_SCL` at `2.54 mm` pitch), all `13` JST connectors have Pin-1 silkscreen marks, `J_CONSOLE` is properly excluded from JLCPCB SMT exports, and all `67` pick-and-place rotations (`45 + 17 + 5`) match JLCPCB's tape-and-reel zero angles.
2. **CAD 9-Gate DFM & Kinematic Fitment Audit (`ALL 9 DFM & KINEMATIC FITMENT CHECKS PASSED` — `42/42` Single-Solid STEPs, `42/42` Watertight STLs & `3/3` DXFs):**
   ```bash
   python cad/verify_assembly_fit.py
   ```
   Confirms zero solid collisions across Check 9's 81-point `±20°` gimbal+grip sweep (with `-X` tower arch raised `Z = 87.5..91.5 mm` and legs shifted to `|Y| = 34..42 mm` clearing cam & arm across `±20°`), `±35°` thumb rollers, `0–18°` widened trigger slot, deeper thumb-button collar overtravel, `±45°` `64.0 mm` console levers, rotating knobs, `1.20 mm` sensor air gaps, `>= 15.0 mm` ferrous keepout (`42.88 mm+`), `77.35 / 91.59 mm >= 50.0 mm` haptic cradle clearance from thumb-roller magnets, `9.0 × 7.0 mm` rear wireless upgrade port + snap-in plug clearance, `>= 7.0 mm` closed-lid glass clearance over all console controls, `>= 15.0 mm` swept-arc lid rim clearance across `0..144°`, `>= 8.0 mm` internal clearance (`12.87 mm`) from `75A` TPU mushroom nipple heads to `grip_control_pcb`, `42/42` single-solid `.step` files and watertight single-shell `.stl` files across the 6 material-grouped folders (`<= 10` files per folder/subfolder), and `3/3` 1:1 mm `.dxf` exports.
3. **SPICE Analog Power-Path Verification (`4 / 4` Checks):**
   ```bash
   python pcb/simulation/verify_power_sim.py
   ```
   Solves the coupled nonlinear `VBUS` / `SS34` / `AO3401A` / `22 kΩ R_GATE` / `AP2112K-3.3` load-sharing circuit from `pcb/simulation/power_load_sharing.cir` (see Section 0.3).
4. **Firmware Unit Tests, Wokwi Chip Harness & Full Builds (`28 / 28` Native Tests + `5 / 5` Firmware Targets):**
   ```bash
   cd firmware && pio test -e native
   ```
   Covers `28 / 28` native unit tests (including all `32` grip button combos, simultaneous physical + encoders + 12-touchscreen 32-bit map, and 4-unit concurrent full-load flood) and builds all `5 / 5` PlatformIO firmware environments (`unit_left`, `unit_right`, `unit_console`, `console_display_7in`, `dongle_rx`). You can also run the standalone C++ Wokwi virtual chip harness (`firmware/wokwi_chips/test_wokwi_chips.cpp`) against `mt6701.chip.c` and `pcf8574.chip.c`.

### 0.2 Interactive Wokwi Firmware Simulation (`49,152 / 49,152` Chip Frames — `firmware/diagram.json`)
You can test-drive the Side Console firmware on a virtual ESP32-S3 before ordering a single part (`49,152 / 49,152` Wokwi chip frames verified):
1. Build the console firmware:
   ```bash
   cd firmware && pio run -e unit_console
   ```
2. Open the `firmware/` folder in VS Code with the **Wokwi Simulator** extension (or run `wokwi-cli`), which loads `firmware/wokwi.toml` and `firmware/diagram.json`.
3. In the live simulator, drag the virtual throttle/aux lever pots (`GPIO2`, `GPIO5`), spin the virtual `CAT RPM` `EC11` rotary dial (`GPIO38`, `GPIO39`, `GPIO40`), tap the Config/OTA button (`GPIO21`), and watch the status RGB LED (`GPIO48`) and `115200` baud serial output (`STATUS`, `PAIR`, `TEL 14.2 1850 2 84 78`) respond in real time. *(Firmware hardens buses to `100 kHz` I2C for `PCF8574T`, `1 MHz` SPI for `MT6701` over the `220 mm` shaft harness, valid `0x000000UL` exact-`0°` sensor decoding with 5-frame glitch hold, and `>= 4.35 V` USB/charging detection.)*

### 0.3 SPICE / Falstad Analog Power-Path Check (`4 / 4` Checks — Plain-English Safety Trace)
Before ordering `main_controller`, its battery/USB power section is verified across **`4 / 4` SPICE power-path checks** (and can be modeled interactively in **Falstad CircuitJS** or **LTspice/ngspice** using `VBUS 5V` -> `SS34` Schottky + `AO3401A` P-MOSFET + `22 kΩ` `R_GATE` `C31850` -> `V_SYS` -> `SW_PWR` -> `AP2112K-3.3` + `100 kΩ / 100 kΩ` divider):
1. **Unplugged on Battery (`VBUS = 0 V`, `VBAT = 3.7 V`):** `22 kΩ` `R_GATE` pulls the `AO3401A` gate down to `0 V` (`4.5×` faster than `100 kΩ`, `τ = 222 ms` open-circuit), turning the MOSFET ON so battery power flows cleanly into the board with almost zero voltage drop.
2. **Plugged into USB-C (`VBUS = 5.0 V`):** `5 V` pushes the `AO3401A` gate high, snapping the MOSFET OFF so the `21700` cell is isolated from the system rail. The `MCP73831` charges the cell smoothly at `500 mA` (`2.0 kΩ` `R_PROG`) while `SS34` supplies system power directly from USB (and `>= 4.35 V` software detection keeps sticks awake on charge-only 5V bricks or `L-CHG`/`R-CHG`).
3. **Power Switch Flipped OFF (`SW_PWR`):** Disconnects the `3.3 V` regulator, the battery measurement resistor divider, `U_LVL` (`SN74LV1T34DBVR`), and the `SK6812-B` RGB LED (`D_RGB`, `C5380881`) simultaneously—dropping off-state battery drain to **`0 µA`**.

### 0.4 Optional Breadboard Dry-Run (Step 0)
Not required if you run the virtual checks above, but if you already have an `ESP32-S3-DevKitC-1`, two `B10K` pots, an `EC11` encoder, and a `PCF8574` breakout on hand and want to feel Dirt Town controls early: wire them to the `J_CONSOLE` pins in [WIRING_GUIDE.md](WIRING_GUIDE.md), flash `pio run -e unit_console -t upload`, and test Windows Game Controllers (`joy.cpl`) right on your bench.

---

## Phase 1: Home Fit & Tolerance Test Prints (Do This First!)

Before ordering SLS parts or committing a full spool of filament, print these two quick home FDM tests from `cad/ORDER_AND_PRINT/5_PRINT_AT_HOME_FIRST_FIT_TESTS/` (also in `cad/stl/`) in **PETG or ASA** (`0.20 mm` layer height, `4–5` perimeters):
1. **`tolerance_test_block_QTY1.stl`** (~20 min): Test-fit an `F608-2RS` bearing, `625-2RS` cam follower, `F683ZZ` micro-bearing, `6 × 2.5 mm` magnet, `M2.5` self-tap vs. clearance holes, and `M3`/`M4` heat-set inserts. Adjust your slicer's *XY Hole Compensation* (`±0.05 mm`) if bearings feel too tight or loose.
2. **`grip_fit_test_left_QTY1.stl`** (~45 min): A single-piece `158 mm` shell matching the `26°` Engcon/Caldaro thumb faceplate. Hold it in your left hand to verify palm-shelf comfort and thumb reach across both roller slots.
   - **Equal Dual-Set Dimensions:** If you are building two rigs (Set 1 + Set 2), **build both sets at 100% identical dimensions (zero grip scaling)**. Keeping every `158 mm` grip, `18 × 18 mm` sensor bay, and `36 × 26 mm` grip PCB pocket at exact 1:1 scale guarantees full part interchangeability across both sets.

---

## Phase 2: Combined JLCPCB Order (PCBA + Tier 1 SLS) & Tier 2 Home Printing

You can order all **3 pre-populated PCBs** and your **Tier 1 SLS Nylon mechanical parts** in one combined JLCPCB cart to save on shipping, while printing **Tier 2** enclosures on your home printer.

### 2.1 Ordering the 3 Pre-Populated PCBs (`pcb/<board>/jlcpcb/`)
Repeat these steps for each board (`main_controller`, `mt6701_sensor_pod`, `grip_control_pcb`):
1. Upload **`<board>_gerbers.zip`** on JLCPCB's PCB order page (2 layers, `1.6 mm` thickness, standard FR4).
2. Enable **PCB Assembly** -> choose the matching assembly tier & quantity:
   - **`main_controller` (`45` SMT parts):** **Default: Standard PCBA Turnkey** — order **`5` assembled (`~C$175.80` / `~$127 USD`)** incl. `ESP32-S3-WROOM-1-N8R8` (`C2913201`) + `U_LVL` (`SN74LV1T34DBVR`, `C100024`) + `33 Ω R_SCK` (`C23140`) + `22 kΩ R_GATE` (`C31850`) + zero-bake `SK6812-B` (`C5380881`), which covers **all 4 sticks across 2 rigs + 1 spare** when each dashboard uses an off-the-shelf `ESP32-S3-DevKitC-1` (`~C$12–C$15` ea in `console_devkit_cradle_QTY1.step`, saving `~C$65–C$100`!). (`Qty 2` `~C$140` / `~$101 USD` for 1 rig; DIY Economic PCBA w/o `U1` is `~C$91.56` + `5×` loose `ESP32-S3-WROOM-1-N8R8` `~C$40` = `~C$131` net). `J_CONSOLE` (`C124375`) is excluded from JLCPCB SMT BOM/CPL (`HAND-SOLDER` silkscreen) so you only hand-solder it if mounting a spare `main_controller` in a Side Console.
   - **`grip_control_pcb` (`17` SMT parts + `4` free `HAPTIC` pads):** Choose **Economic -> Top Side** — **`Qty 5` = `C$77.75` (`~$56 USD`)** covering 4 grips across 2 rigs + 1 spare (`Qty 2` `~C$57` / `~$41 USD` for 1 rig). Includes `4×` unpopulated BOM/CPL-excluded `1.2 mm` SMD solder pads labeled `HAPTIC` (`3V3 / GND / SDA / SCL`) at `2.54 mm` pitch at `$0.00` extra PCBA cost.
   - **`mt6701_sensor_pod` (`5` SMT parts):** Choose **Economic -> Top Side** minus `U1` — **`Qty 20` = `~C$42` (`~$30 USD`; `Qty 5` was `C$29.82`)** + **`20× MT6701CT-STD`** (`~C$2.10` ea = `~C$42` via JLCPCB Global Sourcing, LCSC, or AliExpress when JLC local stock is `0–1`; `1.27 mm` pitch `SOIC-8` is easy to hand-solder if pre-order stock is unavailable). For 1 rig, order `Qty 10`.
3. Upload **`<board>_bom_jlcpcb.csv`** and **`<board>_cpl_jlcpcb.csv`**.
4. Review **Confirm Parts** (includes on-board `4.7 kΩ` `R_SDA`/`R_SCL`, `U_LVL` `SN74LV1T34DBVR` `C100024`, `33 Ω` `R_SCK` `C23140`, `22 kΩ` `R_GATE` `C31850`, and `SK6812-B` `C5380881` on `V_SW` on `main_controller`, `10 kΩ` Pin 2 `MODE` pull-up `R1` on `mt6701_sensor_pod`, `EVQP7C01P` `SW_CFG`, `1 µF` `C_EN`, and `GPIO16` Enc2 push).

> [!IMPORTANT]
> **JLCPCB 3D/2D PCBA Placement Preview Checklist (Check Before Paying):**
> Open the interactive 3D/2D viewer for every board (`JLCPCB_ROTATION_OFFSETS` already pre-corrects all `67` placements, and this 60-second visual check confirms nothing shifted):
> - **Pin-1 Dots on ICs:** `U1` (`ESP32-S3-WROOM-1`, antenna overhanging rear keepout), `U_CHG` (`MCP73831`), `U_LDO` (`AP2112K`), `U_ESD` (`USBLC6`), `U_LVL` (`SN74LV1T34DBVR`, `C100024`, `SOT-23-5`, `rot=270.00`), `U1` on sensor pod (`MT6701`), and `U1` on grip PCB (`PCF8574T`) all have Pin-1 dots aligned with Pad 1 on the silkscreen.
> - **Diodes & LEDs:** `D_RGB` (`SK6812-B`, `C5380881`, `Rotation = 0.00`, zero MSL-5 baking fee) Pin 3 corner chamfer matches the board notch; `D_USB` (`SS34`) cathode stripe faces `V_SYS`; `D_CHRG` & `D_PWR` cathode bars align with silkscreen markers.
> - **Rear Overhangs (`main_controller`):** `J_USB` (`USB-C` mouth), `SW_PWR` (slide knob), and `SW_CFG` (right-angle button plunger) all face outward past the `-25.0 mm` board edge.
> - **Outward JST Connector Mouths:** Every `JST-GH` (`J_ENC_X`, `J_ENC_Y`, `J_GRIP`, `J1`, `J_SHAFT`, `J_R1`, `J_R2`, `J_SW1..J_SW5`) and `J_BAT` (`JST-PH`) opening faces outward toward its board edge, with Pin 1 matching the `1:+3V3` or `1:+` silkscreen text.

### 2.2 Process- & Material-Grouped CAD Order Split (`cad/ORDER_AND_PRINT/0_START_HERE_ORDER_GUIDE.md`)
*Every file inside `cad/ORDER_AND_PRINT/` ends with `_QTY<N>` showing the exact quantity to print or order for **1 complete cockpit set** (double each number if ordering 2 sets).*

- **Folder 1 — Order from JLCPCB (`cad/ORDER_AND_PRINT/1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/`, `10` single-solid `.step` files / `32` pcs; `203.70 cm3` per set / `407.40 cm3` for 2 sets):**
  - **1 single drag-and-drop JLCPCB upload (`10` files = JLCPCB max per upload, zero batch splitting and never `.zip`):** Open Folder 1, press `Ctrl+A`, drag onto JLCPCB 3D Printing, and set each file's quantity from its `_QTY<N>` suffix (doubled for 2 sets):
    - **3D Technology:** `SLS(Nylon)` -> `3201PA-F Nylon` -> `Grayish Black`
    - **Thread:** `No` · **Package Box:** `With JLC3DP Logo` · **Product Desc (Customs):** `Plastic Enclosure -HS Code 392690`
  - Why `3201PA-F SLS` belongs here: Smooth isotropic cam tracks (`cam_soft_center_QTY4.step`, `cam_linear_nocenter_QTY4.step`), creep-free gimbal frames/yokes under spring load, exact `0.35 mm` roller pocket clearances (`thumb_roller_wheel_QTY4.step`), `index_trigger_QTY2.step`, and `console_lever_arm_QTY2.step`. (`MJF` costs ~+48% more for near-identical strength on these small parts, and `BJ Metal` / `WJP Resin` add heavy cost with zero benefit. Live JLCPCB checkout for Folder 1 SLS `~C$92/set` + Folder 2 SLA `~C$34/set` = `C$126.46/set` shipped; or print both at home in `PA-CF` / `PETG-CF` flat @ `100%` infill & `5` perimeters to save `~C$220` across 2 sets.)
- **Folder 2 — Optional Smooth Knobs (`cad/ORDER_AND_PRINT/2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/`, `4` `.step` files / `10` pcs; `24.22 cm3` per set):**
  - `thumb_button_cap_QTY6.step`, `console_lever_knob_QTY2.step`, `console_cat_dial_knob_QTY1.step` (`30 × 13.5 mm`), and `console_ignition_wing_knob_QTY1.step` (`27 × 13.0 mm`). Order in silky JLCPCB **SLA Resin** (`Imagine Black` / `9000R`, `~C$34/set`, select **`Surface Finish: No`** for `thumb_button_cap` since `< 1 cm3`) OR print at home at `0.12 mm` layer height. *(SLA Resin is strictly limited to zero-load knobs and caps—never use it for gimbals, cams, or brass-insert housings.)*
- **Folder 3 — Print at Home (`cad/ORDER_AND_PRINT/3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/`, `22` `.step` files in 3 subfolders `<= 10`/folder; `2007.14 cm3` per set total):**
  - **`Grips_ASA_or_PETG-CF_4_Files/` (`4` `.step` files, `219.80 cm3`/set):** All 4 `158 mm` Engcon split grip shells (`*_QTY1.step`) with `1.5 mm` recessed comfort-pad pockets, internal switch backstop cradles, widened trigger slot & deeper button collar overtravel, and an internal lower-palm `10.0 × 3.4 mm` haptic coin-motor retention cradle. Printing these at home in **Matte ASA or PETG-CF** (`>= 5` perimeters) saves **`~C$85/set`** vs. SLS Nylon and pairs directly with Folder 4 `75A TPU` comfort pads.
  - **`Housings_and_Console_Batch_1_of_2..2_of_2/` (`10 + 8` `.step` files, `1787.34 cm3`/set):** Print all housings (with `-X` tower arch raised `Z = 87.5..91.5 mm` and legs shifted to `|Y| = 34..42 mm`), dust covers, `324 × 140 mm` `console_housing_QTY1.step`, 2-piece clamshell lid, 3 modular faceplates (incl. `console_faceplate_left` w/ widened `64.0 mm` `±45°` lever slots), rear I/O plate, `240 mm` desk lip, rear port plugs, `QTY2` battery holsters, and optional **`console_devkit_cradle_QTY1.step`** (`13.40 cm3`, `74.0 × 50.0 × 11.0 mm` for `ESP32-S3-DevKitC-1` dashboards) at home in **Matte Black PETG or ASA** (`>= 5` perimeters, `25–35%` gyroid infill, never PLA)—saving **~$250–400 per cockpit** vs. commercial SLS!
  - **Bed Size Fitment Note (Voron 350 vs. Smaller Printers):** `console_housing_QTY1.step` (`324.0 × 140.0 × 94.6 mm`) drops **flat and straight onto a `350 mm` build plate** (such as a Voron 350). All other Folder 3 parts (`<= 240 mm` wide) print flat on `250–300 mm` beds (angling the `240 mm` `console_desk_edge_lip_QTY1.step` diagonally on `250 mm` beds). If your bed is smaller than `330 mm`, tilt `console_housing_QTY1.step` upward on an angle with supports—or upload only `console_housing_QTY1.step` to JLCPCB alongside Folder 1.
  - **Day-1 Wired-Only Trim:** Each joystick base includes a rear `9.0 × 7.0 mm` JST-PH wireless upgrade port with a snap-in `gimbal_wireless_port_plug_QTY2.step` (`Qty 2`). If running wired USB-C at first, snap the plugs in and skip `battery_holster_*_QTY2.step`, `battery_mount_4040_clip_QTY2.step`, and `usb_dongle_case_*_QTY1.step`; when building wireless with the Side Console Hub, print the native `QTY2` holsters/clips and omit `usb_dongle_case_*_QTY1.step`.
- **Folder 4 — Optional `75A–85A` TPU Ergonomic Comfort Pads (`cad/ORDER_AND_PRINT/4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/`, `4` `.stl` files + `TPU_PRINT_AND_INSTALL_NOTES.txt`, `23.02 cm3`/set):** Print `grip_tpu_palm_pad_left_QTY1.stl` / `right_QTY1.stl` and `grip_tpu_finger_pad_left_QTY1.stl` / `right_QTY1.stl` at home in soft `75A–85A` TPU (hidden inside face down with tree supports or a breakaway PETG/PLA support interface on multi-tool/U1 printers so the palm surface stays smooth). Or print contrasting rigid ASA accent inserts, or skip them and apply `0.15 mm` fuzzy skin to the rigid grip shells.
- **Folder 5 — Fast Home Fit Tests (`cad/ORDER_AND_PRINT/5_PRINT_AT_HOME_FIRST_FIT_TESTS/`, `2` `.stl` files, `155.56 cm3`):** `tolerance_test_block_QTY1.stl` and `grip_fit_test_left_QTY1.stl` (see Phase 1 above).
- **Folder 6 — Optional Future Metal Upgrade (`cad/ORDER_AND_PRINT/6_OPTIONAL_METAL_LASER_CUT_5MM_DXF/`):** Contains `cam_soft_center_5mm_QTY4.dxf`, `cam_linear_nocenter_5mm_QTY4.dxf`, `cam_arm_5mm_QTY4.dxf`, and `METAL_ORDER_NOTES.txt` (`5.0 mm` 304/316 Stainless Steel or 6061-T6 Aluminum; `cam_arm_5mm_QTY4.dxf` uses a `4.4 mm` M4 bolt + nyloc through-hole and `1× M5 × 1.0 mm` washer between arm and `625-2RS` bearing). Completely optional—`3201PA-F` SLS cams already run on steel ball bearings.

---

## Phase 3: Mechanical Assembly (Left & Right Sticks)

### 3.1 Standardized `+Y` Desk-Side Orientation & Heat-Set Inserts
Every gimbal keeps the **operator-facing side (`-Y`) smooth**: USB-C, power switch, config button, status LED, `40 mm` battery holster rail, and upper dry-clutch screw all sit on the **`+Y` desk/rear wall**.

Press brass inserts flush with a soldering iron (`~220–240 °C` PETG / `~260–280 °C` ASA or PA12):
- **Bottom of `gimbal_base_housing`:** **M4 × 6 mm** inserts in your chosen desk-mount pattern (`60.1 × 60.1`, `75 × 75`, or `90 × 90 mm`).
- **Floor standoffs & top corners:** **4× M3 × 4 mm** in the `62 × 42 mm` PCB standoffs + **4× M3 × 4 mm** in the top cover corner towers.
- **Rear `+Y` wall & spring bosses:** **2× M4 × 6 mm** on the `40 mm` battery rail (`Z = 32 mm`), **1× M4 × 6 mm** in the upper `+Y` dry-clutch boss (`X = +18, Z = 84 mm`), and **M4 × 6 mm** in the `-X` tower spring anchor, `-Y` `gimbal_outer_frame` spring anchor, and each `cam_arm` anchor hole.
- **Grip shell (`grip_*_front`):** **4× M3 × 4 mm** clamshell inserts + **2× M3 × 4 mm** bottom flange inserts (`1` in front, `1` in back). *(Do NOT put heat-set inserts into the small `2.2 mm` / `2.5 mm` pilot holes for `grip_control_pcb`, `mt6701_sensor_pod`, `thumb_roller_wheel`, or `gimbal_magnet_shaft_stub`—those take non-ferrous screws directly.)*
- **Battery holsters (`battery_holster_21700`, wireless builds):** **2× M3 × 4 mm** brass heat-set inserts per `battery_holster_21700` top ear (`4×` per cockpit set) to anchor `battery_holster_lid`.

### 3.2 Gimbal Bearings, Removable Shafts, Cams & `1.20 mm` Sensors
1. **Install `4× F608-2RS` Flanged Bearings:** Press `2×` into the `-X` and `+X` housing towers (flanges on outer faces) and `2×` into the `-Y` and `+Y` bores of `gimbal_outer_frame`.
2. **Drop In Frame & Yoke:** Lower `gimbal_outer_frame` (`73.0 mm`) straight down between the `76.0 mm` housing towers, then drop `gimbal_inner_yoke` (`57.0 mm`) into the `58.8 mm` frame opening.
3. **Install Removable `gimbal_magnet_shaft_stub` (`+X` & `+Y` Sensor Sides):**
   - Press a `6.0 × 2.5 mm` **diametrically ("radially magnetized") N52** disc magnet flush into each stub's `Ø6.08 × 2.6 mm` plastic cup. *(Verify diametric polarity: diametric discs snap edge-to-edge rather than flat face-to-face.)*
   - Slide each stub inward through the `+X` / `+Y` `F608-2RS` bearings so its D-key engages the frame/yoke bore, and secure from inside with a **non-ferrous `M3 × 10 mm` screw** (**Magnet Touch Test:** `304`/`18-8` stainless can still be slightly magnetic—only brass, nylon, or true non-magnetic `316` stainless allowed near `MT6701`!).
4. **Install `cam_hub_coupler` + Cam + `M8 × 35 mm` Bolt (`-X` & `-Y` Cam Sides):**
   - Pick **`cam_soft_center`** (gentle center detent) or **`cam_linear_nocenter`** (smooth linear throw).
   - Drop an `M8` nut into the inner hex pocket, slide the cam onto `cam_hub_coupler`'s D-sleeve, seat an **`M8 × 35 mm` hex bolt** flush in the coupler pocket, pass it through the `F608-2RS` bearing, and snug cleanly into the M8 nut.
5. **Install `cam_arm` & Springs (`>= 15 mm` Keepout):**
   - Bolt each `625-2RS` follower onto `cam_arm` (`M5 × 20 mm` bolt + **`M5 washer` + `M5 nyloc nut`**), pivot the arm on the `-X` tower / `-Y` frame lug (`M5 × 20 mm` bolt + **`M5 washer` + `M5 nyloc nut`**), and hook **`8 × 25 × 1.0 mm` extension springs** onto the `M4` steel anchor bolts. Check smooth rolling across `±20°` without binding or over-tightening the nyloc nuts.
6. **Mount `mt6701_sensor_pod` Boards (`+X` & `+Y` U-Arms):**
   - Fasten with **non-ferrous `M2.5 × 6 mm` brass, nylon, or true non-magnetic `316` stainless screws** (`1.20 mm` nominal air gap). Run a **Magnet Touch Test** on any "stainless" screws (`304`/`18-8` can still be magnetic!), and confirm no carbon steel screw or spring is within `15 mm`.
7. **Electronics, Dry-Clutch & Dust Cover:**
   - Mount `main_controller` on the 4 floor standoffs (`+Y` edge aligned with rear cutouts), plug `J_ENC_X` and `J_ENC_Y` (`120 mm` `JST-GH 5P`), thread an **`M4 × 10 mm` nylon-tipped** screw (or `M4` + PTFE pad) into the `+Y` upper dry-clutch boss if desired, and leave `gimbal_top_dust_cover` loose until the shaft cable is pulled in Section 3.3.

### 3.3 `158 mm` Engcon Grip, Wheel-Housed `F683ZZ` Rollers & Switch Cradles
1. **Assemble Both `thumb_roller_wheel` Drums (Internal Keyway Method):**
   - Both `F683ZZ` bearings live inside `thumb_roller_wheel` (there are no bearing pockets in the grip plastic).
   - Tilt one `F683ZZ` edge-on through the wheel's top **`8.3 × 3.4 mm` keyway slot**, drop it into the `9.2 mm` center chamber, and flip it flat into the bottom seat (`flange UP`).
   - Press the second `F683ZZ` into the top seat (`flange OUT`).
   - Press a `6.0 × 2.5 mm` **diametric N52 magnet** flush into the wheel's side cup, hook the torsion spring into the top collar slot, drop the wheel into the `17.4 mm` grip pocket (`0.35 mm` side clearance), and thread a cantilevered **non-ferrous `M3 × 22 mm` axle screw** from the spring side into the `2.5 mm` pilot hole.
2. **Seat Switches in Internal Backstop Cradles:**
   - Press `SW1..SW3` (`6×6 mm` thumb switches) and `SW5` (pinky shift) firmly into their solid-backed internal cradles, drop in `thumb_button_cap`s, and seat the `index_trigger` sub-mini microswitch (`SW4`) into its front cradle with the trigger pinned through its smooth `3.2 mm × 18 mm` bore by an **`M3 × 18–20 mm` bolt + `M3` nyloc nut** (or a `3 mm` dowel pin).
3. **Install `75A` TPU Comfort Pads (Before Bolting Grip Halves Shut):**
   - If you printed the optional `75A–85A` TPU comfort pads (`cad/ORDER_AND_PRINT/4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/`), seat each contoured pad into its matching `1.5 mm` deep grip pocket from the outside (`grip_tpu_palm_pad_*` on the back palm swell, `grip_tpu_finger_pad_*` on the front middle/ring finger wrap).
   - Pop each `4.4 mm` beveled mushroom retention nipple cleanly through its `3.2 mm` shell hole from the outside (`3×` on the back palm pad, `2×` on the front finger pad — use tweezers or a blunt pick inside the cavity to seat every nose cone flush with zero glue).
   - Tuck the `1.0 mm` thick side retention tabs into the `1.1 mm` parting-seam pockets along the edges of each grip half; closing the clamshell in the next step mechanically locks all tabs in place.
4. **Mount Grip Pods, PCB, Optional Haptics & Hollow Shaft Cable:**
   - Fasten `2× mt6701_sensor_pod` boards behind R1 and R2 with **non-ferrous `M2.5 × 6 mm` screws** and mount `grip_control_pcb` (`36 × 26 mm`) with `2×` non-ferrous `M2.5` screws.
   - Plug `J_R1`, `J_R2` (`70 mm` `JST-GH 5P`) and `J_SW1..J_SW5` (`100 mm` `JST-GH 2P`).
   - *(Optional `$0.00`-ready Grip Haptics)* If adding haptics, seat **one `10.0 × 3.4 mm` LRA/ERM coin motor** into the lower-palm cradle (`OD = 14.6 mm`, `ID = 10.6 mm`, depth `3.6 mm` at `XZ = (-2.5, 32.0)` / `(+2.5, 32.0)`, `77.35 / 91.59 mm >= 50.0 mm` from thumb-roller magnets), route its leads up the `3.5 mm` `+Z` wire notch, and solder a `DRV2605L` I2C (`0x5A`) breakout to `grip_control_pcb`'s `HAPTIC` pads (`3V3 / GND / SDA / SCL`). *(Note: Farming/Construction sims do not send native DirectInput rumble—an optional PC bridge is needed for telemetry shake, or out-of-the-box/v1.1 firmware can pulse center ticks & Pinky Shift; use ONE `10 mm` LRA per grip or bolt a `Dayton TT25` chair puck for full-rig shake.)*
   - Feed the **`220 mm` `JST-GH 8P` 30 AWG silicone cable** upward through the `10 mm` hollow bore of `gimbal_inner_yoke` (leaving a gentle U-loop in the base), plug into `J_SHAFT` and `J_GRIP`, fasten `gimbal_top_dust_cover` onto the 4 housing corners, bolt the grip onto the `24 mm` shaft flange (`2× M3`), and close the clamshell with `4× M3` screws (clamping the TPU pad seam tabs securely).

---

## Phase 4: Symmetric Side Console V3 Assembly & Battery Holsters

### 4.1 Press Heat-Set Inserts into Side Console V3 Parts
- **`console_housing` (`324 × 140 mm`):**
  - **Bottom Floor:** `16× M4 × 6 mm` inserts across the `0°` and `25°` patterns (`60.1 × 60.1` and `75 × 75 mm`, or just the pattern you plan to mount) + **`2× M4 × 6 mm`** at `(±80, -55 mm)` for `console_desk_edge_lip`.
  - **Inside Floor & Rear Bay:** `4× M3 × 4 mm` in the central `main_controller` standoffs (`X = 0, Y = 0`) + `4× M3 × 4 mm` flanking the `192.6 × 36.6 mm` rear I/O bay (`±103, Z = 13 & 35 mm`).
  - **Top Deck & Hinges:** `6× M3 × 4 mm` around the center tray perimeter + `4× M3 × 4 mm` in the Left Wing tabs + `4× M3 × 4 mm` in the Right Wing tabs + **`2× M5 × 8 mm` brass inserts** in the recessed hinge seats at `X = ±68 mm` (`7.0 mm` pilot holes).
- **2-Piece Clamshell Lid (`console_lid_housing` & `console_lid_back_cover`):**
  - `console_lid_housing`: `4× M3 × 4 mm` in the screen clamp bosses (`±100.5, ±52.0`) + `4× M3 × 4 mm` in the back-cover corner towers (`±82.0, ±60.5`).
  - `console_lid_back_cover`: `4× M4 × 6 mm` in the external `VESA-75` pad (`75 × 75 mm`).
- **Desk-Edge Lip (`console_desk_edge_lip`):**
  - `1× M6 × 10 mm` brass insert in the `8.0 mm` under-desk clamp bore (`0, -52.0 mm`).

### 4.2 Build the Serviceable 2-Piece Clamshell Lid & Mount Friction Hinges
1. **Seat the 7.0" Display (`Waveshare ESP32-S3-Touch-LCD-7`):**
   - Lay the display face-down into `console_lid_housing`'s `194.2 × 112.0 × 2.5 mm` underside glass recess (confirm the `156.0 × 88.0 mm` viewing window aligns cleanly).
   - Place **`2× console_7in_clamp_bar`** straps over the left and right edges and snug **`4× M3 × 10 mm` screws** gently until zero rattle—never over-tighten against glass!
2. **Route the Display `5V` USB-C Jumper & Close Back Cover:**
   - Plug a thin, flexible `15–20 cm` USB-C cable into the Waveshare **USB** port and feed it cleanly out through the bottom **`14.0 × 6.5 mm` hinge jumper notch (`X = 0`)**. *(Flash `console_display_7in` before closing, or leave the cable easy to unplug at the internal hub.)*
   - Fasten `console_lid_back_cover` (`VESA-75` pad facing outward) onto `console_lid_housing` with **`4× M3 × 8 mm` countersunk screws**.
3. **Install Dual `40 × 36 mm` Constant-Torque M5 Friction Hinges:**
   - Seat both `40 × 36 mm` friction hinges into the recessed pockets on `console_housing` (`X = ±68 mm`) and tighten their **`M5 × 10–12 mm` bolts** into the `M5` brass inserts.
   - Feed the short 7" display USB-C jumper down through the console's rear tray notch (`X = 0`, behind the center bay), align the lid knuckles onto the upper hinge leaves, and secure with **`M5 × 12–16 mm` bolts + M5 nyloc nuts**.
   - Test opening and closing: the lid stops solidly against the **`144°` hard rear hinge stops** (`58°` upright viewing angle) and closes smoothly over the center tray.

### 4.3 Populate the 3 Modular Faceplates & Verify `>= 7.0 mm` Lid Clearance
1. **Left Lever Wing (`console_faceplate_left`, `2×` Permanent Friction Levers):**
   - Bolt `2× 16 mm B10K` rotary pots onto the underside hanger brackets (`THR` at `X = -146`, `AUX` at `X = -120`).
   - Slip **`console_lever_arm`** (`3.2 mm` neck) through each widened **`4.0 × 64.0 mm` (`±45°`)** slot onto the `6 mm` D-shaft (`THR` / `AUX` engraving shifted to `Y_slp = -44.0`; adjust shaft nut tension for smooth hydraulic drag), and screw **`console_lever_knob`** (`22 mm` T-grip) onto each top tip with an `M3` screw.
2. **Center Recessed Switch Tray (`console_faceplate_center`, `6` Controls):**
   - Top row: **`OFF-ACC-ON` 3-pos rotary selector** (engage its `Ø3.2 mm` anti-rotation pin and press **`console_ignition_wing_knob`** onto the `6 mm` D-shaft), **`19 mm` Illuminated Green `START`**, and **`12 mm` flat-paddle `(ON)-OFF-(ON)` `3-WAY` toggle**.
   - Bottom row: **`12 mm` flat-paddle `ON-OFF` `LIGHTS` toggle**, **`EC11` rotary encoder** topped with **`console_cat_dial_knob`** (`30 × 13.5 mm`), and **`16 mm` Amber `QUICK` button**.
   - Close the lid gently to verify **`>= 7.0 mm` clearance** between the tallest `15 mm` flat-paddle toggles / `14 mm` CAT dial and the closed display glass.
3. **Right Safety Wing (`console_faceplate_right`):**
   - Mount the **`40 mm` Mushroom `E-STOP`** (`Ø22.2 mm`) in the lower hole and the **Red Flip-Guard `MASTER` toggle** (`Ø12.2 mm`) in the upper hole.

### 4.4 Wire `ESP32-S3-DevKitC-1` (or `J_CONSOLE`), Rear 4-Port USB-C Cartridge & 4-Port Hub
1. **Mount Controller (`ESP32-S3-DevKitC-1` Recommended for 2 Rigs, OR `main_controller` + `J_CONSOLE`):**
   - **Recommended 2-Rig / Budget Option (`ESP32-S3-DevKitC-1`):** Bolt `console_devkit_cradle_QTY1.step` (`74.0 × 50.0 × 11.0 mm`) onto the `62.0 × 42.0 mm` M3 floor standoffs (`Z = 12.0 mm`), **zip-tie mount** an off-the-shelf `ESP32-S3-DevKitC-1` (`N8R8` or `N16R8` — **avoid `N8R2`!**) **through the cradle's `4× 5.0 × 2.4 mm` slots** (zero snap clips — fits all official & clone DevKitC-1 lengths), and wire `PCF8574`, `B10K` pots, and `EC11` directly to its matching pin labels per [WIRING_GUIDE.md](WIRING_GUIDE.md). **CRITICAL:** **(a)** tie unused **`GPIO4` (`POT3`) to `GND`** so `AUX LEVER 2` (`Ry`) never floats/jitters; **(b)** verify your **`PCF8574` breakout has on-board I2C pull-up resistors**; **(c)** note `DevKitC-1 v1.1` puts its onboard RGB LED on `GPIO38` (`ENC1_A`, harmless for the encoder input) vs. `v1.0` on `GPIO48`; and **(d)** **plug the internal hub USB-C cable into the DevKit's `USB` (OTG) port, NOT `UART`!**
   - **Custom PCB Option:** If using a spare `main_controller`, hand-solder the `2 × 10` `2.54 mm` pin header (`C124375`) into `J_CONSOLE` and bolt it onto the same `Z = 12.0 mm` standoffs (`4× M3 × 6 mm`).
2. **Populate `console_rear_io_plate`:** Screw **4× panel-mount USB-C female bulkhead pigtails** (`28.0 mm` M3 pitch, `90°` angle bulkheads seated inside the `2.0 mm` recessed rear pocket) into **`L-CHG | PC-LINK | 5V-PWR | R-CHG`**, bolt the cartridge into the rear `192.6 × 36.6 mm` bay (`4× M3 × 8 mm`), and plug them + `DevKitC-1` (`USB` OTG port) / `main_controller` (`J_USB`) + Waveshare 7" jumper into the internal **compact 4-port USB-C 3.0 Hub** (`5V / 3A`, with **isolated diode-protected `5V-PWR` input** if using `5V-PWR`) per [WIRING_GUIDE.md](WIRING_GUIDE.md).
3. **Connect Controls & Button Down Faceplates:** Plug all leads (`THR`, `AUX`, `GPIO4`->`GND` tie-off, `CAT RPM` `EC11`, `PCF8574` `0x20` switch bank, and `19 mm` `START` `3.3V/5V` LED + `220 Ω` resistor), confirm no pinched wires across the hinge line, and fasten all 3 modular faceplates (`6× M3` center + `4× M3` left + `4× M3` right).

### 4.5 Assemble `2×` Battery Holsters & Choose Your Mounting Setup
- **Battery Holsters (`2×` Left & Right Sticks Only, or Plugged Wired-Only on Day 1):** For **Day-1 wired-only** use via `L-CHG`/`R-CHG`, simply snap `gimbal_wireless_port_plug` into each stick's rear `9.0 × 7.0 mm` pass-through slot (`X = -36.0, Z = 32.0 mm`)—no battery holster needed yet. When upgrading to wireless, pop the plug out via its bottom pry-notch, press **`2× M3 × 4 mm` brass heat-set inserts into each `battery_holster_21700`** (`4×`/set), assemble `2× battery_holster_21700` with protected `5000 mAh` cells (`<= 75.0 × 21.7 mm`) and `M3` lid screws, verify **Pin 1 = Red (`+`) / Pin 2 = Black (`-`)**, slide onto each stick's rear `40 mm` rail (or `battery_mount_4040_clip`), pass the pre-crimped `JST-PH` plug straight through the `9.0 × 7.0 mm` rear port without de-pinning, and plug into `J_BAT` with `SW_PWR` OFF. *(Zero batteries in Side Console.)*
- **3 Supported Side Console V3 Mounting Setups (`0° / 25°` M4 + Desk-Edge Lip + `VESA-75`):**
  1. **Desk Center:** Stick `4×` silicone rubber feet into the `260 × 104 mm` bottom recesses, OR bolt **`console_desk_edge_lip`** underneath (`2× M4 × 10 mm`) and tighten an **`M6` thumb screw** against the underside of your desk so the console locks solidly against heavy lever pulls.
  2. **Steering Wheel + 3rd 4040 Extrusion Bracket:** Bolt straight (`0°`) or angled (`25°`) using the `60.1 × 60.1 mm` or `75 × 75 mm` `M4` bottom patterns—or mount the detachable display lid directly via its rear `VESA-75` pad.
  3. **Gaming Chair Armrest:** Use the **`25°` rotated `M4` bottom pattern** to bolt the console at an ergonomic inward angle onto your chair armrest mount plate.

---

## Phase 5: Flashing, 1-Touch Pairing & Calibration

### 5.1 Flash All 4 Firmware Targets via PlatformIO (`firmware/`)
Connect each module individually via USB-C and upload *(note: if first-time flashing via a DevKitC-1's **`USB` (OTG)** port isn't detected automatically, **hold `BOOT` + tap `RST`**; remember the **Waveshare 7" screen ALSO has both a `USB` and a `UART` port**)*:
- **Left Stick:** `pio run -e unit_left -t upload`
- **Right Stick:** `pio run -e unit_right -t upload`
- **Side Console Hub (`ESP32-S3-DevKitC-1` `USB` OTG port or `main_controller`):** `pio run -e unit_console -t upload`
- **7.0" Touch Cab Monitor (`Waveshare 7"`):** `pio run -e console_display_7in -t upload`
- *(Sticks-Only without Side Console: both sticks work standalone via direct USB-C `0x4855`/`0x4856`, PC Bluetooth BLE w/ 21700 cells, or `250 Hz` ESP-NOW with a single `C$10` `Seeed XIAO ESP32-S3` flashed with `pio run -e dongle_rx -t upload`—with 1-click re-pairing to a dashboard later.)*

### 5.2 Wireless Pairing (Multi-Cockpit Safe for Set 1 + Set 2)
1. Power on **only Set 1** (keep Set 2 turned OFF).
2. Put **`unit_console` Hub** into 60-second pairing mode:
   - On `main_controller`: hold `SW_CFG` (`GPIO21`) for **`2.5 seconds`**.
   - On **`ESP32-S3-DevKitC-1`** *(has NO `SW_CFG` button)*: **hold `START` while plugging in USB-C** (`Boot-Hold Setup` -> connect to `HeavySim-Setup` -> click **Pair Wireless Link**), OR open its Serial Monitor at `115200` baud and type `PAIR` (or optionally wire a momentary `GPIO21–GND` button).
3. On the **7" Touchscreen**, tap the top-right **`PAIR`** button (`PAIR...` turns terracotta and locks to the Hub within 1 second—top link badge turns green `LINK`).
4. Hold `SW_CFG` (`GPIO21`) for **`2.5 seconds`** on **Left Stick**, then on **Right Stick**. Live `L:xx%` and `R:xx%` battery pills appear on the 7" display.
5. Repeat Steps 1–4 for **Set 2** with Set 1 powered down. Each Console Hub locks to its 4 exact unit MACs in flash NVS so both rigs run side-by-side with zero interference.

### 5.3 Wi-Fi Web Configurator & `1.20 mm` Air-Gap Verification
1. Tap `SW_CFG` (`GPIO21`) briefly on `unit_left`, `unit_right`, or `main_controller` Console—or on a `DevKitC-1` dashboard **hold the Console `START` button while plugging in USB-C**—to start **`HeavySim-Setup`**, then open **`http://heavysim.local`**.
2. Check **Magnetic Air-Gap Health** on all 8 stick/roller `MT6701` sensors *(if the 7" touchscreen shows **`!MAG`** in the top status pill, one or more sensors have a weak, too-strong, or missing magnetic field—inspect `1.20 mm` pod spacing below)*:
   - **Optimal (Green):** `0.5–1.8 mm` (`1.20 mm` nominal).
   - **Field Weak (`> 1.8 mm`):** Loosen the two non-ferrous `M2.5` pod screws and seat the pod `0.3–0.5 mm` closer (or check magnet flushness).
   - **Field Strong (`< 0.5 mm`):** Slip a `0.3–0.5 mm` plastic/paper shim under the pod.
3. Click **1. Capture Center** with sticks/rollers centered (or Console levers at midpoint) -> **2. Record Full Range** and sweep all axes to physical stops -> **3. Save**.
4. On `unit_console`, configure **Side Console Pulse-on-Toggle** (`50 ms` default): keep latching toggles (`Switch 1` Master, `Switch 4` Lights, `Switch 8` Ign) checked so flipping them sends crisp taps in Dirt Town, and uncheck momentary pushbuttons (`Switch 2` Start, `Switch 5/6` 3-Way Aux, `Switch 7` Quick) if hold actions are preferred.

---

## Phase 6: Dirt Town 3-Machine Setup, Virtual Switchboard & Telemetry

### 6.1 How the 7" Mode Tabs & Dirt Town Native Mapping Work
- **Instant Multi-Machine Feel:** Tapping **EXCAVATOR**, **BULLDOZER**, or **WHEEL LOADER** at the top of the 7" touchscreen broadcasts a wireless mode switch to both sticks in `< 50 ms`, applying machine-specific deadzones and S-curves without touching your calibration bounds.
- **12 Machine-Specific Virtual Switches (`Buttons 18..29`):** Simultaneously, the 3×4 grid on the 7" screen relabels all 12 oversized touch switches for that vehicle.
- **Binding in Dirt Town:** Dirt Town saves separate bindings per machine category and detects all 3 Windows HID devices (`HeavySim Left Stick`, `HeavySim Right Stick`, `HeavySim Side Console`). Select an action in Dirt Town and move the stick, roller, lever, `CAT RPM` dial, physical switch (`B1..B8`), or 7" touchscreen button (`B18..B29`) to assign it.

### 6.2 Recommended 3-Machine Control Layout

| Control | Excavator (ISO + Engcon — Primary) | Bulldozer (6-Way PAT Blade + Ripper) | Wheel Loader (Volvo CDC / CAT Steer) |
| :--- | :--- | :--- | :--- |
| **Left Stick X / Y** *(Curve)* | Swing L/R & Stick In/Out *(3% DZ / 25% S-curve)* | Differential Track Steer & Drive *(4% DZ / 10% linear)* | Articulated Steer *(3% DZ / 45% S-curve)* & Drive *(4% DZ / 15%)* |
| **Left Rollers R1 / R2** | **R1:** Tiltrotator Tilt · **R2:** Thumb/Grapple *(3% / 35%)* | Ripper Raise/Lower · Winch *(3% DZ / 20%)* | Auxiliary Hydraulics / Grapple *(3% DZ / 25%)* |
| **Right Stick X / Y** *(Curve)* | Bucket Curl/Dump & Boom Up/Down *(3% DZ / 25%)* | Blade Tilt L/R & Blade Lift/Lower *(2% DZ / 30%)* | Bucket Tilt/Dump & Boom Lift/Lower *(3% DZ / 25%)* |
| **Right Rollers R1 / R2** | **R1:** Tiltrotator 360° Rotate · **R2:** Offset Boom *(3% / 35%)* | **R1:** 6-Way Blade Angle · **R2:** Pitch *(3% / 20%)* | 3rd Function / Fork Side Shift *(3% DZ / 25%)* |
| **Grip Buttons (`B1–B4`, +Shift `B5–B8`)** | Horn, Coupler Hold, Boost, Auto-Idle, Camera | Blade Float, Horn, Shake, Camera | Return-to-Dig, Kickdown, Diff-Lock Hold, Camera |
| **Console Levers (`THR` / `AUX`)** | Hand Throttle / Travel Crawl Speed | Hand Throttle / Ripper Depth | Hand Throttle / Aux Flow |
| **Center `CAT RPM` Dial (`B12–B14`)** | Engine RPM / Travel Speed Range Step +/- & Reset | Blade Sensitivity / Gear Step +/- & Mode | Transmission Gear / Throttle Trim +/- & Hold |
| **Physical Deck (`B1–B8`)** | Master (`B1`), Start (`B2`), E-Stop (`B3`), Lights (`B4`), 3-Way Aux (`B5/B6`), Quick Coupler (`B7`), Ign (`B8`) | Master (`B1`), Start (`B2`), E-Stop (`B3`), Lights (`B4`), Ripper/Blade (`B5/B6`), Auto-Grade (`B7`), Ign (`B8`) | Master (`B1`), Start (`B2`), E-Stop (`B3`), Lights (`B4`), Diff/Ride (`B5/B6`), Quick (`B7`), Ign (`B8`) |
| **7" Touchscreen 12-Switch Grid (`B18–B29`)** | Work Lights, Beacon, Wiper, Hyd Lock, Auto Idle, Power Boost, Swing Brake, Travel Hi/Lo, Quick Coupler, Hammer/Aux, Horn, Cam/View | Work Lights, Beacon, Wiper, Blade Float, Blade Shake, Blade Pitch, Ripper Engage, Auto Grade, Winch Free, Decel/Kick, Horn, Cam/View | Work Lights, Beacon, Wiper, Ride Control, Diff Lock, 4WD/AWD, Return to Dig, Boom Float, Quick Coupler, Kickdown, Horn, Cam/View |

### 6.3 Live Game Telemetry Bridge (`TEL` via SimHub / Serial)
Whenever Dirt Town mods, Farming Simulator, or a **SimHub / PC telemetry script** sends simple newline-terminated ASCII frames over the Console Hub's USB-CDC Serial port (`115200` baud):
```text
TEL 14.2 1850 2 84 78
```
*(Format: `TEL <speed_kmh> <rpm> <gear> <temp_c> [fuel_pct]` where gear accepts `R`, `N`, or `1..12`)* — the 7" monitor's left sidebar flips automatically from Cab Levers to live **Speed (`km/h`), Gear, RPM bar, Coolant Temp (`°C`), and Fuel (%)** gauges, reverting back to Cab Levers 5 seconds after telemetry stops.

### 6.4 Roadmap Note (`v1.1` Future Pedals)
Dual travel/track & brake pedals (`unit_pedals`, connecting via `ESP-NOW` or directly into `POT3`) are planned as a drop-in **v1.1** add-on—compatible with both existing Set 1 and Set 2 rigs without hardware changes to the sticks or Side Console.
