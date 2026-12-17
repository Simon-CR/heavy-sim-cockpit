# Sourcing & Cost Guide (1-Set vs. 2-Set Build & Live JLCPCB Checkout Pricing)

Whether you are building **one cockpit** or **two identical co-op rigs**, this guide uses **real live JLCPCB checkout numbers (`C$` CAD + USD approx.)** reconciled to the exact penny with [`bom/BOM.csv`](BOM.csv), and shows the two biggest levers that keep a 2-rig build affordable:

1. **Using an off-the-shelf `ESP32-S3-DevKitC-1` (`N8R8` or `N16R8`, `~C$12–C$15` ea) zip-tie mounted inside each dashboard (`console_devkit_cradle_QTY1.step`)** instead of ordering extra custom `main_controller` boards—saving **`~C$65–C$100`** on a 2-rig build.
2. **Printing Folder 1 & Folder 2 in `PA-CF` / `PETG-CF` at home** (instead of outsourcing SLS + SLA) to save **`~C$220`** across 2 sets (`~C$165–C$179/stick` full-BOM, or `~C$140–C$154/stick` when skipping console-only prints).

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

## 1. Honest Total-Cost Comparison (Exact `bom/BOM.csv` Math)

> [!NOTE]
> **Candid Reality Check:** Outsourcing JLCPCB SLS Nylon + turnkey PCBA is **not cheaper than buying off-the-shelf Thrustmaster FarmSticks** (`~C$234/stick` full-BOM wireless with SLS+SLA). You build this rig for what retail sticks cannot buy: **dual contactless magnetic thumb rollers per hand, flanged ball-bearing cam gimbals, real-scale `158 mm` mirrored Engcon grips with `75A` TPU comfort pads, and a folding 7" cab touchscreen dashboard**—or print Folder 1 + 2 at home in `PA-CF` / `PETG-CF` to beat **`~C$140–C$165/stick`**.

| Build Configuration *(Exact `bom/BOM.csv` Sum)* | 2 Rigs (4 Sticks ± 2 Dashboards) | 1 Rig (2 Sticks ± 1 Dashboard) | Key Trade-Off |
| :--- | :---: | :---: | :--- |
| **Sticks + 7" Dashboard — Full Wireless** *(JLCPCB SLS+SLA + PCBA)* | **C$1,314.25** *(~$949 USD · C$657/rig)* | **C$735.85** *(~$531 USD)* | Exact sum of all `47` `BOM.csv` rows; turnkey SLS core + `21700` cordless sticks + `DevKitC-1` 7" dashboards |
| **Sticks + 7" Dashboard — Wired Day-1** *(JLCPCB SLS+SLA, no `21700`/leads)* | **C$1,256.65** *(~$907 USD · C$628/rig)* | **C$707.05** *(~$511 USD)* | Skips `21700` cells + `JST-PH` leads (`-C$57.60` / `-C$28.80`); sticks power/run wired via `L-CHG`/`R-CHG` |
| **Sticks + 7" Dashboard — Full Wireless** *(Home `PA-CF`/`PETG-CF` + PCBA)* | **C$1,094.25** *(~$790 USD · C$547/rig)* | **C$625.85** *(~$452 USD)* | Home-printed Folder 1+2 saves **`~C$220`** (2-set) / **`~C$110`** (1-set); print cams flat @ `100%` infill |
| **Sticks + 7" Dashboard — Wired Day-1** *(Home `PA-CF`/`PETG-CF`, no `21700`)* | **C$1,036.65** *(~$748 USD · C$518/rig)* | **C$597.05** *(~$431 USD)* | Lowest-cost complete co-op rig; upgrade to wireless anytime via rear `9 × 7 mm` stick ports |
| **Sticks Only (Standalone) — Full Wireless** *(JLCPCB SLS+SLA + PCBA)* | **C$936.65** *(~$676 USD · C$234/stick)* | **C$547.55** *(~$395 USD)* | Subtracts all `17` Dashboard-only BOM rows (`-C$377.60` / `-C$188.30`); runs via USB-C, BLE, or `C$10` `dongle_rx` |
| **Sticks Only (Standalone) — Wired Day-1** *(JLCPCB SLS+SLA, no `21700`)* | **C$879.05** *(~$635 USD · C$220/stick)* | **C$518.75** *(~$375 USD)* | Pure wired standalone sticks via direct USB-C (`0x4855` / `0x4856`) with zero dashboard or batteries |
| **Sticks Only (Standalone) — Full Wireless** *(Home `PA-CF`/`PETG-CF`)* | **C$716.65** *(~$517 USD · C$179/stick)* | **C$437.55** *(~$316 USD)* | Home-printed Folder 1+2 (`-C$220` / `-C$110`); skipping console-only prints trims another `~C$100` (`~C$154/stick`) |
| **Sticks Only (Standalone) — Wired Day-1** *(Home `PA-CF`/`PETG-CF`, no `21700`)* | **C$659.05** *(~$476 USD · C$165/stick)* | **C$408.75** *(~$295 USD)* | Minimum-cost wired standalone build (`~C$559` / `~C$140/stick` when omitting console-only Folder 2/3 prints) |

*Exact `BOM.csv` reconciliation: All `47` rows in [`bom/BOM.csv`](BOM.csv) sum to **`C$735.85` (1-Set)** / **`C$1,314.25` (2-Set)**. **Wired Day-1** subtracts `Protected 21700 Li-Ion Cells` + `JST-PH 2-Pin Leads` (`-C$28.80` / `-C$57.60`). **Sticks Only** subtracts the `17` Dashboard-only BOM rows (`DevKitC-1`, `7" Monitor`, `USB-C Hub`, `Bulkheads`, `Cables`, `Friction Hinges`, `Desk Feet`, and all `10 Side Console` controls = `-C$188.30` / `-C$377.60`; omitting console-only `Folder 2` SLA knobs `~C$30/set` and `Folder 3` console enclosure filament `~C$20/set` saves another `~C$50/set`). **Not included in `BOM.csv` totals (extra):** shipping/taxes, hookup wire spools for console deck controls, and an external `5V/3A` power brick (only needed if your PC USB-C port cannot supply `3 A`).*

### Standalone Sticks-Only Operation (No Dashboard Needed!)
You do **not** have to build the Side Console V3 dashboard on Day 1. **Both joysticks work 100% standalone without any dashboard** via three built-in modes:
1. **Direct Wired USB-C (`0` extra hardware):** Plug each stick directly into your PC (`HeavySim Left Stick` `PID = 0x4855` / `HeavySim Right Stick` `PID = 0x4856`).
2. **Bluetooth BLE Wireless Directly to PC:** Once `21700` protected batteries are added, pair each stick directly to Windows Bluetooth with zero USB receiver.
3. **`250 Hz` `ESP-NOW` via Optional `C$10` USB Dongle (`dongle_rx`):** Flash one `Seeed Studio XIAO ESP32-S3` (`~C$10` / `~$7.50 USD`) for low-latency `250 Hz` wireless, with **1-click re-pairing** to a Side Console dashboard later.

---

## 2. Live JLCPCB Checkout Costs (`C$` + USD Approx.)

| Subassembly | Recommended Order (2 Rigs) | 1-Rig Option | Live JLCPCB Checkout Cost | Notes & DIY Alternatives |
| :--- | :--- | :--- | :---: | :--- |
| **`main_controller`** (`45` SMT parts) | **Qty 5 — Standard PCBA Turnkey** *(covers 4 sticks + 1 spare)* | Qty 2 (`~C$140` / `~$101 USD`) | **`~C$175.80`** *(~$127 USD)* | Straightforward turnkey default incl. `ESP32-S3-WROOM-1-N8R8` (`C2913201`), `U_LVL` `SN74LV1T34DBVR` (`C100024`), `33 Ω` `R_SCK` (`C23140`), `22 kΩ` `R_GATE` (`C31850`), and zero-bake `SK6812-B` `D_RGB` (`C5380881`). **DIY Economic Option:** Economic PCBA w/o `U1` (`~C$91.56` / `~$66 USD`) + `5×` loose `ESP32-S3-WROOM-1-N8R8` (`~C$40` / `~$29 USD`) = **`~C$131` net** *(~$95 USD)*. |
| **`grip_control_pcb`** (`17` SMT parts) | **Qty 5 — Economic PCBA** *(covers 4 grips + 1 spare)* | Qty 2 (`~C$57` / `~$41 USD`) | **`C$77.75`** *(~$56 USD)* | Pre-populates `PCF8574T` (`C7605`), `4.7 kΩ` I2C pull-ups, `10 kΩ` switch pull-ups, and all `8` JST-GH sockets, plus `4×` unpopulated BOM/CPL-excluded `1.2 mm` `HAPTIC` pads (`3V3 / GND / SDA / SCL` at `2.54 mm` pitch, `$0.00` extra PCBA cost). |
| **`mt6701_sensor_pod`** (`5` SMT parts) | **Qty 20 — Economic PCBA minus `U1` + `20× MT6701CT-STD`** | Qty 10 (`~C$51` / `~$37 USD` w/ chips) | **`~C$42`** PCBA + **`~C$42`** chips = **`~C$84`** *(~$60 USD)* | `Qty 5` PCBA minus `U1` was **`C$29.82`**. Order `20× MT6701CT-STD` (`~C$2.10` ea = `~C$42`) via JLCPCB Global Sourcing, LCSC, or AliExpress when JLC local stock is `0–1`. `1.27 mm` pitch `SOIC-8` is easy to hand-solder if pre-order stock is unavailable. |
| **Dashboard MCU (`unit_console`)** | **`2× ESP32-S3-DevKitC-1`** (`N8R8` or `N16R8`; avoid `N8R2`) | `1×` (`~C$14` / `~$10 USD`) | **`~C$28`** *(~$20 USD, non-JLC)* | Zip-tie mounted through **`console_devkit_cradle_QTY1.step`**'s `4× 5.0 × 2.4 mm` slots (zero snap clips — fits all official & clone DevKitC-1 lengths), eliminating `2` extra `main_controller` boards and saving **`~C$65–C$100`** across 2 rigs! |
| **3D Prints: Folder 1 (SLS) + Folder 2 (SLA)** | **2 sets** (`203.70 + 24.22 cm3`/set) | 1 set (`C$126.46` shipped) | **`C$126.46 / set`** *(~$91 USD)* | Folder 1 `3201PA-F` SLS (`~C$92/set`) + Folder 2 `Imagine Black` SLA (`~C$34/set`, select **`Surface Finish: No`** for `thumb_button_cap < 1 cm3`). Or print both at home in `PA-CF` / `PETG-CF` to save `~C$220` across 2 sets. |

- **`D_RGB` & Level Shifter (`C5380881`, `C100024`):** Uses **`U_LVL` (`SN74LV1T34DBVR`, LCSC `C100024`, `SOT-23-5`, `Rotation = 270.00`)** translating `3.3 V GPIO48` -> `V_SW` `RGB_DIN_5V` -> `330 Ω` `R_RGB` -> **OPSCO Optoelectronics `SK6812-B` (`C5380881`, `SMD5050-4P`, `Rotation = 0.00`)**—visually verified centered in JLCPCB 2D preview with **zero MSL-5 baking fee**. Also includes `33 Ω 0603` Basic **`R_SCK` (`C23140`)** on `GPIO12` before the 4-branch `SPI_SCK` star and **`22 kΩ 0603` Basic `R_GATE` (`C31850`)** (`4.5×` faster USB hot-unplug gate bleed, `τ = 222 ms` open-circuit).
- **Economic PCBA `J_CONSOLE` Exclusion Still Applies:** `J_USB` (`C165948`) is SMD-reflowable while the `2 × 10` `J_CONSOLE` header (`C124375`) is excluded from JLCPCB BOM/CPL (`HAND-SOLDER` silkscreen), so you only hand-solder `J_CONSOLE` if repurposing a spare `main_controller` for a dashboard instead of using `ESP32-S3-DevKitC-1`.

---

## 3. 2-Rig Dashboard Cost Optimization (`ESP32-S3-DevKitC-1` + `console_devkit_cradle_QTY1.step`)

For 2-rig builds (or any budget build), **each Side Console V3 dashboard needs NO custom PCB**:
- Mount an off-the-shelf **`ESP32-S3-DevKitC-1`** (`N8R8` or `N16R8` — **avoid `N8R2`!** `~C$12–C$15` ea = `~C$28` for 2 rigs) **zip-tie mounted through the cradle's `4× 5.0 × 2.4 mm` slots** into **`console_devkit_cradle_QTY1.step`** (`13.40 cm3`, `74.0 × 50.0 × 11.0 mm`, Folder 3, zero snap clips — fits all official & clone DevKitC-1 lengths), which bolts directly onto `console_housing`'s existing `62.0 × 42.0 mm` M3 floor standoffs at `Z = 12.0 mm`.
- **Saves `~C$65–C$100`:** Keeps your `main_controller` order at a single batch of **5 boards** (4 joysticks + 1 spare) instead of jumping to 10 boards.
- **1:1 Pin Parity (Zero Firmware Changes):** Uses the exact same GPIOs as `main_controller`. Plug the `PCF8574` (`0x20`, `100 kHz` I2C), `B10K` lever pots (`GPIO2`, `GPIO5` `ADC1_CH4` off `GPIO3` JTAG strapping pin; **CRITICAL: tie unused `GPIO4` `POT3` to `GND`**), and `EC11` encoder (`GPIO38/39/40`) straight onto the matching DevKit pins.
- **`DevKitC-1` Quirks & Setup Controls:**
  - **No `SW_CFG` (`GPIO21`) button on DevKitC-1:** To open Setup (`HeavySim-Setup`) or start pairing, **hold `START` while plugging in USB-C** (`Boot-Hold Setup` -> click **Pair Wireless Link**), tap **`PAIR`** on the 7" touchscreen (display side), or type `PAIR` in Serial CLI (`115200` baud)—or optionally add a momentary `GPIO21–GND` button.
  - **Board revision LED & I2C pull-ups:** `DevKitC-1 v1.1` puts its onboard RGB LED on `GPIO38` (`ENC1_A`, harmless for the encoder input—or ignore/cut the onboard RGB jumper) vs. `v1.0` on `GPIO48`; and unlike `main_controller`, a bare `DevKitC-1` relies on the **`PCF8574` breakout board's on-board I2C pull-up resistors** (verify your breakout includes them!).
  - **CRITICAL USB-C Port Rule:** Plug the internal USB-C hub cable into the DevKit's **`USB`** (native USB-OTG) port—**NOT** the **`UART`** port! If first-time flashing via the **`USB` (OTG)** port isn't detected automatically, **hold `BOOT` + tap `RST`** to enter ROM bootloader mode. *(Reminder: the **Waveshare 7" screen** ALSO has both a `USB` and a `UART` port!)*

---

## 4. Process & Material CAD Folder Split (`42/42` Single-Solid Parts)

Every printable/orderable file in `cad/ORDER_AND_PRINT/` ends with `_QTY<N>` for **1 complete cockpit set** (double each number when ordering 2 sets):

- **Folder 1 — JLCPCB Required Mechanical Core (`1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/`, `10` `.step` files / `32` pcs, `203.70 cm3`/set):** High-load gimbal yokes, outer frames, removable magnet shaft stubs, keyed cam couplers, cams, cam arms, `thumb_roller_wheel` bearing drums, `index_trigger`, and `console_lever_arm`. **1 single drag-and-drop JLCPCB upload** (`SLS(Nylon)` -> `3201PA-F Nylon` -> `Grayish Black`, **Thread:** `No`, **Package Box:** `With JLC3DP Logo`, **Customs:** `Plastic Enclosure -HS Code 392690`). *(Why `3201PA-F SLS`? `MJF` adds ~+48% cost for near-identical strength; `BJ Metal`/`WJP Resin` add steep cost with zero benefit. Or print flat at home in `PA-CF`/`PETG-CF` @ `100%` infill / `5` walls.)*
- **Folder 2 — Smooth Knobs & Caps (`2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/`, `4` `.step` files / `10` pcs, `24.22 cm3`/set):** `thumb_button_cap_QTY6.step`, `console_lever_knob_QTY2.step`, `console_cat_dial_knob_QTY1.step`, `console_ignition_wing_knob_QTY1.step`. Order in silky JLCPCB **SLA Resin** (`Imagine Black` / `9000R`, select **`Surface Finish: No`** on `thumb_button_cap` `< 1 cm3`; strictly zero-load knobs only) or print at home `@ 0.12 mm`.
- **Folder 3 — Home Rigid Grips & Enclosures (`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/`, `22` `.step` files in 3 subfolders `<= 10`/folder, `2007.14 cm3`/set total):**
  - `Grips_ASA_or_PETG-CF_4_Files/` (`4` `.step` files, `219.80 cm3`/set): `158 mm` Engcon split grip shells (`*_QTY1.step` w/ built-in `10.0 × 3.4 mm` lower-palm haptic motor cradle, widened trigger slot & deeper button collar overtravel) printed in **Matte ASA or PETG-CF** (`~C$85/set` cheaper than SLS Nylon, pairs with Folder 4 `75A TPU` pads).
  - `Housings_and_Console_Batch_1_of_2..2_of_2/` (`10 + 8` `.step` files, `1787.34 cm3`/set): Gimbal housings (raised `-X` tower arch `Z = 87.5..91.5 mm` & legs at `|Y| = 34..42 mm`), dust covers, `324 × 140 mm` `console_housing_QTY1.step`, 2-piece clamshell lid, 3 modular faceplates (incl. `console_faceplate_left` `16.79 cm3` w/ `64.0 mm` `±45°` lever slots), rear I/O plate, `240 mm` desk-edge lip, rear port plugs, `QTY2` battery holsters, and optional **`console_devkit_cradle_QTY1.step`** (`13.40 cm3`, `74.0 × 50.0 × 11.0 mm`) printed in **Matte Black PETG or ASA** (`>= 5` perimeters)—saving **`~$250–400` (`~C$345–C$550`) per cockpit** vs. commercial SLS.
  - **Bed Size & Wired-Only Trim Notes:** `console_housing` (`324.0 × 140.0 × 94.6 mm`) fits flat on a **`350 mm` bed** (e.g., Voron 350); all other parts fit flat on `250–300 mm` beds (angle `console_desk_edge_lip` diagonally on `250 mm` beds). For **Day-1 wired-only** sticks, skip `battery_holster_*_QTY2.step` / `battery_mount_4040_clip_QTY2.step` / `usb_dongle_case_*_QTY1.step` and snap `gimbal_wireless_port_plug_QTY2.step` into the rear `9.0 × 7.0 mm` stick slots.
- **Folder 4 — Home Soft `75A–85A` TPU Comfort Pads (`4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/`, `4` `.stl` + notes, `23.02 cm3`/set):** Optional glue-free palm/finger pads (`*_QTY1.stl`).
- **Folder 5 — Home Fit Tests (`5_PRINT_AT_HOME_FIRST_FIT_TESTS/`, `2` `.stl`, `155.56 cm3`):** Print `tolerance_test_block_QTY1.stl` (`48.96 cm3`) and `grip_fit_test_left_QTY1.stl` (`106.59 cm3`) first before ordering SLS parts.
- **Folder 6 — Optional Metal Laser-Cut Upgrades (`6_OPTIONAL_METAL_LASER_CUT_5MM_DXF/`, `3` `.dxf` + `3` `.step` + notes):** Optional `5.0 mm` Stainless Steel or 6061 Aluminum cam/arm upgrades (`*_5mm_QTY4.dxf`).

---

## 5. Non-PCB Hardware & Console Sourcing Summary (Per 1 Set)

| Subsystem | 1-Set Est. (C$ / USD) | 2-Set Est. (C$ / USD) | Critical Sourcing Rules (Do Not Substitute!) |
| :--- | :---: | :---: | :--- |
| **Waveshare 7" Display + Internal 4-Port USB-C Hub + `4×` Bulkheads + Cables** | `C$115.00` *(~$83 USD)* | `C$231.00` *(~$167 USD)* | Exact `Waveshare ESP32-S3-Touch-LCD-7` (standard `800×480`, `345-nit`, `8MB Flash / 8MB PSRAM` — `16MB` is only on the dimmer `235-nit` `7B` model); compact `5V/3A` hub **with isolated external `5V-PWR` input (diode-protected) if using `5V-PWR` port**; `4×` `22.0 mm` M3-flange USB-C pigtails (`L-CHG \| PC-LINK \| 5V-PWR \| R-CHG`); external `5V/3A` power brick extra if PC USB-C < 3 A. |
| **Bearings, Diametric Magnets, Springs, `40×36 mm` Hinges, Zip Ties & Fastener Kits** | `C$106.45` *(~$77 USD)* | `C$212.90` *(~$154 USD)* | **Flanged** `F608-2RS` & `F683ZZ` only; **DIAMETRICALLY ("radially magnetized") `6.0 × 2.5 mm` N52** discs; **Magnet Touch Test for "Stainless" Screws** (`304`/`18-8` can still be slightly magnetic—only brass, nylon, or true non-magnetic `316` stainless allowed for `M2.5 × 6 mm`, `M3 × 22 mm`, `M3 × 10 mm` near `MT6701`!); `M5 nyloc` + `M5 washer` for `cam_arm` & hinges; `M4 × 10 mm` nylon-tipped dry-clutch screw; `M3 × 18–20 mm` + `M3` nyloc (or `3 mm` dowel) for trigger; `4" / 2.5 mm` zip ties; `2×` `40 × 36 mm` M5 hinges. |
| **Grip Switches, JST Harnesses, `2×` `21700` Cells & Side Console V3 Controls** | `C$88.40` *(~$64 USD)* | `C$176.80` *(~$128 USD)* | **Protected `21700` cells only** (`<= 75.0 × 21.7 mm`, sticks only—skip for Day-1 wired); **`19 mm` START pushbutton `3.3V / 5V` LED ONLY — DO NOT buy `12V`/`24V` variants, include `220 Ω` resistor**; `12 mm` flat-paddle toggles (`<= 15 mm` tall) for `>= 7.0 mm` lid clearance; `6 mm` D-shaft `B10K` pots, `EC11`, and `OFF-ACC-ON` selector; `PCF8574` (`0x20`). |

- **Dual-Set Multiplayer Pairing & Equal Scale:** Both Set 1 and Set 2 use 100% identical CAD dimensions. Because `unit_console` (and optional `dongle_rx`) locks to its paired MAC addresses in flash NVS, two full cockpits run side-by-side in the same room with zero interference. Pair Set 1 while Set 2 is powered down, then pair Set 2.
- **Optional Grip Haptic Readiness (`$0.00` Baseline Cost):** Every `grip_control_pcb` includes `4` unpopulated `HAPTIC` pads (`3V3 / GND / SDA / SCL`) and every `grip_left_back`/`grip_right_back` molds a `10.0 × 3.4 mm` lower-palm coin-motor cradle (`>= 50.0 mm` from thumb-roller magnets) at `$0.00` extra baseline cost. If adding haptics later, source **ONE `10.0 × 3.4 mm` LRA/ERM coin motor + `DRV2605L` I2C (`0x5A`) breakout per grip** (fixed `0x5A` address + LRA resonance tracking). Note candidly that Farming/Construction sims do not send native DirectInput rumble (requires an optional PC bridge for telemetry, or local center-tick / Pinky Shift pulses in firmware), whereas a bolted **`Dayton TT25`** chair bass-shaker puck handles full-rig flight/heavy sim shake better.
