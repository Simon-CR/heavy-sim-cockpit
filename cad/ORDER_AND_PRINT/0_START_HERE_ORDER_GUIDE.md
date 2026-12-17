# Start Here: Process & Material Ordering Guide (`heavy-sim-cockpit` v1.0)

Every CAD file is sorted strictly by **print process & material** into the 6 numbered folders below so there is zero mix-up between JLCPCB SLS Nylon, optional SLA Resin, home rigid ASA/PETG-CF, home soft 75A TPU, fit tests, and metal DXFs.

**Every file in `cad/ORDER_AND_PRINT/` ends with `_QTY<N>` showing the exact quantity to print/order for 1 complete cockpit set (double each number if ordering 2 sets).**

## What Each Folder Is For (6 Material-Grouped Folders)

1. **`1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/` (10 `.step` files):** High-load gimbal yokes, frames, removable magnet shaft stubs, keyed cam couplers, cams, cam arms, thumb roller drums, triggers, and lever arms — order in **1 single drag-and-drop JLCPCB upload** (`3201PA-F Nylon`, `Grayish Black`).
2. **`2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/` (4 `.step` files):** Optional silky-smooth zero-load knobs and button caps (`thumb_button_cap_QTY6.step`, `console_lever_knob_QTY2.step`, `console_cat_dial_knob_QTY1.step`, `console_ignition_wing_knob_QTY1.step`) — order in JLCPCB **SLA Resin** (`Imagine Black` / `9000R`, selecting `Surface Finish: No` for `thumb_button_cap` since `< 1 cm3`), or print at home at `0.12 mm` layer height.
3. **`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/` (22 `.step` files in 3 subfolders):** Print all 4 `158 mm` Engcon split grip shells (`Grips_ASA_or_PETG-CF_4_Files/`, 4 `.step`) and all 18 housings, covers, faceplates, plugs, holsters, and optional DevKitC-1 cradle (`Housings_and_Console_Batch_1_of_2/` 10 `.step` + `Batch_2_of_2/` 8 `.step`) at home in Matte ASA, PETG-CF, or PETG (`>= 5` perimeters). Note: `console_devkit_cradle_QTY1.step` (Folder 3) is optional for 2-rig / prototype `ESP32-S3-DevKitC-1` dashboard builds—it bolts directly onto `console_housing`'s `62.0 x 42.0 mm` M3 standoffs and secures the DevKitC-1 zip-tie mounted through its `4x 5.0 x 2.4 mm` slots (zero snap clips — fits all official & clone DevKitC-1 lengths).
4. **`4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/` (4 `.stl` files + `TPU_PRINT_AND_INSTALL_NOTES.txt`):** Optional home-printed `75A–85A` TPU contoured palm-swell and finger-wrap comfort pads (`1.9 mm` thick, `+0.4 mm` proud) with glue-free mushroom nipples and seam-clamped tabs.
5. **`5_PRINT_AT_HOME_FIRST_FIT_TESTS/` (2 `.stl` files):** Two fast home FDM test prints (`tolerance_test_block_QTY1.stl` and `grip_fit_test_left_QTY1.stl`) to check bearing bores and `158 mm` grip ergonomics before ordering SLS parts.
6. **`6_OPTIONAL_METAL_LASER_CUT_5MM_DXF/` (3 `.dxf` + 3 matching `.step` files + `METAL_ORDER_NOTES.txt`):** 100% optional `5.0 mm` CNC or laser-cut Stainless Steel or 6061 Aluminum cam and cam-arm upgrade files (`*_5mm_QTY4.dxf` + `*_5mm_QTY4.step`) for future tuning.

## Exact JLCPCB 3D Printing Settings for Folder 1 (`1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/`)

- **Upload Method:** **1 single drag-and-drop upload (`10` files = JLCPCB's exact 10-file maximum per upload, zero batch splitting needed and never `.zip`)** — every `.step` file is verified as a single monolithic solid so JLCPCB never flags `"Assembly detected"`.
- **3D Technology:** `SLS(Nylon)` -> `3201PA-F Nylon` -> `Grayish Black`
- **Thread:** `No`
- **Package Box:** `With JLC3DP Logo`
- **Product Desc (Customs):** `Plastic Enclosure -HS Code 392690`
- Set each part's quantity using its `_QTY<N>` filename suffix (doubled if ordering 2 sets) — also shown in the checklist table below.

### Why These Processes Were Selected (Cost & Mechanical Trade-Offs)

- **Live JLCPCB Pricing Reference (Folders 1 + 2):** Ordering **Folder 1 (`3201PA-F SLS Nylon`) + Folder 2 (`Imagine Black SLA`)** together runs **`~C$126.46/set`** (`thumb_button_cap` is `< 1 cm3`, so select **`Surface Finish: No`** on JLCPCB SLA checkout for that part).
- **Home FDM `PA-CF` / `PETG-CF` / `ASA` Alternative for Folders 1 & 2 (Saves `~C$220` on 2 Sets):** All 10 Folder 1 mechanical parts and 4 Folder 2 knobs can alternatively be printed at home in **`PA-CF`, `PETG-CF`, or `ASA`** (saving `~C$220` across 2 sets). Print `cam_soft_center`, `cam_linear_nocenter`, and `cam_arm` **flat on the build plate** with **`100%` infill and `5` perimeters** for maximum layer-shear strength.
- **Why `3201PA-F SLS Nylon` instead of `MJF` or `BJ Metal` / `WJP Resin`:** `MJF` costs roughly `+48%` more for near-identical mechanical strength on these small gimbal parts, while `BJ Metal` and `WJP Resin` add heavy cost with zero functional benefit here.
- **Why `SLA Resin` (`Imagine Black` / `9000R`) is strictly limited to Folder 2:** SLA resin looks and feels silky-smooth on low-load operator knobs and button caps (`thumb_button_cap_QTY6.step`, `console_lever_knob_QTY2.step`, `console_cat_dial_knob_QTY1.step`, `console_ignition_wing_knob_QTY1.step`), but is brittle under spring creep or brass heat-set inserts — never print gimbals, cams, or brass-insert housings in SLA resin.
- **Why printing the 4 grip shells at home (`Grips_ASA_or_PETG-CF_4_Files/`) makes sense:** Moving the 4 `158 mm` grip shells from SLS Nylon to home **Matte ASA or PETG-CF** saves roughly `~C$85/set` vs. SLS, and pairs directly with Folder 4 **`75A TPU` comfort pads** (especially clean on multi-tool / U1 printers using a breakaway PETG/PLA support interface under the curved inner pad pocket).

> **Day-1 Wired-Only Tip:** Running both joysticks wired over USB-C at first? Skip printing `battery_holster_21700_QTY2.step`, `battery_holster_lid_QTY2.step`, `battery_mount_4040_clip_QTY2.step`, and `usb_dongle_case_*_QTY1.step`. Snap `gimbal_wireless_port_plug_QTY2.step` (`Qty 2`, 1 per joystick) into the rear `9.0 x 7.0 mm` pass-through slot of each joystick base to seal the case cleanly until you add batteries later — then pop the plug out with a fingernail or small flat screwdriver and pass the pre-crimped `JST-PH` battery cable straight through without de-pinning. (And if building a 2-rig / prototype DevKitC-1 dashboard, also print optional `console_devkit_cradle_QTY1.step` from Folder 3.)

## Complete 42-Part Checklist & Quantities (Per 1 Cockpit Set)

| Part | Folder / Process | Qty | Recommended Material | Unit Vol (cm3) | Total Vol (cm3) | Bounding Box (L x W x H mm) |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `gimbal_inner_yoke` | Folder 1 (JLCPCB SLS Core) | 2 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 18.31 | 36.62 | 24.0 x 57.0 x 66.0 |
| `gimbal_outer_frame` | Folder 1 (JLCPCB SLS Core) | 2 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 55.16 | 110.32 | 73.0 x 82.0 x 47.0 |
| `gimbal_magnet_shaft_stub` | Folder 1 (JLCPCB SLS Core) | 4 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 0.81 | 3.23 | 9.1 x 9.1 x 19.2 |
| `cam_hub_coupler` | Folder 1 (JLCPCB SLS Core) | 4 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 1.58 | 6.32 | 21.0 x 21.0 x 9.5 |
| `cam_arm` | Folder 1 (JLCPCB SLS Core) | 4 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 3.30 | 13.20 | 58.0 x 13.0 x 6.0 |
| `cam_soft_center` | Folder 1 (JLCPCB SLS Core) | 4 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 2.04 | 8.17 | 29.6 x 34.1 x 5.0 |
| `cam_linear_nocenter` | Folder 1 (JLCPCB SLS Core) | 4 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 1.84 | 7.36 | 27.3 x 32.5 x 5.0 |
| `thumb_roller_wheel` | Folder 1 (JLCPCB SLS Core) | 4 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 2.20 | 8.81 | 18.0 x 18.0 x 16.7 |
| `index_trigger` | Folder 1 (JLCPCB SLS Core) | 2 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 1.31 | 2.62 | 7.6 x 13.5 x 22.0 |
| `console_lever_arm` | Folder 1 (JLCPCB SLS Core) | 2 | JLCPCB 3201PA-F SLS Nylon (Grayish Black) | 3.52 | 7.04 | 10.0 x 16.0 x 74.0 |
| `thumb_button_cap` | Folder 2 (Opt. SLA / Home Knobs) | 6 | JLCPCB SLA Resin (Imagine Black) or Home FDM | 0.31 | 1.86 | 9.6 x 9.6 x 6.8 |
| `console_lever_knob` | Folder 2 (Opt. SLA / Home Knobs) | 2 | JLCPCB SLA Resin (Imagine Black) or Home FDM | 5.31 | 10.63 | 22.0 x 18.0 x 18.0 |
| `console_cat_dial_knob` | Folder 2 (Opt. SLA / Home Knobs) | 1 | JLCPCB SLA Resin (Imagine Black) or Home FDM | 8.93 | 8.93 | 30.0 x 30.0 x 13.5 |
| `console_ignition_wing_knob` | Folder 2 (Opt. SLA / Home Knobs) | 1 | JLCPCB SLA Resin (Imagine Black) or Home FDM | 2.80 | 2.80 | 15.0 x 27.0 x 13.0 |
| `grip_left_front` | Folder 3 (Home Grips ASA/PETG-CF) | 1 | Home FDM Matte ASA / PETG-CF | 43.21 | 43.21 | 77.7 x 24.8 x 158.0 |
| `grip_left_back` | Folder 3 (Home Grips ASA/PETG-CF) | 1 | Home FDM Matte ASA / PETG-CF | 66.69 | 66.69 | 79.2 x 36.1 x 158.0 |
| `grip_right_front` | Folder 3 (Home Grips ASA/PETG-CF) | 1 | Home FDM Matte ASA / PETG-CF | 43.21 | 43.21 | 77.7 x 24.8 x 158.0 |
| `grip_right_back` | Folder 3 (Home Grips ASA/PETG-CF) | 1 | Home FDM Matte ASA / PETG-CF | 66.69 | 66.69 | 79.2 x 36.1 x 158.0 |
| `gimbal_base_housing` | Folder 3 (Home Enclosures PETG/ASA) | 2 | Home FDM PETG / ASA | 282.30 | 564.60 | 130.0 x 130.0 x 96.0 |
| `gimbal_top_dust_cover` | Folder 3 (Home Enclosures PETG/ASA) | 2 | Home FDM PETG / ASA | 49.32 | 98.65 | 120.0 x 120.0 x 13.5 |
| `gimbal_wireless_port_plug` | Folder 3 (Home Enclosures PETG/ASA) | 2 | Home FDM PETG / ASA | 0.46 | 0.92 | 12.6 x 10.6 x 5.8 |
| `battery_holster_21700` | Folder 3 (Home Enclosures PETG/ASA) | 2 | Home FDM PETG / ASA | 41.25 | 82.50 | 52.0 x 36.8 x 78.5 |
| `battery_holster_lid` | Folder 3 (Home Enclosures PETG/ASA) | 2 | Home FDM PETG / ASA | 3.52 | 7.04 | 35.0 x 27.8 x 5.2 |
| `battery_mount_4040_clip` | Folder 3 (Home Enclosures PETG/ASA) | 2 | Home FDM PETG / ASA | 28.03 | 56.05 | 52.0 x 16.5 x 48.0 |
| `usb_dongle_case_top` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 1.92 | 1.92 | 23.4 x 28.9 x 6.5 |
| `usb_dongle_case_bottom` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 2.11 | 2.11 | 23.4 x 28.9 x 6.2 |
| `console_housing` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 476.20 | 476.20 | 324.0 x 140.0 x 94.6 |
| `console_rear_io_plate` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 22.33 | 22.33 | 216.0 x 5.0 x 42.0 |
| `console_faceplate_center` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 42.20 | 42.20 | 195.0 x 113.0 x 2.0 |
| `console_faceplate_left` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 16.79 | 16.79 | 50.0 x 132.0 x 34.0 |
| `console_faceplate_right` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 12.08 | 12.08 | 50.0 x 132.0 x 2.0 |
| `console_lid_housing` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 99.33 | 99.33 | 212.0 x 136.0 x 32.0 |
| `console_lid_back_cover` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 122.06 | 122.06 | 212.0 x 132.0 x 8.0 |
| `console_7in_clamp_bar` | Folder 3 (Home Enclosures PETG/ASA) | 2 | Home FDM PETG / ASA | 8.79 | 17.58 | 14.0 x 118.0 x 7.0 |
| `console_desk_edge_lip` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 137.37 | 137.37 | 240.0 x 38.3 x 54.0 |
| `console_devkit_cradle` | Folder 3 (Home Enclosures PETG/ASA) | 1 | Home FDM PETG / ASA | 13.40 | 13.40 | 74.0 x 50.0 x 11.0 |
| `tolerance_test_block` | Folder 5 (Home Fit Tests) | 1 | Home FDM PETG / ASA | 48.96 | 48.96 | 98.0 x 48.0 x 12.0 |
| `grip_fit_test_left` | Folder 5 (Home Fit Tests) | 1 | Home FDM PETG / ASA | 106.59 | 106.59 | 79.2 x 63.1 x 158.0 |
| `grip_tpu_palm_pad_left` | Folder 4 (Home 75A TPU Pads) | 1 | Home FDM 75A-85A TPU | 8.01 | 8.01 | 50.0 x 25.6 x 59.6 |
| `grip_tpu_palm_pad_right` | Folder 4 (Home 75A TPU Pads) | 1 | Home FDM 75A-85A TPU | 8.01 | 8.01 | 50.0 x 25.6 x 59.6 |
| `grip_tpu_finger_pad_left` | Folder 4 (Home 75A TPU Pads) | 1 | Home FDM 75A-85A TPU | 3.50 | 3.50 | 43.1 x 25.0 x 28.6 |
| `grip_tpu_finger_pad_right` | Folder 4 (Home 75A TPU Pads) | 1 | Home FDM 75A-85A TPU | 3.50 | 3.50 | 43.1 x 25.0 x 28.6 |

## Volume Breakdown by Material Folder (Per 1 Cockpit Set)

- **Folder 1 SLS Core (`1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/`):** `203.70 cm3`
- **Folder 2 Smooth Knobs (`2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/`):** `24.22 cm3`
- **Folder 3 Home Grips (`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/Grips_ASA_or_PETG-CF_4_Files/`):** `219.80 cm3`
- **Folder 3 Home Enclosures (`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/Housings_and_Console_Batch_1..2/`):** `1773.12 cm3`
- **Folder 3 Rigid Total (Grips + Enclosures):** `1992.92 cm3`
- **Folder 4 75A TPU Pads (`4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/`):** `23.02 cm3`
- **Folder 5 Fit Tests (`5_PRINT_AT_HOME_FIRST_FIT_TESTS/`):** `155.56 cm3`
