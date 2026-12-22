# Engineering Lessons Learned & Design Mitigations

Before generating a single CAD file or PCB trace, we audited post-mortems from `r/HotasDIY` (Olukelo, Object-77b, custom magnetic gimbal builds), Engcon/SVAB tiltrotator grip builds, and `ESP32-S3` + `ESP-NOW` + `TinyUSB` Windows controller projects. Every recurring failure mode below is designed out of `heavy-sim-cockpit` v1.0.

---

## 1. Mechanical & 3D-Printed Gimbal Pitfalls

| Community Mistake | Consequence | Our Fix in `heavy-sim-cockpit` |
| :--- | :--- | :--- |
| Using flangeless bearings (`608`, `MR105`) in printed plastic | Bearings walk axially and wallow out bores within weeks, creating deadzone slop | **Flanged bearings everywhere** (`F608-2RS` on gimbal pivots, `F683ZZ` on thumb rollers) + printable `tolerance_test_block` first |
| Printing structural gimbals & cams in standard PLA | Cold-flow creep under spring load; stair-stepped FDM cam tracks feel crunchy | **JLCPCB SLS/MJF PA12 Nylon** for `gimbal_inner_yoke`, `gimbal_outer_frame`, `cam_arm`, cams, and `thumb_roller_wheel`; **PETG/ASA + 5 walls** for housings |
| Anchoring extension springs on printed plastic hooks | Hooks shear off along layer lines under cyclic digging loads | All springs hook onto **M3/M4 steel screws threaded into brass heat-set inserts** |
| Thick PVC wires routed down the stick shaft | Wires bind against gimbal throw and fatigue-break at the base | Single **30 AWG ultra-flexible silicone 8-pin `JST-GH` cable** routed down a `10 mm` hollow yoke shaft, backed by `PCF8574` I2C inside the grip |
| Printing full grips before verifying hand fit | Thumb rollers strain reach or palm rest misses wrist | Printable 45-minute **`grip_fit_test_left`** shell to verify reach before committing final prints |

## 2. Magnetic Encoder (`MT6701`) Pitfalls

| Community Mistake | Consequence | Our Fix in `heavy-sim-cockpit` |
| :--- | :--- | :--- |
| Carbon steel bolts/springs near the diametric magnet | Ferromagnetic distortion creates flat spots, nonlinearity, and sudden angle jumps | Carbon steel kept **`>= 15 mm`** from sensors; magnets sit in non-magnetic plastic cups; sensor pods mount with **brass / nylon / 316-SS M2.5 screws** |
| Guessing magnet air gap blindly | Weak field causes noisy jitter; zero gap crashes into the IC | `1.2 mm` nominal CAD air gap + **live magnetic field strength badge** in the Web Configurator UI |
| Using `AS5600` on I2C for multiple axes | Fixed factory I2C address requires multiplexers or noisy analog fallback | **`MT6701CT-STD` in SSI/SPI mode** (`14-bit`, `SPI_MODE1`, `~C$2.10` ea via JLCPCB Global Sourcing / LCSC / AliExpress, individual CS pins, zero bus conflicts) |

## 3. Electronics, `ESP32-S3` & Windows USB HID Pitfalls

| Community Mistake | Consequence | Our Fix in `heavy-sim-cockpit` |
| :--- | :--- | :--- |
| Packing 3 joysticks into 1 HID interface with Report IDs | Windows DirectInput merges them into 1 broken device and hits the 8-axis limit (we have 11 axes) | **`unit_console` Hub (and optional `dongle_rx`) exposes 3 separate TinyUSB HID interfaces (`CFG_TUD_HID_MULTI = 3`)** so Windows always sees 3 clean controllers in fixed order |
| Sending TinyUSB packets directly inside `ESP-NOW` RX callbacks | Radio interrupts and USB endpoint waits cause frame jitter or lockups | **FreeRTOS queue decoupling** RX from a steady `4 ms` (`250 Hz`) USB HID task |
| No wireless timeout watchdog | Dropping battery leaves boom/swing frozen at full deflection in-game | **`300 ms` per-unit stale-packet watchdog** automatically centers axes and releases buttons |
| Connecting encoders/buttons to `ESP32-S3` strapping pins (`GPIO45`) | Holding/pulling the pin at boot flips flash voltage and prevents booting | Moved Side Console Encoder 2 push off `GPIO45` onto **`GPIO16`**; zero strapping pins used for switches |
| Wiring battery divider directly to `VBAT+` | Constant parasitic drain slowly over-discharges stored Li-Ion packs | Voltage divider placed **after the physical slide power switch** (`0 µA` off-state drain) + required protected `21700` cell |
| Latching console toggle switches held down continuously | Games like Dirt Town / FarmSim expect momentary presses and lock out repeat inputs | Built-in **Pulse-on-Toggle** mode in firmware (configurable per switch in the Web Configurator) |
