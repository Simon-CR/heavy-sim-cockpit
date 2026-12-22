# Hardware & Firmware Interface Contract (`heavy-sim-cockpit` v1.0)

This document is the Single Source of Truth across CAD (`cad/`), KiCad 10 PCBs (`pcb/`), ESP32-S3 firmware (`firmware/`), and BOM (`bom/`). All subsystems MUST match these exact dimensions, coordinates, pinouts, connectors, and protocol definitions.

---

## 1. System Overview & Units

The cockpit is built around **4 primary hardware modules** (2 cordless desk/rig-mounted joysticks + 1 wired USB-C Symmetric Side Console V3 Hub + 1 integrated 7.0" capacitive touchscreen cab monitor), plus **1 optional standalone USB-C receiver dongle**:

1. **Left Excavator Stick (`unit_left`, Unit ID 1):** Cordless 2-axis cam-and-follower gimbal (Swing Left/Right, Stick In/Out in ISO) + real-scale `158 mm` mirrored left Engcon MIG2/SVAB L8-style grip with 2 spring-return proportional thumb rollers (Tiltrotator Tilt, Hydraulic Thumb/Grapple), 3 thumb buttons, 1 index trigger, and 1 pinky shift layer. Powered by a rear-mounted protected `21700` `5000 mAh` cell (or charged/played over USB-C via the Side Console rear `L-CHG` port).
2. **Right Excavator Stick (`unit_right`, Unit ID 2):** Cordless 2-axis cam-and-follower gimbal (Bucket Curl/Dump, Boom Up/Down in ISO) + real-scale `158 mm` mirrored right Engcon/SVAB grip with 2 spring-return proportional thumb rollers (Tiltrotator 360° Rotate, Boom Offset/Aux), 3 thumb buttons, 1 index trigger, and 1 pinky shift layer. Powered by a rear-mounted protected `21700` `5000 mAh` cell (or charged/played over USB-C via the Side Console rear `R-CHG` port).
3. **Symmetric Side Console V3 Hub (`unit_console`, Unit ID 3):** `324.0 × 140.0 mm` `22°` sloped enclosure housing either a `main_controller` board (running `CFG_TUD_HID_MULTI = 3`, `PID = 0x4854`) OR—for 2-rig / budget builds—an off-the-shelf **`ESP32-S3-DevKitC-1`** (`N8R8` or `N16R8` — avoid `N8R2`, `~C$12–C$15` ea) **zip-tie mounted through the `4× 5.0 × 2.4 mm` slots** of `console_devkit_cradle_QTY1.step` (zero snap clips — fits all official & clone DevKitC-1 lengths) on the same `62.0 × 42.0 mm` M3 standoffs at `Z = 12.0 mm` (**1:1 GPIO parity**, zero firmware changes; **CRITICAL: tie unused `GPIO4` `POT3` to `GND`, verify `PCF8574` breakout I2C pull-ups, and plug internal hub USB-C into the DevKit's `USB` OTG port, NOT `UART`**), alongside an internal **4-port USB-C 3.0 Hub** (`5V / 3A`, diode-isolated external `5V-PWR` input if using `5V-PWR`) and a modular rear 4-port USB-C cartridge (`L-CHG | PC-LINK | 5V-PWR | R-CHG`). Reads all physical console controls across 3 zones (`2×` permanent left friction levers `THR`/`AUX`, `6` center recessed tray controls including `OFF-ACC-ON` rotary selector, `19 mm` Green `START` `3.3V/5V` LED + `220 Ω`, `EC11` `CAT RPM` dial, `2×` `12 mm` flat-paddle toggles, `16 mm` Amber `QUICK`, plus right-wing `40 mm` Mushroom E-Stop and Red Flip-Guard `MASTER`), receives `250 Hz` `ESP-NOW` packets from both sticks and the 7" display, exposes **3 independent TinyUSB HID interfaces** (`HeavySim Left Stick`, `HeavySim Right Stick`, `HeavySim Side Console`) to the PC over `PC-LINK`, routes `5V` charging/wired links to `L-CHG` and `R-CHG`, and provides a USB-CDC Serial CLI (`115200` baud) for pairing and live game telemetry (`TEL`). USB-C powered only (no battery).
4. **7.0" Touchscreen Cab Monitor (`console_display_7in`, Unit ID 4):** Commercial **Waveshare `ESP32-S3-Touch-LCD-7`** (`800 × 480` capacitive RGB IPS, `345 nits`, `8 MB Flash / 8 MB PSRAM` + GT911 touch, LVGL `8.3.11` + LovyanGFX; `16 MB Flash` is only on the dimmer `235-nit` `7B` variant) seated inside a serviceable 2-piece forward-folding clamshell lid (`console_lid_housing` + `console_lid_back_cover`) with `12 mm` sun-hood, `144°` hard rear hinge stops (`58°` upright monitor tilt), and rear `VESA-75` mount. Powered internally by Port 2 of the console USB-C hub through the rear hinge jumper notch; communicates wirelessly with `unit_console` over `ESP-NOW`. Displays 3 Vehicle Mode Tabs (**Excavator**, **Bulldozer**, **Wheel Loader**), Left/Right stick battery & magnetic air-gap pills, link badge, 1-touch `PAIR`, live lever bars / stick curve info (or auto-switching **Game Telemetry** gauges), and **12 large virtual cab switches** (mapped to Side Console Windows Buttons `18..29`, bits `17..28`).
5. **Standalone Sticks-Only & Optional PC Receiver Dongle (`dongle_rx`):** Both `unit_left` and `unit_right` operate **100% standalone without any dashboard** via (a) direct wired USB-C (`HeavySim Left Stick` `PID = 0x4855` / `HeavySim Right Stick` `PID = 0x4856`), (b) direct PC Bluetooth BLE (once `21700` batteries are installed), or (c) `250 Hz` `ESP-NOW` through a single optional `~C$10` (`~$7.50 USD`) `Seeed Studio XIAO ESP32-S3` or `Waveshare ESP32-S3-Zero` USB dongle (`dongle_rx` in a 2-piece snap shell, exposing the same 3 TinyUSB HID interfaces `PID = 0x4854`, `300 ms` watchdog, and Serial CLI, with 1-click re-pairing to a Side Console dashboard later).

---

## 2. Mechanical & Fabrication Contract

### 2.1 Standardized World Orientation & Equal Dual-Set Scale
- **World Axes (every CAD module):**
  - `-Y` = Operator (wrist / palm heel / thumb faceplate / Side Console front edge)
  - `+Y` = Desk / Monitor / Rear (`main_controller` rear cutouts, gimbal `40 mm` battery rail, gimbal upper dry-clutch boss, Side Console modular rear USB-C bay + upper louvers + clamshell hinge line)
  - `+Z` = Up
- **Identical Dual-Set Dimensions:** Set 1 and Set 2 (co-op/multiplayer rigs) are built at **100% identical dimensions (zero grip scaling)** so every bearing bore, `18 × 18 mm` sensor pod pocket, `36 × 26 mm` grip PCB bay, and `158 mm` Engcon grip is completely interchangeable across sets.

### 2.2 Fabrication Split (`42/42` Single-Solid STEPs & Watertight STLs: 6 Process- & Material-Grouped Folders)
All `42` exported `.STEP`/`.STL` parts satisfy **JLCPCB SLS Nylon** design rules (`wall >= 1.5 mm`, `>= 2.0 mm` structural, zero trapped hollow voids), verify as **single monolithic solids** (`solids == 1`) so JLCPCB never flags `"Assembly detected"`, and pass all `9/9` automated DFM & kinematic fitment checks in `cad/verify_assembly_fit.py` (`cad/ORDER_AND_PRINT/0_START_HERE_ORDER_GUIDE.md`, every folder/subfolder capped at `<= 10` files for JLCPCB drag-and-drop upload, and every printable/orderable filename ending with `_QTY<N>` for **1 complete cockpit set** — double each number for 2 sets):

- **Folder 1 — JLCPCB `3201PA-F` SLS Nylon Mechanical Core (`cad/ORDER_AND_PRINT/1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/` — `10` direct `.step` files in 1 single upload, `203.70 cm3` per set / `407.40 cm3` for 2 sets):**
  - Exact JLCPCB settings: `SLS(Nylon)` -> `3201PA-F Nylon` -> `Grayish Black`, `Thread: No`, `Package Box: With JLC3DP Logo`, `Product Desc: Plastic Enclosure -HS Code 392690` (`~C$92/set`, or `C$126.46/set` shipped combined with Folder 2 SLA; `MJF` adds ~+48% cost for near-identical strength here, while `BJ Metal` and `WJP Resin` are skipped; alternatively print flat at home in `PA-CF` / `PETG-CF` @ `100%` infill & `5` walls, saving `~C$220` across 2 sets).
  - `gimbal_inner_yoke_QTY2.step` (`×2`, `36.62 cm3`), `gimbal_outer_frame_QTY2.step` (`×2`, `110.32 cm3`)
  - `gimbal_magnet_shaft_stub_QTY4.step` (`×4`, `3.23 cm3` — removable `7.94 mm` journal + keyed D-shaft + axial M3 retention + `Ø6.08 × 2.6 mm` magnet cup)
  - `cam_hub_coupler_QTY4.step` (`×4`, `6.32 cm3` — keyed PA12 sleeve coupling `M8 × 35 mm` flush bolt head + cam against `F608-2RS`)
  - `cam_arm_QTY4.step` (`×4`, `13.20 cm3`), `cam_soft_center_QTY4.step` (`×4`, `8.17 cm3`), `cam_linear_nocenter_QTY4.step` (`×4`, `7.36 cm3`)
  - `thumb_roller_wheel_QTY4.step` (`×4`, `8.81 cm3` — `18 mm` OD knurled wheel with internal `F683ZZ` assembly chamber & top keyway)
  - `index_trigger_QTY2.step` (`×2`, `2.62 cm3`), `console_lever_arm_QTY2.step` (`×2`, `7.04 cm3`)
- **Folder 2 — Smooth Knobs & Button Caps (`cad/ORDER_AND_PRINT/2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/` — `4` `.step` files, `24.22 cm3` per set):**
  - Optional JLCPCB **SLA Resin** (`Imagine Black` / `9000R`, `~C$34/set`; select **`Surface Finish: No`** for `thumb_button_cap` since `< 1 cm3`; strictly limited to zero-load knobs—never gimbals, cams, or brass-insert housings) or print at home `@ 0.12 mm`:
  - `thumb_button_cap_QTY6.step` (`×6`, `1.86 cm3`), `console_lever_knob_QTY2.step` (`×2`, `10.63 cm3` — `22 mm` wide ergonomic T-grip), `console_cat_dial_knob_QTY1.step` (`×1`, `8.93 cm3` — slim `30.0 × 30.0 × 13.5 mm` knurled CAT Range/RPM dial, 6 mm D-shaft), `console_ignition_wing_knob_QTY1.step` (`×1`, `2.80 cm3` — slim `27.0 × 15.0 × 13.0 mm` flat CAT wing-pointer, 6 mm D-shaft).
- **Folder 3 — Home FDM Rigid Grips & Enclosures (`cad/ORDER_AND_PRINT/3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/`, `22` `.step` files across 3 subfolders `<= 10`/folder, `2007.14 cm3` per set total):**
  - **`Grips_ASA_or_PETG-CF_4_Files/` (`4` `.step` files, `219.80 cm3` per set):** `grip_left_front_QTY1.step` (`43.21 cm3`), `grip_left_back_QTY1.step` (`66.69 cm3`), `grip_right_front_QTY1.step` (`43.21 cm3`), `grip_right_back_QTY1.step` (`66.69 cm3` — `158 mm` matte industrial Engcon/Caldaro split shells with `1.5 mm` recessed comfort-pad pockets, seam-clamp tab slots, `3.2 mm` pull-through holes, internal switch backstop cradles, widened trigger slot & deeper button collar overtravel, and an internal lower-palm `14.6 mm` OD / `10.6 mm` ID coin-motor haptic cradle). Printing at home in Matte ASA or PETG-CF saves `~C$85/set` vs. SLS and pairs with Folder 4 `75A TPU` pads.
  - **`Housings_and_Console_Batch_1_of_2..2_of_2/` (`10 + 8` `.step` files, `1787.34 cm3` per set):**
    - `gimbal_base_housing_QTY2.step` (`×2`, `564.60 cm3` total / `282.30 cm3` each), `gimbal_top_dust_cover_QTY2.step` (`×2`, `98.65 cm3`), `gimbal_wireless_port_plug_QTY2.step` (`×2`, `0.92 cm3`)
    - `console_housing_QTY1.step` (`×1`, `476.20 cm3`, `324.0 × 140.0 × 94.6 mm`), `console_rear_io_plate_QTY1.step` (`×1`, `36.55 cm3`)
    - `console_faceplate_center_QTY1.step` (`×1`, `42.20 cm3`), `console_faceplate_left_QTY1.step` (`×1`, `16.79 cm3`), `console_faceplate_right_QTY1.step` (`×1`, `12.08 cm3`)
    - `console_lid_housing_QTY1.step` (`×1`, `99.33 cm3`), `console_lid_back_cover_QTY1.step` (`×1`, `122.06 cm3`), `console_7in_clamp_bar_QTY2.step` (`×2`, `17.58 cm3`)
    - `console_desk_edge_lip_QTY1.step` (`×1`, `137.37 cm3`, `240.0 × 38.3 × 54.0 mm`), `console_devkit_cradle_QTY1.step` (`×1`, `13.40 cm3`, `74.0 × 50.0 × 11.0 mm` — bolts onto the `62.0 × 42.0 mm` M3 `console_housing` standoffs at `Z = 12.0 mm`; optional for 2-rig / budget `ESP32-S3-DevKitC-1` dashboard builds)
    - `battery_holster_21700_QTY2.step` (`×2`, `82.50 cm3`), `battery_holster_lid_QTY2.step` (`×2`, `7.04 cm3`), `battery_mount_4040_clip_QTY2.step` (`×2`, `56.05 cm3`) — *Note: `0_START_HERE_ORDER_GUIDE.md` natively specifies `QTY2` holsters/clips (for `unit_left` and `unit_right`; wired Side Console uses no battery); for **Day-1 wired-only** use, skip holsters/dongle and snap `gimbal_wireless_port_plug_QTY2.step` (`×2`) into the rear joystick ports; for wireless builds with Side Console Hub, omit `usb_dongle_case_top_QTY1.step` (`1.92 cm3`) / `usb_dongle_case_bottom_QTY1.step` (`2.11 cm3`).*
  - **Home FDM vs. Commercial SLS Trade-Off:** Printing Folder 3 at home in **Matte Black ASA, PETG-CF, or PETG** (`>= 5` perimeters, `25–35%` gyroid infill, never PLA) saves **~$250–400 per set** (`~C$345–C$550`) on enclosures (`1787.34 cm3`) plus **~C$85 per set** on grip shells (`219.80 cm3`). On a **`350 mm` bed** (e.g., Voron 350), `console_housing_QTY1.step` (`324.0 × 140.0 mm`) drops flat and straight onto the build plate; all remaining Folder 3 parts (`<= 240 mm`) fit flat on `250–300 mm` beds (angling `console_desk_edge_lip_QTY1.step` diagonally on `250 mm` beds). Printers smaller than `330 mm` square require tilting `console_housing_QTY1.step` upward at an angle with supports or ordering that single enclosure via SLS.
- **Folder 4 — Home Soft `75A–85A` TPU Ergonomic Comfort Pads (`cad/ORDER_AND_PRINT/4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/`, `4` `.stl` files + `TPU_PRINT_AND_INSTALL_NOTES.txt`, `23.02 cm3`/set):**
  - `grip_tpu_palm_pad_left_QTY1.stl` & `grip_tpu_palm_pad_right_QTY1.stl` (`×1` each, `8.01 cm3` each, `50.0 × 25.6 × 59.6 mm` — `Z = 32.2..91.8 mm`, `1.9 mm` thick sitting `+0.4 mm` proud, `4×` seam-clamped tabs at `Z = 44 / 78 mm`, `3×` pull-through mushroom nipples at `(2.0, 42.0)`, `(9.0, 72.0)`, `(4.0, 85.0)`).
  - `grip_tpu_finger_pad_left_QTY1.stl` & `grip_tpu_finger_pad_right_QTY1.stl` (`×1` each, `3.50 cm3` each, `43.1 × 25.0 × 28.6 mm` — `Z = 54.2..82.8 mm`, `1.9 mm` thick sitting `+0.4 mm` proud, `2×` seam-clamped tabs at `Z = 68.5 mm`, `2×` pull-through mushroom nipples at `(6.0, 61.0)`, `(9.0, 76.0)`).
  - Preserves `>= 2.0 mm` rigid wall behind every pocket (`>= 1.5 mm` SLS DFM) and `12.87 mm+` (`>= 8.0 mm`) clearance from internal mushroom heads to `grip_control_pcb`; prints cleanly with a breakaway PETG/PLA support interface on multi-tool/U1 printers.
- **Folder 5 — Home FDM Fast Test Prints (`cad/ORDER_AND_PRINT/5_PRINT_AT_HOME_FIRST_FIT_TESTS/`, `2` STLs, `155.56 cm3` — print at home first before ordering SLS!):**
  - `tolerance_test_block_QTY1.stl` (`×1`, `48.96 cm3` — verify `F608-2RS`, `625-2RS`, `F683ZZ`, `6 × 2.5 mm` magnet cup, M2.5/M3/M4 inserts & pilots)
  - `grip_fit_test_left_QTY1.stl` (`×1`, `106.59 cm3` — 45-minute single-piece `158 mm` ergonomic outer comfort shell to verify reach & palm shelf)
- **Folder 6 — Optional 5.0 mm Metal Laser-Cut `.DXF` Upgrades (`cad/ORDER_AND_PRINT/6_OPTIONAL_METAL_LASER_CUT_5MM_DXF/`, `3` `.dxf` files + `METAL_ORDER_NOTES.txt`):**
  - `cam_soft_center_5mm_QTY4.dxf` & `cam_linear_nocenter_5mm_QTY4.dxf` (1:1 mm direct drop-in profiles for `5.0 mm` 304/316 Stainless Steel or 6061-T6 Aluminum, Qty 4/set).
  - `cam_arm_5mm_QTY4.dxf` (`58.0 × 13.0 mm`, `5.3 mm` M5 pivot/follower bores, `4.4 mm` M4 bolt+nyloc through-hole at `X = 46.0 mm` replacing brass insert; requires `1× M5 × 1.0 mm` flat washer between arm and `625-2RS` bearing).

### 2.3 Symmetric Side Console V3 Mechanical Contract (`324 × 140 mm`, `22°` Slope, 2-Piece Clamshell)
- **Enclosure (`console_housing`):** Symmetric `324.0 × 140.0 mm` footprint, `3.0 mm` walls, `4.0 mm` floor, `22°` sloped top deck (`-Y` operator front edge `Z = 38.0 mm`, `+Y` desk rear edge `Z = 94.56 mm`, midpoint `66.28 mm`), ramped front wrist lip leading into the center tray, and chamfered outer front wrist bevel.
- **3-Zone Top Deck (`56 mm` Left Wing + `212 mm` Recessed Center Bay + `56 mm` Right Wing):**
  1. **Left Lever Wing (`console_faceplate_left`, `50.0 × 132.0 × 2.0 mm`, centered at `X = -134.0 mm`, `4× M3` corner screws):**
     - `2×` permanent friction lever slots widened to **`4.0 × 64.0 mm`** for full **`±45°` lever throw** at `X = -146.0 mm` (**`THR`**, Hand Throttle) and `X = -120.0 mm` (**`AUX`**, Aux Lever 1), `26.0 mm` pitch, centered at `Y_slp = -4.0 mm` along the slope, with shifted **`THR` / `AUX` top-surface engraving at `Y_slp = -44.0 mm`**.
     - Underside `16 mm B10K` rotary potentiometer hanger brackets (`24.0 mm` shaft center below top surface, clearing the center bay underside), fitted with `console_lever_arm` (`3.2 mm` neck, `6 mm` D-shaft) + `22.0 mm` `console_lever_knob` (`4.0 mm` inter-knob gap). Printed upside-down flat on the bed with zero supports.
  2. **Center Recessed Switch Tray (`console_faceplate_center`, `195.0 × 113.0 × 2.0 mm`, tray surface recessed `10.0 mm` inside `12.0 mm` housing pocket centered at `Y_slp = -2.0 mm`, `6× M3` screws at `(±90, ±50)` and `(0, ±50)` mm local):**

     | Control | Local `(X, Y)` mm | Panel Cutout | Physical Hardware & Knob |
     | :--- | :---: | :--- | :--- |
     | **`IGN`** (Top-Left) | `(-58.0, +24.0)` | `Ø9.2 mm` + `Ø3.2 mm` anti-rotation pin at `(-58.0, +34.5)` | `OFF-ACC-ON` 3-pos rotary selector + slim `console_ignition_wing_knob` (`27.0 × 15.0 × 13.0 mm`) |
     | **`START`** (Top-Center) | `(0.0, +24.0)` | `Ø19.2 mm` | `19 mm` Illuminated Green momentary pushbutton (`7.0 mm` cap height) |
     | **`3-WAY`** (Top-Right) | `(+58.0, +24.0)` | `Ø12.2 mm` | `12 mm` flat-paddle `(ON)-OFF-(ON)` momentary center-off toggle (`15.0 mm` paddle height) |
     | **`LIGHTS`** (Bottom-Left) | `(-58.0, -14.0)` | `Ø12.2 mm` | `12 mm` flat-paddle `ON-OFF` latching toggle (`15.0 mm` paddle height) |
     | **`CAT RPM`** (Bottom-Center) | `(0.0, -14.0)` | `Ø7.2 mm` | `EC11` rotary encoder w/ push + slim `console_cat_dial_knob` (`30.0 × 30.0 × 13.5 mm`, `14.0 mm` installed) |
     | **`QUICK`** (Bottom-Right) | `(+58.0, -14.0)` | `Ø16.2 mm` | `16 mm` Amber Quick Coupler momentary pushbutton (`7.0 mm` cap height) |

  3. **Right Safety Wing (`console_faceplate_right`, `50.0 × 132.0 × 2.0 mm`, centered at `X = +134.0 mm`, `4× M3` corner screws):**
     - **`E-STOP` (`X_local = 0.0, Y_local = -18.0 mm`):** `Ø22.2 mm` cutout for `40 mm` Mushroom E-Stop button.
     - **`MASTER` (`X_local = 0.0, Y_local = +32.0 mm`):** `Ø12.2 mm` cutout for Red Flip-Guard Master Toggle.
- **2-Piece Serviceable Clamshell Lid, Hinges & Closed Clearances:**
  - **`console_lid_housing` (`212.0 × 132.0 × 32.0 mm` body; `136.0 mm` total Y w/ rear hinge knuckles):**
    - `20.0 mm` rear shroud cavity clearing the full `18.3 mm` Waveshare `ESP32-S3-Touch-LCD-7` module with `1.7 mm` internal Z margin; `194.2 × 112.0 × 2.5 mm` underside glass recess; `1.5 mm` front bezel (`156.0 × 88.0 mm` viewing window); `10.5 mm` open front sun-hood (`12.0 mm` total skirt depth).
    - Display secured internally by **`2× console_7in_clamp_bar`** (`118.0 × 14.0 × 7.0 mm` stepped straps) using `4× M3 × 10 mm` screws into `4× M3` bosses at `(±100.5, ±52.0 mm)`.
    - Bottom `+Y` edge includes a `14.0 × 6.5 mm` `5V` USB-C power jumper notch at `X = 0` matching the housing's `16.0 × 14.0 mm` tray rear routing notch.
  - **`console_lid_back_cover` (`212.0 × 132.0 × 3.0 mm` armor plate + `92 × 92 mm` `8.0 mm` thick `VESA-75` pad):**
    - Fastens to `console_lid_housing` with `4× M3` countersunk corner screws at `(±82.0, ±60.5 mm)`.
    - Integrates `4×` `VESA-75` (`75.0 × 75.0 mm`) `M4 × 6 mm` insert bosses (`1.5 mm` solid web behind `6.5 mm` pilot) flanked by `6×` vertical cooling louvers (`4.0 × 44.0 mm` at `X = ±58, ±68, ±78 mm`).
  - **Dual `40 × 36 mm` Constant-Torque M5 Friction Hinges & `144°` Hard Rear Hinge Stops:**
    - Hinges mount at `X = ±68.0 mm` into `2.5 mm` recessed seats on `console_housing` (`2× M5` brass heat-set inserts) and bolt through `M5` clearance bores on `console_lid_housing` knuckles.
    - Integrated hard mechanical stop pads inside the rear hinge cove halt opening cleanly at **`144°`** (setting a `58°` upright monitor angle toward the operator).
  - **Closed-Lid Glass & Swept-Arc Clearance (Verified by CAD Check 8):**
    - Tray floor (`-10.0 mm`) to closed glass (`+12.0 mm`) provides a **`22.0 mm` closed cavity**, guaranteeing **`>= 7.0 mm` static closed-lid glass clearance** above every tray control (`15.0 mm` flat-paddle toggles = `7.0 mm` gap, `14.0 mm` CAT dial = `8.0 mm`, `13.0 mm` ignition wing-knob = `9.0 mm`, `7.0 mm` buttons = `15.0 mm`) and **`>= 15.0 mm` swept-arc front skirt clearance** across the entire `0..144°` swing.
- **Modular Rear 4-Port USB-C Bay & Internal PCB (`+Y = +70.0 mm` wall):**
  - Standardized blank rear I/O bay opening: **`192.6 × 36.6 mm`** centered at `(X = 0.0, Z = 24.0 mm)` with `4× M3` insert bosses at `(±103.0, Z = 13.0 & 35.0 mm)`, plus `3×` upper cooling louvers (`24.0 × 5.0 mm` at `X = -42.0, 0.0, +42.0 mm`, `Z = 62.0 mm`).
  - **`console_rear_io_plate` (`216.0 × 42.0 × 5.0 mm`):** Bolt-in cartridge holding **4 symmetrical female USB-C bulkheads** (`13.0 × 7.5 mm` openings with `28.0 mm` horizontal M3 flange pitch at `Z = 18.0 mm`; `37.0 × 8.3 mm` 90° bulkheads seated inside a `185.0 × 28.0 mm` inner pocket leaving a `2.0 mm` local plate wall) labeled **`L-CHG`** (`X = -72.0 mm`), **`PC-LINK`** (`X = -24.0 mm`), **`5V-PWR`** (`X = +24.0 mm`), and **`R-CHG`** (`X = +72.0 mm`).
  - `main_controller` sits centrally on `Z = 12.0 mm` floor standoffs at `(X = 0.0, Y = 0.0 mm)` (`62.0 × 42.0 mm` M3 pattern)—or `console_devkit_cradle_QTY1.step` (`74.0 × 50.0 × 11.0 mm`) bolts onto those exact same `Z = 12.0 mm` standoffs to hold an off-the-shelf `ESP32-S3-DevKitC-1` with zero PCB changes—leaving `>= 39 mm` to the rear bay for USB-C pigtails, `>= 40 mm` to left wing `B10K` pots, `>= 10 mm` to center switches, and zero overlap with all 16 bottom M4 mount bosses.
- **Bolt-On Desk-Edge Anti-Slide Lip & Clamp (`console_desk_edge_lip`, `240.0 × 38.3 × 54.0 mm`):**
  - Bolts under the `-Y` front edge of `console_housing` (`2× M4` at `(±80.0, -55.0 mm)`), wrapping the front lower edge (`6.0 mm` apron) with an integrated `96.0 mm` wide under-desk clamp block (`M6` brass insert + thumb screw at `(0.0, -52.0 mm)`).

### 2.4 Universal Commercial Metal Mount Patterns (`0° / 25°`, Desk, 4040, Chair Armrest)
Bottom baseplates accept **M4 × 6 mm brass heat-set inserts** (`5.6 mm` pilot hole, `6.5 mm` depth):
- **Gimbal Base Housings (`130.0 × 130.0 × 4.0 mm` baseplate):** `60.1 × 60.1 mm` (Thrustmaster/Virpil/Monstertech/Predator/Hikig/J-PEIN), `75.0 × 75.0 mm` (VESA 75), and `90.0 × 90.0 mm` (wide universal).
- **Side Console V3 (`324.0 × 140.0 mm` footprint):** **`16×` M4 bottom inserts** covering `60.1 × 60.1 mm` and `75.0 × 75.0 mm` at both **`0°` and `25°` rotation** + `2× M4` inserts at `(±80.0, -55.0 mm)` for `console_desk_edge_lip` + `4×` silicone rubber foot recesses (`260.0 × 104.0 mm` pitch, `Ø16.0 × 1.5 mm` deep). Supports **Desk Center** (feet or `console_desk_edge_lip` clamp), **Steering Wheel + 3rd 4040 Bracket** (`0°` or `25°` M4 bolts / optional `VESA-75` lid mount), and **Gaming Chair Armrest** (`25°` ergonomic toe-in M4 bolts).

### 2.5 Gimbal, Removable Shafts, Bearings & Engcon Grip Contract
- **Gimbal Housing & Kinematics:**
  - `120.0 × 120.0 × 96.0 mm` housing (`3.0 mm` wall) on `130.0 × 130.0 mm` baseplate; **`74.0 mm` gimbal pivot height**; `±20°` X/Y throw; `main_controller` centered at `Y = +32.0 mm` (`12.0 mm` standoffs). The `-X` cam-side tower arch is raised to `Z = 87.5..91.5 mm` with tower legs shifted outward to `|Y| = 34.0..42.0 mm`, clearing `cam_soft_center` / `cam_linear_nocenter` and `cam_arm` across the full `±20°` sweep.
  - **Rear Wireless Upgrade Cable Port (`+Y` Wall):** `9.0 × 7.0 mm` (`r = 1.5 mm`) pass-through slot centered at `(X = -36.0, Y = +60.0, Z = 32.0 mm)`, clearing `-X/+Y` corner tower (`7.0 mm`), left `M4` battery boss (`7.0 mm`), `52 mm` holster backplate (`5.5 mm`), and `main_controller` PCB envelope (`> 12 mm`). Passes a pre-crimped `5.9 × 4.5 mm` `JST-PH 2P` plug without de-pinning, and ships sealed on Day 1 by `gimbal_wireless_port_plug` (`12.6 × 10.6 × 5.8 mm`, `0.20 mm`/side press-fit + `4.0 × 1.5 × 0.8 mm` bottom pry-notch).
  - Drop-in `gimbal_outer_frame` (`73.0 mm` outer X inside `76.0 mm` housing towers; `58.8 mm` inner Y) + `gimbal_inner_yoke` (`57.0 mm` outer Y; `14.0 mm` OD / `10.0 mm` ID hollow column; `24.0 mm` OD grip mount flange at `Z = 118.0..122.0 mm` with `2× M3` bolts at `±8.5 mm` clearing the raised `gimbal_top_dust_cover` `Ø55.0 mm` gaiter aperture).
  - **Removable Shaft & Cam Hardware:** `+X` and `+Y` sensor sides use `gimbal_magnet_shaft_stub` (`7.94 mm` journal + keyed D-shaft + axial non-ferrous `M3` retention screw + `Ø6.08 × 2.6 mm` magnet cup). `-X` and `-Y` cam sides use `cam_hub_coupler` (`21.0 mm` flange, `18.3 mm` keyed D-sleeve, `13.2 mm` flush hex pocket) + `M8 × 35 mm` hex bolt + M8 nut clamping `cam_soft_center` or `cam_linear_nocenter` against the `F608-2RS` inner race.
  - **Dry-Clutch Friction Damper:** Upper `+Y` housing wall boss at `(X = +18.0, Y = +60.0, Z = 84.0 mm)` holds an `M4` insert + nylon-tipped screw / PTFE pad bearing on the `+Y` rim of `gimbal_outer_frame`.
- **Bearings, Springs & Throw:**
  - **Main Gimbal Pivots (`4×` per gimbal, `8×` total):** `F608-2RS` flanged ball bearing (`8.0 × 22.0 × 7.0 mm`, flange `25.0 × 1.5 mm`; bore `22.12 mm`, flange recess `25.3 × 1.6 mm`).
  - **Cam Follower Rollers (`2×` per gimbal, `4×` total):** `625-2RS` ball bearing (`5.0 × 16.0 × 5.0 mm`, bore `16.12 mm`) on `M5 × 20 mm` shoulder/socket bolt (`cam_arm` pivot & follower).
  - **Return Springs (`4×` per gimbal, `8×` total):** `8.0 mm OD × 25.0 mm free L × 1.0 mm wire` steel extension springs anchored on `M4` metal bolts threaded into brass inserts (never bare plastic hooks).
- **Real-Scale `158 mm` Engcon / Caldaro Split Grips (`grip_left_*`, `grip_right_*`):**
  - `158.0 mm` tall, `26°` tilted `56.0 mm` thumb faceplate, `60.0 mm` lower palm/wrist shelf, `4× M3` clamshell screws.
  - **Wheel-Housed `F683ZZ` Thumb Rollers (`4×` rollers / `8×` bearings per set):** `F683ZZ` (`3.0 × 7.0 × 3.0 mm`, flange `8.1 × 0.8 mm`). Both `F683ZZ` bearings sit *inside* `thumb_roller_wheel` (`18.0 mm` OD, `10.0 mm` knurled drum, `16.7 mm` total axial width inside `17.4 mm` pocket = `0.35 mm` clearance/side), inserted via an internal assembly chamber + `8.3 × 3.4 mm` top keyway and mounted on a cantilevered **non-ferrous `M3 × 22 mm`** axle screw (`±35°` torsion spring return).
  - **Internal Tactile Switch Backstop Cradles & Trigger Clearance:** `SW1..SW3` (`6×6 mm` thumb buttons w/ `thumb_button_cap`) and `SW5` (pinky shift on `+Y` lower waist) seat in enclosed `6.4 × 6.4 mm` solid-backed internal cradles with deepened button collar overtravel clearance; `SW4` (`index_trigger` sub-mini microswitch) seats in a `12.4 × 14.0 × 15.0 mm` front cradle behind a widened trigger slot clearing `0–18°` squeeze travel.
  - **Free Built-In Grip Haptic Readiness (`$0.00` Extra Fabrication Cost):**
    - `grip_left_back` and `grip_right_back` mold an internal lower-palm retention cradle (`OD = 14.6 mm`, `ID = 10.6 mm`, depth `3.6 mm`, `3.5 mm` `+Z` wire-exit notch, centered at `XZ = (-2.5, 32.0)` / `(+2.5, 32.0)`) sized for an optional **`10.0 × 3.4 mm` LRA/ERM coin motor** driven by a **`DRV2605L` I2C (`0x5A`) breakout** (`77.35 / 91.59 mm >= 50.0 mm` clear of thumb-roller magnets, `0` internal collisions).
    - **Candid Hardware & Sim Reality Note:** Farming Simulator and Construction Simulator do not send native DirectInput force-feedback rumble (an optional PC telemetry bridge is required for game-driven shake; out-of-the-box firmware or future v1.1 can pulse local center-detent ticks and Pinky Shift confirmation). Fit **ONE `10 mm` LRA per grip** (fixed `0x5A` address + auto-resonance tracking), or bolt a `Dayton TT25` chair bass-shaker puck under your seat for flight/heavy sim shake.

### 2.6 Non-Ferrous Magnetic Sensor Zones (`MT6701`)
- **Magnet:** `6.0 mm OD × 2.5 mm thick` **diametrically magnetized N52** disc magnet (`Ø6.08 × 2.6 mm` press-fit pocket inside non-magnetic plastic shaft/roller cup).
- **Air Gap:** `1.20 mm` nominal gap from magnet outer face to `MT6701CT-STD` IC top (`2.95 mm` from magnet face to PCB `F.Cu` = `1.75 mm` SOP-8 height + `1.20 mm` air gap; acceptable operating window `0.5–1.8 mm`).
- **Clearance Rule:** Carbon steel bolts, nuts, and springs MUST stay **`>= 15.0 mm`** away from every magnet and `MT6701` IC (`54.49 mm`+ verified on gimbal X/Y).
- **Sensor & Grip Fasteners:** Mount every `mt6701_sensor_pod` and `grip_control_pcb` using **non-ferrous `M2.5 × 6 mm` brass, nylon, or 316 austenitic stainless screws** (`2.2 mm` self-tap pilots), and secure `thumb_roller_wheel` axles (`M3 × 22 mm`) + `gimbal_magnet_shaft_stub` (`M3 × 10–12 mm`) with non-ferrous `M3` screws.

### 2.7 Battery Holster & Power Scope (`2×` Per Cockpit Set)
- **Protected Cell:** Protected `21700` Li-Ion cell (`3.7 V`, `5000 mAh`, max `75.0 × 21.7 mm`, `JST-PH 2P` lead) fitted on **`unit_left` and `unit_right` ONLY (`2×` cells & `2×` holsters per cockpit set; `4×` for 2 sets)**. The Side Console is USB-C powered and has no rear battery rail.
- **Holster Mount:** Quick-slide dovetail rail on `battery_holster_21700` mates either to the rear `40.0 mm` `M4 × 6 mm` insert pair on the joystick housing (`Z = 32.0 mm`) or onto `battery_mount_4040_clip` (`40 × 40 mm` extrusion `M5/M6` T-slot clip).

---

## 3. PCB Physical & Electrical Contract (`46 PASS / 0 FAIL` Hardened)

All 3 KiCad 10 boards pass `kicad-cli 10.0.8` ERC and DRC with **0 errors, 0 warnings, 0 unconnected items, and 0 schematic parity errors**, and pass **46/46 checks** in `pcb/scripts/verify_hardware_contract.py --strict` (`46 PASS, 0 WARN, 0 FAIL`).

### 3.1 Board Dimensions, Pre-Order DFM Hardening & Exact Rear-Edge Coordinates
1. **`main_controller` (`70.0 × 50.0 mm`, 2-layer, `1.6 mm` FR4, `45` SMT BOM/CPL parts, `F.Cu` at `Z = 13.6 mm` on `12.0 mm` standoffs):**
   - Board origin `(0, 0)` at center (`X ∈ [-35, +35]`, `Y ∈ [-25, +25]`). `4× M3` mounting holes (`3.2 mm` drill) at `(±31.0, ±21.0)` mm (`62.0 × 42.0 mm` pitch).
   - **Exact Rear-Edge Coordinates (`pcb/main_controller/reports/rear_edge_coords.json`, rear edge `Y = -25.0 mm`):**
     - `J_USB` (`USB-C 16P`, LCSC `C165948`, SMD reflow): `X = 0.0`, `Y = -21.85`, `180°`, `Z_center = 1.58 mm` above `F.Cu` (`Z = 15.18 mm` in gimbal housing), cutout `11.5 × 5.2 mm` (`0.5 mm` shell overhang past `-25.0`).
     - `SW_PWR` (`MSK12C02`, LCSC `C431540`): `X = +23.0`, `Y = -22.5`, `180°`, `Z_center = 0.70 mm` above `F.Cu` (`Z = 14.30 mm`), cutout `9.5 × 5.2 mm` (`0.35 mm` slider overhang).
     - `SW_CFG` (`EVQP7C01P` right-angle tactile switch, LCSC `C388883`): `X = -14.5`, `Y = -23.45`, `180°`, `Z_center = 0.675 mm` above `F.Cu` (`Z = 14.275 mm`), cutout `Ø4.6 mm` (actuator tip at `Y = -25.55`).
     - `D_RGB` (`SK6812-B`, `WS2812B`-compatible, OPSCO Optoelectronics, `SMD5050-4P`, LCSC `C5380881`, `Rotation = 0.00`, zero MSL-5 baking fee, visually verified in JLCPCB 2D preview, powered from switched `V_SW` rail and level-shifted via **`U_LVL`** `SN74LV1T34DBVR` LCSC `C100024` `SOT-23-5` `rot=270.00` -> `RGB_DIN_5V` -> `330 Ω` `R_RGB` `C23138`): `X = +14.5`, `Y = -20.8`, `0°`, `Z_center = 0.785 mm` above `F.Cu` (`Z = 14.385 mm`), light-pipe window `Ø4.0 mm`.
   - **Pre-Order Hardening & JLCPCB Assembly Tiers:**
     - **Recommended Turnkey vs. Economic DIY (`main_controller`):** Ordering **5 assembled** on **Standard PCBA** (`~C$175.80` / `~$127 USD` turnkey incl. `ESP32-S3-WROOM-1-N8R8` + `U_LVL` `C100024` + `R_SCK` `C23140` + `22 kΩ` `R_GATE` `C31850` + `C5380881` zero-bake LED) covers all **4 sticks across 2 rigs + 1 spare** when dashboards use `ESP32-S3-DevKitC-1` (`Qty 2` `~C$140` / `~$101 USD` for 1 rig). Budget DIY builders can instead run Economic PCBA without `U1` (`~C$91.56` + `5×` loose `ESP32-S3-WROOM-1-N8R8` `~C$40` = `~C$131` net). `J_USB` (`C165948`) is SMT-reflowed, while `J_CONSOLE` (`2 × 10` vertical pin header, LCSC `C124375`) stays on the schematic/PCB (`HAND-SOLDER` silkscreen) and is excluded from JLCPCB SMT BOM & CPL (`zero` THT parts).
     - **Signal-Integrity & Level-Shift Hardening (`U_LVL`, `R_SCK`, `R_GATE`):**
       - **`U_LVL` (`SN74LV1T34DBVR`, LCSC `C100024`, `SOT-23-5`, `rot=270.00`):** Single-gate `1.65–5.5 V` level shifter translating `3.3 V GPIO48` (`RGB_DIN`) -> `V_SW` `RGB_DIN_5V` -> `330 Ω R_RGB` (`C23138`) -> `SK6812-B` (`C5380881`), ensuring reliable `VIH` margin on `5 V` `V_SW`.
       - **`R_SCK` (`33 Ω 0603` Basic, LCSC `C23140`):** Series source-damping resistor at `ESP32-S3 GPIO12` (`SPI_SCK_MCU`) before the 4-branch `SPI_SCK` star (`J_ENC_X`, `J_ENC_Y`, `J_GRIP` -> `J_R1`/`J_R2`), eliminating clock overshoot/ringing across the `220 mm` hollow shaft harness.
       - **`R_GATE` (`22 kΩ 0603` Basic, LCSC `C31850`):** Updated from `100 kΩ` (`C25803`) to `22 kΩ` for **`4.5×` faster USB hot-unplug gate bleed** (`τ = 222 ms` open-circuit across `C_CHG_IN` + `C_ESD`).
     - **On-Board `4.7 kΩ` I2C Pull-Ups (`R_SDA`, `R_SCL`, LCSC `C23162`):** Populated on `F.Cu` (`14.5 / 18.5, +15.5 mm`) so `unit_console` works cleanly with any off-the-shelf `PCF8574` breakout without external pull-ups. When attached to `grip_control_pcb` (which also carries `4.7 kΩ` pull-ups), parallel resistance is `2.35 kΩ` (`~1.40 mA < 3 mA` `PCF8574T` spec).
     - **UART0 Recovery Test Pads (`TP_TX0`, `TP_RX0`, `TP_GND`):** `1.2 mm` circular SMD pads on `F.Cu` (`GPIO43/TXD0`, `GPIO44/RXD0`, `GND` at `X = -8.50 / -5.96 / -3.42, Y = -4.50 mm`), clear of the antenna keepout, labeled `UART0`, BOM/CPL excluded (`$0` PCBA cost).
     - **Power/Reset & Antenna Keepout:** `C_EN = 1 µF` (`C15849`) + `10 kΩ` `R_EN`; `U_LVL` (`C100024`) + `R_RGB` (`C23138`) + `D_RGB` (`C5380881`) + `C_RGB` on switched `V_SW` rail; `D_PWR` (`WHT PWR` Basic LED, `C2290`); `U_ESD` (`USBLC6-2SC6`, `C2827654`); `J_BAT` (`CJT A2001WR-S-2P` 2.0 mm 2P horizontal SMD, `C225233`); `J_GRIP` (`Bossie BX-GH1.25-8PWT`, `C18077724`); `U1` (`ESP32-S3-WROOM-1-N8R8`, `C2913201`) at `(0.0, +12.25)` `180°` with 2-layer zero-copper keepout `X ∈ [-24.0, +24.0]`, `Y ∈ [18.8, 25.0]`; `GPIO35/36/37` (OSPI PSRAM) and `GPIO45/46` (strapping) strictly unconnected.
     - **Pin-1 Polarity Silkscreen & Verified Rotations:** All `4` JST sockets (`J_ENC_X`, `J_ENC_Y`, `J_GRIP`, `J_BAT`) and `J_CONSOLE` carry `F.SilkS` Pin-1 markers (`1:+3V3`, `1:+` / `2:-`); all `45` `main_controller` CPL rotations (`67` across all 3 boards) match JLCPCB tape-and-reel zero orientation offsets.
2. **`mt6701_sensor_pod` (`18.0 × 18.0 mm`, 2-layer, `1.6 mm` FR4, `5` SMT BOM/CPL parts — `Qty 20` Economic PCBA minus `U1` `~C$42` + `20× MT6701CT-STD` `~C$42`; `Qty 5` was `C$29.82`):**
   - `MT6701CT-STD` (`1.27 mm` pitch `SOP-8`, LCSC `C2856764`; source `~C$2.10` ea via JLCPCB Global Sourcing, LCSC, or AliExpress when JLC local stock is `0–1`—easy to hand-solder if pre-order stock is unavailable) centered at `(0.0, 0.0)` (`U1`).
   - **Pin 2 (`MODE`) pulled HIGH to `+3V3` via `10 kΩ` (`R1`, `C25804`)** to lock **14-bit SSI/SPI mode** (`MODE = GND` forces incremental ABZ quadrature and breaks SPI). Includes `100 nF` (`C1`) + `1 µF` (`C2`) decoupling.
   - `2× M2.5` mounting holes (`2.7 mm` drill) at `(±6.5, 0.0)` mm (`13.0 mm` pitch); `J1` (`JST-GH 5P`, `C189896`) at `(0.0, -6.0)` mm (`180°`) with `1:+3V3` Pin-1 silkscreen marker.
3. **`grip_control_pcb` (`36.0 × 26.0 mm`, 2-layer, `1.6 mm` FR4, `17` SMT BOM/CPL parts — `C$77.75` for `Qty 5` Economic PCBA; `~C$57` for `Qty 2`):**
   - `PCF8574T` (`SOIC-16W` wide-body `7.5x10.3mm`, LCSC `C7605`, I2C addr `0x20`, `A0=A1=A2=GND`) + `4.7 kΩ` I2C pull-ups + `10 kΩ` switch pull-ups (`R1..R5`).
   - `2× M2.5` mounting holes (`2.7 mm` drill) at `(-14.0, -9.0)` and `(+14.0, +9.0)` mm.
   - `J_SHAFT` (`JST-GH 8P`, `Bossie BX-GH1.25-8PWT`, `C18077724`), `J_R1` & `J_R2` (`JST-GH 5P`), and `J_SW1..J_SW5` (`JST-GH 2P`), all `8` sockets with `F.SilkS` Pin-1 polarity markers.
   - **Free Built-In `HAPTIC` Expansion Pads (`$0.00` Extra JLCPCB Cost):** `4×` unpopulated BOM/CPL-excluded `1.2 mm` `F.Cu` SMD solder pads labeled **`HAPTIC` (`3V3 / GND / SDA / SCL`)** (`TP_H_3V3`, `TP_H_GND`, `TP_H_SDA`, `TP_H_SCL`) at `2.54 mm` pitch (`17` SMT BOM/CPL parts preserved) for optional `DRV2605L` (`0x5A`) I2C haptic driver breakouts.

### 3.2 `ESP32-S3-WROOM-1` Pinout (`main_controller`)
| Function | GPIO | Notes |
| :--- | :--- | :--- |
| USB D- / D+ | `GPIO19` / `GPIO20` | Native USB-OTG + `USBLC6-2SC6` + `5.1 kΩ` CC1/CC2 |
| SPI2 SCK / MISO | `GPIO12` / `GPIO13` | `MT6701` `1 MHz` SSI/SPI shared clock (`33 Ω R_SCK` `C23140` at `GPIO12` before 4-branch `SPI_SCK` star) & data over `220 mm` shaft harness |
| `CS_X` / `CS_Y` | `GPIO10` / `GPIO9` | Gimbal X and Y `mt6701_sensor_pod` chip selects |
| `CS_R1` / `CS_R2` | `GPIO8` / `GPIO7` | Grip Roller 1 and Roller 2 chip selects (via `J_GRIP`) |
| I2C `SDA` / `SCL` | `GPIO17` / `GPIO18` | `100 kHz` (`NXP PCF8574T` Standard-mode rating); on-board `4.7 kΩ` pull-ups; `PCF8574T` (`0x20` primary + optional `0x21`) |
| Battery ADC | `GPIO1` (`ADC1_CH0`) | `100 kΩ / 100 kΩ` divider **after** physical `SW_PWR` switch (`0 µA` off-state drain); `>= 4.35 V` (`4350 mV`) software USB/charge-rail detection |
| Console Analog Levers | `GPIO2`, `GPIO5`, `GPIO4` | V3 permanent levers: `GPIO2` (`THR`), `GPIO5` (`AUX`, `ADC1_CH4`, off `GPIO3` JTAG strapping pin); `GPIO4` optional (`POT3` — tie to GND if unused) |
| Console Enc 1 (A/B/SW) | `GPIO38`, `GPIO39`, `GPIO40` | V3 `CAT RPM` `EC11` rotary encoder + push (`Buttons 12..14`) |
| Console Enc 2 (A/B/SW) | `GPIO41`, `GPIO42`, **`GPIO16`** | Optional 2nd `EC11` encoder + push (**moved off `GPIO45` strapping pin**, `Buttons 15..17`) |
| Config / OTA Button | `GPIO21` | Active-low `EVQP7C01P` tactile switch, `10 kΩ` pull-up + internal pull-up |
| Status `SK6812-B` RGB LED | `GPIO48` | Addressable RGB via `U_LVL` (`SN74LV1T34DBVR` `C100024`) + `330 Ω R_RGB` on switched `V_SW` rail (1:1 `GPIO48` match on `ESP32-S3-DevKitC-1`) |
| UART0 Recovery Pads | `GPIO43` / `GPIO44` | `TP_TX0` / `TP_RX0` + `TP_GND` 1.2 mm SMD test pads (`F.Cu`) |

### 3.3 Connector Pinouts (Strict Match Across PCBs & Harness Guide)
- **`JST-GH 5-Pin` (`J_ENC_X`, `J_ENC_Y`, `J_R1`, `J_R2`, `mt6701_sensor_pod J1`):** Pin 1 `3V3`, Pin 2 `GND`, Pin 3 `SCK` (`GPIO12`), Pin 4 `MISO` (`GPIO13`), Pin 5 `CSN` (`CS_X`/`CS_Y`/`CS_R1`/`CS_R2`).
- **`JST-GH 8-Pin` (`J_GRIP` <-> `grip_control_pcb J_SHAFT`):** Pin 1 `3V3`, Pin 2 `GND`, Pin 3 `SCK` (`GPIO12`), Pin 4 `MISO` (`GPIO13`), Pin 5 `CS_R1` (`GPIO8`), Pin 6 `CS_R2` (`GPIO7`), Pin 7 `SDA` (`GPIO17`), Pin 8 `SCL` (`GPIO18`).
- **`JST-PH 2-Pin` (`J_BAT`):** Pin 1 `VBAT+` (Red), Pin 2 `GND` (Black).
- **`J_CONSOLE` (`2 × 10` `2.54 mm` Header on `main_controller`, hand-soldered on Console Hub only):**
  - Odd Pins `1, 3, 5, 7, 9, 11, 13, 15, 17, 19`: `3V3`, `GND`, `GPIO2` (`POT1`/`THR`), `GPIO4` (`POT3`), `GPIO38` (`ENC1_A`), `GPIO40` (`ENC1_SW`), `GPIO41` (`ENC2_A`), `GPIO16` (`ENC2_SW`), `GPIO17` (`I2C_SDA`), `3V3`.
  - Even Pins `2, 4, 6, 8, 10, 12, 14, 16, 18, 20`: `3V3`, `GND`, `GPIO5` (`POT2`/`AUX`, off `GPIO3`), `GND`, `GPIO39` (`ENC1_B`), `GND`, `GPIO42` (`ENC2_B`), `GND`, `GPIO18` (`I2C_SCL`), `GND`.

### 3.4 Power Path, Safety & Firmware/Sensor Hardening (`main_controller`)
- `USB-C 5V` (`VBUS`) -> `MCP73831T-2ACI/OT` (`2.0 kΩ` `R_PROG` = `500 mA` charge current) + `SS34` Schottky + `AO3401A` P-MOSFET load-sharing (`V_SYS`) with **`22 kΩ` `R_GATE` (`C31850`)** (`4.5×` faster USB hot-unplug gate bleed, `τ = 222 ms` open-circuit).
- `SW_PWR` (`MSK12C02`) switches `V_SYS -> V_SW`, feeding `AP2112K-3.3` (`600 mA` LDO), the `100k/100k` battery ADC divider, `U_LVL` (`SN74LV1T34DBVR`, `C100024`) + `330 Ω R_RGB`, and `SK6812-B` (`D_RGB`, `C5380881`). Flipping `SW_PWR` OFF guarantees **zero off-state quiescent draw** (`0 µA`).
- **Firmware Bus & Sensor Hardening:**
  - **`100 kHz` I2C (`PCF8574T`):** Matches the `NXP PCF8574T` Standard-mode rating across the `220 mm` grip shaft cable.
  - **`1 MHz` `SPI_MODE1` (`MT6701`):** `1 MHz` SPI in **`SPI_MODE1` (`CPOL=0, CPHA=1`)** for clean edge integrity over the `220 mm` hollow-shaft harness alongside `33 Ω` `R_SCK` damping.
  - **Valid Exact-`0°` Frame & 5-Frame Glitch Hold:** `mt6701_decode_frame()` treats `0x000000UL` (`angle14 = 0`, `mg = 0`, `CRC6 = 0`) as a valid `0°` angle reading; only `0xFFFFFFUL` (floating MISO) or sustained `> 5` consecutive CRC faults mark a sensor offline, holding the last valid reading across transient single-frame glitches.
  - **`>= 4.35 V` Software USB/Charging Detection (`is_usb_rail_mv`):** Detects `>= 4350 mV` on `BATT_ADC` so sticks plugged into charge-only `5 V` bricks or Console `L-CHG`/`R-CHG` stay awake without entering battery idle deep sleep.

---

## 4. Wireless Protocol & Windows USB HID Contract

### 4.1 `ESP-NOW` Control Packet (`CockpitPacket_t`, `22 bytes`, packed, little-endian)
```c
typedef struct __attribute__((packed)) {
    uint8_t  magic;        // 0xA5
    uint8_t  version;      // 0x01
    uint8_t  unit_id;      // 1 = Left, 2 = Right, 3 = Console, 4 = 7" Display
    uint8_t  seq;          // Rolling sequence counter
    int16_t  axes[4];      // Signed 16-bit normalized [-32767..+32767]
    uint32_t buttons;      // Bitmask (up to 32 buttons)
    uint16_t batt_mv;      // Battery voltage in mV (0 if USB powered)
    uint8_t  batt_pct;     // 0..100
    uint8_t  flags;        // Bit0: mag_warn, Bit1: usb_pwr, Bit2: pairing, Bit3: profile_cmd, Bit4..5: profile_id
    uint16_t crc16;        // CRC-16/CCITT-FALSE over first 20 bytes
} CockpitPacket_t;
```
- **Flag Bits (`flags`):** Bit 0 = Magnetic air-gap warning, Bit 1 = USB powered, Bit 2 = Pairing active, Bit 3 = Vehicle mode switch command, Bits 4..5 = Vehicle profile (`0 = Excavator`, `1 = Bulldozer`, `2 = Wheel Loader`).
- **Transmit Rates & Watchdog:** Sticks transmit at `250 Hz` (`4 ms`) during active motion, `20 Hz` (`50 ms`) idle keepalive, and enter deep sleep after configurable timeout (default `15 min`, battery mode only). Display transmits on press/mode change and `20 Hz` keepalive (`20 ms` burst on mode change). `unit_console` Hub (and optional `dongle_rx`) enforces a **`300 ms` per-unit failsafe watchdog** across `unit_left`, `unit_right`, and `console_display_7in`, zeroing stale axes/buttons automatically.
- **4-Unit MAC-Locked Pairing (`NVS`):** Hub/dongle stores MAC addresses for all 4 unit slots (`mac1..mac4`) in NVS flash so two full cockpits operate side-by-side without cross-talk.

### 4.2 Hub/Dongle -> 7" Display Telemetry Backchannel (`CockpitTelemetryPacket_t`, `19 bytes`, `0xA6`)
```c
typedef struct __attribute__((packed)) {
    uint8_t  magic;          // 0xA6
    uint8_t  version;        // 0x01
    uint8_t  active_profile; // 0=Excavator, 1=Dozer, 2=Loader
    uint8_t  status_flags;   // bit0=L_online, bit1=R_online, bit2=L_mag_warn, bit3=R_mag_warn, bit4=game_tel_active
    uint8_t  left_batt_pct;
    uint8_t  right_batt_pct;
    uint8_t  lever_pct[3];   // 0..100% for Console Levers 1..3
    uint8_t  fuel_pct;
    int8_t   gear;           // -1=R, 0=N, 1..12
    uint16_t speed_x10;      // km/h * 10
    uint16_t rpm;
    int16_t  temp_c;
    uint16_t crc16;          // CRC-16/CCITT-FALSE over first 17 bytes
} CockpitTelemetryPacket_t;
```
- Broadcast by `unit_console` Hub (or `dongle_rx`) at **`5 Hz` (`200 ms`)** to `console_display_7in`.
- Serial CLI command `TEL <speed_kmh> <rpm> <gear> <temp_c> [fuel_pct]` (`115200` baud USB-CDC) activates live Game Telemetry for `5.0 s`, switching the 7" display's left column from Cab Levers/Stick Curve to live Speed / Gear / RPM / Temp / Fuel gauges.

### 4.3 TinyUSB Composite HID (`unit_console` Hub & optional `dongle_rx`)
- **3 Independent USB HID Interfaces (`CFG_TUD_HID_MULTI = 3`, `VID = 0x303A`, `PID = 0x4854`)** — NEVER multiplexed via Report IDs on one interface:
  - **Interface 0 — `HeavySim Left Stick`:** `4 × int16_t` axes (`X, Y, Rx, Ry`) + `32` buttons (`12-byte` report).
  - **Interface 1 — `HeavySim Right Stick`:** `4 × int16_t` axes (`X, Y, Rx, Ry`) + `32` buttons (`12-byte` report).
  - **Interface 2 — `HeavySim Side Console`:** `3 × int16_t` axes (`Z` Throttle `THR`, `Rx` `AUX` Lever, `Ry` optional `POT3`) + `32` buttons (`10-byte` report):
    - **Bits `0..10` (Windows Buttons `1..11`):** Physical console switches via `PCF8574` (`0x20` `P0..P7` -> Buttons `1..8`, plus optional `0x21` `P0..P2` -> Buttons `9..11`) processed by `PulseToggleEngine`.
    - **Bits `11..16` (Windows Buttons `12..17`):** `EC11` Encoders — `CAT RPM` dial on `ENC1` (`Buttons 12..14`: CW, CCW, Push) + optional `ENC2` (`Buttons 15..17`).
    - **Bits `17..28` (Windows Buttons `18..29`):** **12× Virtual Touchscreen Switches** from `console_display_7in` (`Unit ID 4`), relabeled automatically per active Vehicle Mode Tab.
    - **Bits `29..31`:** Reserved (`0`).
- Standalone stick USB-C HID fallback uses `PID = 0x4855` (`HeavySim Left Stick`) and `PID = 0x4856` (`HeavySim Right Stick`).
