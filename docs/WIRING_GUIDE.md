# Wiring & Cable Harness Guide (`heavy-sim-cockpit` v1.0)

This cockpit is built around **zero wire spaghetti**: internal stick sensors and grips snap together with keyed `JST-GH` (`1.25 mm` pitch) and `JST-PH` (`2.0 mm` pitch) leads, while the **Symmetric Side Console V3** routes power, charging, and data cleanly through a modular 4-port rear USB-C bay (`L-CHG | PC-LINK | 5V-PWR | R-CHG`).

---

## 1. Quick System Wiring Overview

| Module | Main Electronics | Inputs & Sensors Connected | Power & Data Connection |
| :--- | :--- | :--- | :--- |
| **Left Stick (`unit_left`)** | `main_controller` | `2×` gimbal `mt6701_sensor_pod` + `1× grip_control_pcb` (`2×` roller pods + `5×` grip switches) | Protected `21700` cell (`JST-PH`) + wireless `ESP-NOW` (charges/plays via rear `L-CHG`) |
| **Right Stick (`unit_right`)** | `main_controller` | `2×` gimbal `mt6701_sensor_pod` + `1× grip_control_pcb` (`2×` roller pods + `5×` grip switches) | Protected `21700` cell (`JST-PH`) + wireless `ESP-NOW` (charges/plays via rear `R-CHG`) |
| **Symmetric Side Console V3 (`unit_console`)** | **`ESP32-S3-DevKitC-1`** (`N8R8`/`N16R8`, zip-tie mounted in `console_devkit_cradle_QTY1.step`) OR `main_controller` + Internal 4-Port USB-C Hub | Direct DevKit pin headers (or hand-soldered `J_CONSOLE` 2×10 header) -> `2× B10K` lever pots (`THR`/`AUX`, tie `GPIO4` `POT3` to `GND`) + `1× EC11` (`CAT RPM`) + `1× PCF8574` (`0x20`) for `8` panel switch lines | **USB-C 5V only (NO battery!)** via internal Hub Port 1 (**CRITICAL: use DevKit `USB` OTG port, NOT `UART`**) -> 1 upstream cable on `PC-LINK` |
| **7" Cab Monitor (`console_display_7in`)** | Commercial `Waveshare ESP32-S3-Touch-LCD-7` | Integrated `800×480` RGB IPS + GT911 capacitive touch inside the 2-piece hinged clamshell lid | **USB-C 5V power** via Hub Port 2 through rear lid hinge notch + wireless `ESP-NOW` to Console Hub |
| **Standalone Sticks-Only / Optional Dongle (`dongle_rx`)** | `unit_left`/`unit_right` directly (USB-C or BLE) OR `C$10` `Seeed XIAO ESP32-S3` | None (sticks work 100% standalone without dashboard via USB-C `0x4855`/`0x4856`, PC Bluetooth BLE, or `250 Hz` ESP-NOW `dongle_rx` w/ 1-click dashboard re-pairing later) | Direct USB-C / BLE / PC Host USB-C 5V |

---

## 2. Side Console V3 Modular Rear USB-C Bay & `5V / 3A` Power Budget

The `324 × 140 mm` Side Console V3 mounts `main_controller` centrally on the floor (`Z = 12.0 mm` standoffs), leaving **`39 mm` of clean open space** between the PCB and the rear `192.6 × 36.6 mm` modular I/O cartridge (`console_rear_io_plate`). Four symmetrical female USB-C bulkheads bolt straight onto the cartridge (`22.0 mm` M3 pitch):

```text
  Left Stick USB-C    PC Host 5V/3A      Optional Ext 5V/3A    Right Stick USB-C
         │                  │                     │                    │
         ▼                  ▼                     ▼                    ▼
  ┌───────────┬────────────┬─────────────┬────────────┐
  │  L-CHG    │  PC-LINK   │   5V-PWR    │   R-CHG    │  (console_rear_io_plate)
  │ (X=-72)   │  (X=-24)   │   (X=+24)   │  (X=+72)   │
  └─────┬─────┴──────┬─────┴──────┬──────┴─────┬──────┘
        │            │            │            │
        │            ▼            ▼            │
        │     ┌─────────────────────────┐      │
        │     │ Internal 4-Port USB-C   │      │
        │     │ 3.0 Hub (5V/3A Rated)   │      │
        │     └──┬─────────┬─────────┬──┘      │
        │        │         │         │         │
        ▼        ▼         ▼         ▼         ▼
    Hub Port 3  Port 1   Port 2   Hub Port 4 ──┘
              main_ctrl Waveshare
               (J_USB)  7" Display (via rear 14x6.5mm hinge notch)
             (3x HID+CLI)
```

- **`PC-LINK` (`X = -24.0 mm`) -> Internal Hub Upstream:** Connects the Side Console to your PC with a single `5V / 3A` USB-C data+power cable.
- **Hub Port 1 -> `ESP32-S3-DevKitC-1` (`USB` port) or `main_controller` (`J_USB`):** Connect with a short `15–20 cm` flexible/90° USB-C data+power cable. **CRITICAL for `ESP32-S3-DevKitC-1`: plug into the port labeled `USB` (native USB-OTG), NOT `UART`!** (If first-time flashing via the `USB` OTG port isn't detected automatically, **hold `BOOT` + tap `RST`**.) Carries all 3 Windows HID controllers (`HeavySim Left Stick`, `HeavySim Right Stick`, `HeavySim Side Console`) plus the `115200` baud USB-CDC Serial CLI (`PAIR`, `STATUS`, `TEL`).
- **Hub Port 2 -> `Waveshare ESP32-S3-Touch-LCD-7`:** Route a short, thin, flexible `15–20 cm` USB-C cable from Hub Port 2 up through the housing's rear tray notch (`X = 0`, behind the center faceplate) and into the lid's `14.0 × 6.5 mm` hinge power notch into the Waveshare **USB** port. *(Reminder: the **Waveshare 7" screen ALSO has both a `USB` and a `UART` port**—flash via `UART` or `USB` with `BOOT`+`RST`, then run `5V` power from Hub Port 2 cleanly into `USB`.)* Leave a small relaxed loop across the hinge line so opening the lid from `0°` to `144°` never pinches or pulls the plug. *(After flashing once, the 7" monitor only needs `5V` power because it exchanges live switches and telemetry wirelessly over `ESP-NOW`.)*
- **`L-CHG` (`X = -72.0 mm`) & `R-CHG` (`X = +72.0 mm`) -> Hub Ports 3 & 4:** Plug two female USB-C bulkhead pigtails into the outer cartridge slots so both wireless sticks can plug straight into the back of the Side Console to charge or play wired.
- **`5V-PWR` (`X = +24.0 mm`):** Dedicated external `5V / 3A` USB-C power-injection bulkhead. If your PC only has a standard `0.9 A` USB-A port on `PC-LINK`, use a **compact hub with an isolated external `5V-PWR` input (diode-protected)** wired to `5V-PWR` and plug a `5V / 3A` wall adapter (extra, not in `BOM.csv`) there. *(Safety note: never tie two non-isolated 5V power supplies directly together; if your PC USB-C port already provides `5V / 3A`, leave `5V-PWR` unpowered or capped as a spare.)*

> [!IMPORTANT]
> **Why `5V / 3A` (15 W) Matters:**
> - **Combined Peak Load (~2.0 A continuous / ~2.5 A peak):** Waveshare 7" backlight & ESP32-S3 (`~0.60 A`) + Console `main_controller` (`~0.25 A`) + Hub IC (`~0.15 A`) + Left Stick charging (`0.50 A`) + Right Stick charging (`0.50 A`) = **`~2.0 A`**.
> - A standard PC USB-A 3.0 port only supplies `0.9 A`, which causes the 7" backlight to flicker or reset when charging both sticks at once.
> - **Rule:** Use a PC USB-C port rated for **`5V / 3A`** on `PC-LINK`, OR power the hub through a dedicated **`5V / 3A`** supply on `5V-PWR`.

---

## 3. Left & Right Stick Harnesses (Zero-Spaghetti Snap-In)

Every `JST-GH` and `JST-PH` socket across all 3 PCBs carries a clear **Pin-1 white silkscreen marker** (`1:+3V3` on JST-GH headers and `1:+` / `2:-` on `J_BAT`). Always double-check Pin 1 orientation before snapping plugs home.

### 3.1 Gimbal Base Sensors (`J_ENC_X` and `J_ENC_Y`)
Use **two `120 mm` `JST-GH 5-pin` pre-crimped silicone cables** (1-to-1 straight-through):
- Plug `J_ENC_X` on `main_controller` -> `J1` on the **X-axis `mt6701_sensor_pod`** (`+X` housing U-arm).
- Plug `J_ENC_Y` on `main_controller` -> `J1` on the **Y-axis `mt6701_sensor_pod`** (`+Y` outer frame U-arm; leave a ~40 mm gentle slack loop so the outer frame pivots `±20°` freely).
- *(Hardware note: Every `mt6701_sensor_pod` pulls `MT6701` Pin 2 `MODE` HIGH to `+3V3` via a pre-populated `10 kΩ` resistor `R1` for 14-bit SPI/SSI mode.)*

| Pin | Signal | Wire Color (Typical) | Description |
| :---: | :--- | :--- | :--- |
| **1** | `3V3` | Red | Regulated `3.3 V` power (matches `1:+3V3` silkscreen) |
| **2** | `GND` | Black | Ground |
| **3** | `SCK` | Yellow | `1 MHz` SPI clock (`GPIO12` via `33 Ω R_SCK` damping) |
| **4** | `MISO` | Green | `MT6701` data out (`GPIO13`) |
| **5** | `CSN` | Blue | Chip select (`GPIO10` for X, `GPIO9` for Y) |

### 3.2 Hollow Shaft Cable (`J_GRIP` -> `grip_control_pcb`)
Use **one `220 mm` `JST-GH 8-pin` ultra-flexible `30 AWG` silicone cable**:
1. Feed the unplugged end **upward** from inside the gimbal base, through the `10.0 mm` hollow bore of `gimbal_inner_yoke`, and into the grip cavity before closing the shells.
2. Leave a relaxed U-loop below `gimbal_inner_yoke` so `±20°` X/Y motion never pulls the connector taut.
3. Plug into `J_GRIP` on `main_controller` and `J_SHAFT` on `grip_control_pcb` (aligning Pin 1 to `1:+3V3` on both boards).

| Pin | Signal | Connects To |
| :---: | :--- | :--- |
| **1** | `3V3` | `grip_control_pcb` `3.3 V` rail (`PCF8574T` + both thumb rollers) |
| **2** | `GND` | Ground |
| **3** | `SCK` | Shared `1 MHz` SPI clock (`GPIO12` via `33 Ω R_SCK`) |
| **4** | `MISO` | Shared SPI data (`GPIO13`) |
| **5** | `CS_R1` | Roller 1 Chip Select (`GPIO8` — Tilt / Rotate primary roller) |
| **6** | `CS_R2` | Roller 2 Chip Select (`GPIO7` — Grapple / Aux secondary roller) |
| **7** | `SDA` | `100 kHz` I2C Data (`GPIO17` -> `PCF8574T` `0x20`) |
| **8** | `SCL` | `100 kHz` I2C Clock (`GPIO18` -> `PCF8574T` `0x20`) |

### 3.3 Inside the `158 mm` Engcon Grip (`grip_control_pcb`)
- **Thumb Rollers (`J_R1`, `J_R2`):** Two **`70 mm` `JST-GH 5-pin`** cables connect `J_R1` and `J_R2` on `grip_control_pcb` to the two `mt6701_sensor_pod` boards seated behind Roller 1 and Roller 2.
- **Grip Switches (`SW1..SW5`, `JST-GH 2-pin` `100 mm` leads):** Wire each switch across Pins 1 & 2 of `J_SW1..J_SW5` (active-low to `GND`; `10 kΩ` pull-ups are on `grip_control_pcb`):
  - `SW1` (`PCF8574 P0`, Button 1 / Shifted Button 5) — Top-right thumb button
  - `SW2` (`PCF8574 P1`, Button 2 / Shifted Button 6) — Mid-right thumb button
  - `SW3` (`PCF8574 P2`, Button 3 / Shifted Button 7) — Lower-left thumb button
  - `SW4` (`PCF8574 P3`, Button 4 / Shifted Button 8) — Front index trigger microswitch
  - `SW5` (`PCF8574 P4`, **Pinky Shift Layer**) — Holding `SW5` shifts `SW1..SW4` to Windows Buttons `5..8`
- **Non-Ferrous Hardware Rule (Magnet Touch Test):** Fasten all `mt6701_sensor_pod` boards, `grip_control_pcb`, `thumb_roller_wheel` axles (`M3 × 22 mm`), and `gimbal_magnet_shaft_stub` screws (`M3 × 10 mm`) using **non-ferrous (brass, nylon, or true non-magnetic 316 stainless)** hardware only. **Run a Magnet Touch Test on any "stainless" screws before assembly**: `304`/`18-8` stainless can still be slightly magnetic—only brass, nylon, or true non-magnetic `316` stainless is allowed near `MT6701`! Keep carbon steel bolts and springs `>= 15.0 mm` from all magnets.
- **Optional Grip Haptics (`HAPTIC` Pads — `$0.00` Built-In Readiness):**
  - `grip_control_pcb` provides **4 unpopulated `1.2 mm` SMD solder pads** labeled **`HAPTIC` (`3V3 / GND / SDA / SCL`)** (`TP_H_3V3`, `TP_H_GND`, `TP_H_SDA`, `TP_H_SCL`) at `2.54 mm` pitch (excluded from JLCPCB BOM/CPL for `$0.00` extra PCBA cost, preserving `17` SMT parts).
  - Inside `grip_left_back` / `grip_right_back`, a molded lower-palm retention cradle (`OD = 14.6 mm`, `ID = 10.6 mm`, depth `3.6 mm`, `3.5 mm` `+Z` wire notch, at `XZ = (-2.5, 32.0)` / `(+2.5, 32.0)`) holds **one optional `10.0 × 3.4 mm` LRA/ERM coin motor** driven by a **`DRV2605L` I2C (`0x5A`) breakout** (`77.35 / 91.59 mm >= 50.0 mm` clear of thumb-roller magnets, `0` internal collisions). Solder `3V3`, `GND`, `SDA`, `SCL` to the `HAPTIC` pads and route the coin motor leads up through the `3.5 mm` `+Z` wire notch.
  - **Candid Hardware & Sim Note:** Farming and Construction sims do not send native DirectInput rumble (an optional PC bridge is needed for game telemetry; out-of-the-box firmware or future v1.1 can pulse local center ticks and Pinky Shift). Use **ONE `10 mm` LRA per grip** (fixed `0x5A` address + auto-resonance tracking), or bolt a `Dayton TT25` chair bass-shaker puck under your seat for flight/heavy sim shake.

---

## 4. Symmetric Side Console V3 Wiring (`ESP32-S3-DevKitC-1` or `J_CONSOLE`)

For **2-rig or budget builds**, skip ordering extra `main_controller` boards and **zip-tie mount** an off-the-shelf **`ESP32-S3-DevKitC-1`** (`N8R8` or `N16R8` — **avoid `N8R2`!** `~C$12–C$15` ea) **through the cradle's `4× 5.0 × 2.4 mm` slots** (`console_devkit_cradle_QTY1.step`, zero snap clips — fits all official & clone DevKitC-1 lengths) bolted onto the `62.0 × 42.0 mm` M3 `console_housing` standoffs (`Z = 12.0 mm`)—saving **`~C$65–C$100`** by keeping `main_controller` at 5 boards total (4 sticks + 1 spare). It shares **1:1 GPIO parity** with `main_controller` with **zero firmware changes**: simply wire the `PCF8574` module (`0x20`), `B10K` pots, and `EC11` encoder straight to the matching DevKit pin labels below, and **plug the internal hub USB-C cable into the DevKit's `USB` (OTG) port, NOT `UART`**.

> [!IMPORTANT]
> **`ESP32-S3-DevKitC-1` Setup, Pairing & Hardware Quirks:**
> - **CRITICAL — Tie `GPIO4` (`POT3`) to `GND`:** Never leave `GPIO4` floating on a 2-lever build, or `AUX LEVER 2` (`Ry`) will jitter across the 7" display and Windows HID!
> - **No `SW_CFG` (`GPIO21`) Button on `DevKitC-1`:** To enter Setup/Pairing on a DevKitC-1 dashboard, **hold `START` while plugging in USB-C** (`Boot-Hold Setup`, opens `HeavySim-Setup` -> click **Pair Wireless Link**), tap **`PAIR`** on the 7" touchscreen (for the display side), or type `PAIR` in Serial CLI (`115200` baud)—or optionally wire a momentary pushbutton between `GPIO21` and `GND`.
> - **Two `DevKitC-1` Hardware Quirks:** **(1)** `DevKitC-1 v1.1` places its onboard RGB LED on **`GPIO38`** (`ENC1_A`, harmless for the encoder input—or ignore/disable the onboard RGB jumper if needed) vs. `v1.0` on **`GPIO48`**. **(2)** Unlike `main_controller` (which includes `4.7 kΩ` `R_SDA`/`R_SCL`), a bare `DevKitC-1` relies on the **`PCF8574` breakout board's on-board I2C pull-up resistors**—verify your breakout module includes them!
> - **First-Time Flashing (`USB` OTG vs. `UART`):** If first-time flashing via the DevKit's **`USB`** (OTG) port isn't detected automatically, **hold `BOOT` + tap `RST`**. *(Reminder: the **Waveshare 7" screen** ALSO has both a `USB` and a `UART` port.)*

### 4.1 `ESP32-S3-DevKitC-1` Pin-Label Wiring Table (`unit_console` Default)

| DevKitC-1 Pin Label | Function | Connects To | Critical Notes |
| :--- | :--- | :--- | :--- |
| **`2`** (`GPIO2`) | `POT1` (`THR`) | Left Wing **`THR` `B10K` pot wiper** | Outer lugs of both pots go to `3V3` and `GND` |
| **`5`** (`GPIO5`) | `POT2` (`AUX`) | Left Wing **`AUX` `B10K` pot wiper** | `ADC1_CH4` (off `GPIO3` JTAG strapping pin) |
| **`4`** (`GPIO4`) | `POT3` | **Tie directly to `GND`!** *(unless 3rd pot fitted)* | **CRITICAL:** prevents floating `AUX LEVER 2` (`Ry`) jitter |
| **`38`** (`GPIO38`) | `ENC1_A` | Center **`CAT RPM` `EC11`** Pin A (`CLK`) | `DevKitC-1 v1.1` shares `GPIO38` w/ onboard RGB LED (harmless) |
| **`39`** (`GPIO39`) | `ENC1_B` | Center **`CAT RPM` `EC11`** Pin B (`DT`) | `EC11` center `C` pin -> `GND` |
| **`40`** (`GPIO40`) | `ENC1_SW` | Center **`CAT RPM` `EC11`** Push (`SW`) | `SW` return -> `GND` |
| **`17`** (`GPIO17`) | `I2C_SDA` | **`PCF8574` (`0x20`) `SDA`** | Verify `PCF8574` breakout has on-board I2C pull-ups! |
| **`18`** (`GPIO18`) | `I2C_SCL` | **`PCF8574` (`0x20`) `SCL`** | `100 kHz` I2C (`NXP PCF8574T` Standard-mode rating) |
| **`3V3` / `GND`** | Power Rail | `B10K` outer lugs, `PCF8574` `VCC`/`GND`, `START` LED (`+ 220 Ω`), switch `GND` bus | **`19 mm` `START` LED must be `3.3V / 5V` ONLY** (do NOT use `12V`/`24V`) + `220 Ω` resistor |
| **`21`** (`GPIO21`, opt.) | `SW_CFG` | *(Optional)* Momentary button to `GND` | Not needed if using **hold `START` on boot** or Serial `PAIR` |

*(If repurposing a spare `main_controller` board instead, hand-solder the `2 × 10` `2.54 mm` `J_CONSOLE` pin header, LCSC `C124375`, which is excluded from JLCPCB SMT BOM/CPL via `HAND-SOLDER` silkscreen.)*

### 4.2 Exact `J_CONSOLE` 2×10 Header Pinout (`main_controller` Custom PCB Option)

| Odd Pin | Signal / GPIO | Connects To | Even Pin | Signal / GPIO | Connects To |
| :---: | :--- | :--- | :---: | :--- | :--- |
| **1** | `+3V3` | Potentiometer `+3.3 V` rail / LED anode | **2** | `+3V3` | `PCF8574` (`0x20`) `VCC` |
| **3** | `GND` | Potentiometer `GND` rail | **4** | `GND` | `PCF8574` (`0x20`) `GND` |
| **5** | `GPIO2` (`POT1`) | Left Wing **`THR` Lever** wiper | **6** | `GPIO5` (`POT2`) | Left Wing **`AUX` Lever** wiper (`ADC1_CH4`, off `GPIO3`) |
| **7** | `GPIO4` (`POT3`) | Optional 3rd pot *(tie to Pin 8 `GND` if unused)* | **8** | `GND` | Unused `POT3` tie-off / common `GND` |
| **9** | `GPIO38` (`ENC1_A`) | Center **`CAT RPM` EC11** Pin A (`CLK`) | **10** | `GPIO39` (`ENC1_B`) | Center **`CAT RPM` EC11** Pin B (`DT`) |
| **11** | `GPIO40` (`ENC1_SW`) | Center **`CAT RPM` EC11** Push (`SW`) | **12** | `GND` | `EC11` Common / `SW` return `GND` |
| **13** | `GPIO41` (`ENC2_A`) | Optional 2nd EC11 Pin A *(unused)* | **14** | `GPIO42` (`ENC2_B`) | Optional 2nd EC11 Pin B *(unused)* |
| **15** | `GPIO16` (`ENC2_SW`) | Optional 2nd EC11 Push *(off `GPIO45`)* | **16** | `GND` | Ground |
| **17** | `GPIO17` (`I2C_SDA`) | `PCF8574` (`0x20`) `SDA` *(4.7k pull-up on PCB)* | **18** | `GPIO18` (`I2C_SCL`) | `PCF8574` (`0x20`) `SCL` *(4.7k pull-up on PCB)* |
| **19** | `+3V3` | `START` button LED (`+ 220 Ω` resistor) | **20** | `GND` | `START` LED cathode / panel switch `GND` bus |

### 4.3 Left Lever Wing (`2×` Permanent `B10K` Friction Levers)
1. Wire the outer lugs of both `16 mm B10K` linear-taper pots to `3V3` (Pin 1) and `GND` (Pin 3).
2. Wire **`THR` (`X = -146 mm`, Hand Throttle)** wiper to **Pin 5 (`GPIO2`)**, and **`AUX` (`X = -120 mm`, Aux Lever 1)** wiper to **Pin 6 (`GPIO5`)** (`ADC1_CH4`, completely off the `GPIO3` JTAG strapping pin).
3. **Quiet Unused Channel Tip:** Because V3 uses 2 permanent levers on the Left Wing, bridge **Pin 7 (`GPIO4` / `POT3`) to Pin 8 (`GND`)** with a tiny jumper wire (or `10 kΩ` resistor) so the 3rd lever bar on the 7" display stays flat at `0%` instead of picking up floating electrical noise—unless you add an optional 3rd pot or foot pedal later.
4. *Direction check:* If pulling a lever back lowers its bar on the 7" monitor, swap its outer `3V3` and `GND` leads—or click **Invert** in `HeavySim-Setup`.

### 4.4 Center `EC11` `CAT RPM` Dial
Wire the `EC11` rotary encoder in the bottom-center tray (`X = 0, Y = -14 mm`) directly to `J_CONSOLE`:
- Encoder `A` -> **Pin 9 (`GPIO38`)** -> Windows Button `12` (CW step pulse)
- Encoder `B` -> **Pin 10 (`GPIO39`)** -> Windows Button `13` (CCW step pulse)
- Encoder `SW` -> **Pin 11 (`GPIO40`)** -> Windows Button `14` (Push-to-click)
- Encoder `C` (center ground pin) and `SW` return -> **Pin 12 (`GND`)**

### 4.5 `PCF8574` (`0x20`) Physical Switch Matrix (`Buttons 1..8`)
If using `main_controller`, it already includes **on-board `4.7 kΩ` I2C pull-up resistors (`R_SDA`, `R_SCL`)**; if using a bare **`ESP32-S3-DevKitC-1`**, verify your **`PCF8574` breakout board includes on-board I2C pull-ups** (driven at `100 kHz` per the `NXP PCF8574T` Standard-mode rating). Connect the `PCF8574` module (`A0 = A1 = A2 = GND` for address `0x20`) to `3V3`, `GND`, `SDA` (`GPIO17` / `Pin 17`), and `SCL` (`GPIO18` / `Pin 18`), and daisy-chain a common `GND` bus wire to one terminal (`COM`) of every switch on the Center Tray and Right Wing:

| `PCF8574` Pin | Windows Button | Console Control & Location | Wiring & Behavior Note |
| :---: | :---: | :--- | :--- |
| **`P0`** | **Button 1** | **Red Flip-Guard `MASTER`** *(Right Wing Top)* | Latching `ON-OFF` toggle (`COM` -> `GND`, `NO` -> `P0`). Keep Pulse-on-Toggle enabled. |
| **`P1`** | **Button 2** | **`19 mm` Green `START`** *(Center Top-Mid)* | Momentary NO contact (`GND` -> `P1`). **Must be on `P1`!** Holding at boot opens `HeavySim-Setup`. **Use `3.3V / 5V` LED ONLY (do NOT buy `12V`/`24V`)**, wiring `+` via a **`220 Ω` resistor** to `3V3` and `-` to `GND`. |
| **`P2`** | **Button 3** | **`40 mm` Mushroom `E-STOP`** *(Right Wing Bottom)* | Wire NO or NC contact to `GND` and `P2` (depending on whether your sim expects click-on-press or hold). |
| **`P3`** | **Button 4** | **`12 mm` Flat-Paddle `LIGHTS`** *(Center Bot-Left)* | Latching `ON-OFF` toggle (`GND` -> `P3`). Keep Pulse-on-Toggle enabled for Dirt Town / FarmSim. |
| **`P4`** | **Button 5** | **`12 mm` Flat-Paddle `3-WAY AUX` (Up)** *(Center Top-Right)* | Momentary `(ON)-OFF-(ON)` Throw 1 (`Center COM` -> `GND`, `Throw 1` -> `P4`). |
| **`P5`** | **Button 6** | **`12 mm` Flat-Paddle `3-WAY AUX` (Down)** *(Center Top-Right)* | Momentary `(ON)-OFF-(ON)` Throw 2 (`Throw 2` -> `P5`). |
| **`P6`** | **Button 7** | **`16 mm` Amber `QUICK`** *(Center Bot-Right)* | Momentary NO pushbutton (`GND` -> `P6`). |
| **`P7`** | **Button 8** | **`OFF-ACC-ON` Rotary Selector `IGN`** *(Center Top-Left)* | Connect `COM` -> `GND` and `ON` lug -> `P7` *(for a 1-board build; or add a 2nd `PCF8574` at `0x21` `P0` = Button 9 if you want separate `ACC` and `ON` outputs)*. |

- **Virtual Touchscreen Switches (`Buttons 18..29`):** All 12 large buttons on the 7" cab monitor transmit over `ESP-NOW` automatically—zero extra wires needed.
- **Tuning Pulse-on-Toggle:** Out of the box, firmware enables a `50 ms` tap pulse on Switches `1..8`. Open `HeavySim-Setup` -> **Side Console Pulse-on-Toggle** and leave latching toggles (`Switch 1` Master, `Switch 4` Lights, `Switch 8` Ign, and latching E-Stop if applicable) **checked**, while **unchecking** momentary buttons (`Switch 2` Start, `Switch 5/6` 3-Way momentary throws, `Switch 7` Quick) if your game uses press-and-hold actions.

---

## 5. UART0 Emergency Recovery Pads (`TP_TX0`, `TP_RX0`, `TP_GND`)

On the top face of `main_controller` (near the center, well clear of the PCB antenna keepout), three `1.2 mm` SMD gold test pads are labeled **`UART0` (`TX0 / RX0 / GND`)**. If you ever flash bad USB firmware that disables native USB-OTG (`GPIO19/20`), simply hold `SW_BOOT` while tapping `SW_RST`—or touch a 3.3V USB-TTL adapter to `TP_TX0` (`GPIO43`), `TP_RX0` (`GPIO44`), and `TP_GND` to recover cleanly without desoldering anything.

---

## 6. Battery Safety & Pre-Power Smoke Check

> [!CAUTION]
> **Lithium-Ion Battery Safety (Read Before Connecting)**
> - Install batteries **ONLY in `unit_left` and `unit_right` (2 cells per cockpit set)**. Leave `J_BAT` empty on `unit_console` (the Side Console runs strictly on USB-C `5V`).
> - Use **ONLY protected `21700` Li-Ion cells** with a built-in BMS/PCM protection PCB (`max 75.0 × 21.7 mm`, e.g., Keeppower / Vapcell / Nitecore `5000 mAh`). Never use unprotected bare vaping/power-tool cells!
> - **Verify polarity with a multimeter BEFORE plugging `J_BAT` into `main_controller`:** **Pin 1 = `VBAT+` (Red, matches `1:+` silkscreen)**, **Pin 2 = `GND` (Black, matches `2:-` silkscreen)**. Pre-crimped `JST-PH` leads frequently arrive wired backward!
> - Keep `SW_PWR` switched **OFF** during assembly. Because the `100k/100k` battery ADC divider, `AP2112K-3.3` LDO, `U_LVL` (`SN74LV1T34DBVR`), AND `SK6812-B` (`D_RGB`, `C5380881`) are all wired *after* `SW_PWR`, flipping `SW_PWR` OFF guarantees **`0 µA` off-state battery drain** (`22 kΩ R_GATE` `C31850` bleeds `VBUS` `4.5×` faster on USB hot-unplug, and `>= 4.35 V` software rail detection prevents idle sleep on charge-only `5 V` bricks or `L-CHG`/`R-CHG`).

### 30-Second Pre-Power Smoke Check
1. Set a multimeter to ohms/continuity across `3V3` and `GND` on each `main_controller`: confirm **no dead short** (`> 1 kΩ`).
2. Confirm both stick `J_BAT` `JST-PH` cables match Pin 1 (`+` Red) and Pin 2 (`-` Black).
3. **Power Side Console V3 First:** Plug `PC-LINK` into a `5V / 3A` USB-C port (or feed `5V / 3A` via `5V-PWR`). Confirm the Waveshare 7" monitor boots to the Grounded-Earth cab screen and Windows detects all 3 game controllers (`HeavySim Left Stick`, `HeavySim Right Stick`, `HeavySim Side Console`).
4. **Power Left & Right Sticks:** With USB-C unplugged and `SW_PWR` OFF, plug in each `21700` holster lead, flip `SW_PWR` ON, and confirm clean LED boot with zero heat or smell.
