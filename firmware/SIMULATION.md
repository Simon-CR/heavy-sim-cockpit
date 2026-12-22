# Heavy-Sim Cockpit Wokwi Simulation Guide

Interactive hardware-in-the-loop (HIL) simulation for the ESP32-S3 firmware (`unit_console`, `unit_left`, and `unit_right`) using custom Wokwi WebAssembly chips in VS Code or on [wokwi.com](https://wokwi.com).

## 1. Custom Virtual Chips (`firmware/wokwi_chips/`)

- **`mt6701.chip.c` / `mt6701.chip.json`** — MagnTek `MT6701CT-STD` 14-bit magnetic encoder over `1 MHz` SPI Mode 1 (`SCK=GPIO12` via `33 Ω R_SCK`, `MISO=GPIO13`, `CS_X=GPIO10`, `CS_Y=GPIO9`). Emits 24-bit SSI/SPI frames (`[14-bit angle | 4-bit mag status | 6-bit CRC6 poly x^6+x+1]`) bit-identical to `cockpit_core`.
  - **`angleDeg` (`0..360°`, step `0.1°`)**: Sets shaft angle (`180.0°` = `8192` gimbal center; `0.0°` emits `0x000000UL`, decoded as valid `0°`).
  - **`magStatus` (`0..2`)**: `0 = Optimal`, `1 = Weak (Mg0 -> 35% health)`, `2 = TooStrong (Mg1 -> 55% health)`.
- **`pcf8574.chip.c` / `pcf8574.chip.json`** — `PCF8574T` I2C I/O expander at `100 kHz` (Standard-mode rating) and 7-bit address `0x20` (`SDA=GPIO17`, `SCL=GPIO18`). Exposes `SW0..SW7` active-low toggles (`0 = Released / High`, `1 = Pressed / Pulled Low`) plus physical `P0..P7` pins.

## 2. Included Diagrams

- **`firmware/diagram.json` (`unit_console`)**:
  - `pcf_console` (`0x20`) on `100 kHz` `I2C SDA=17 / SCL=18` with `4.7k` pull-ups + physical `START` button (`P1 / SW1`)
  - 2x analog lever pots (`Throttle` on `GPIO2`, `Aux Lever 1` on `GPIO5` `ADC1_CH4`, off `GPIO3` JTAG strapping pin)
  - `EC11` CAT dial (`CLK=38`, `DT=39`, `SW=40`)
  - `CONFIG / OTA` button (`GPIO21`), `WS2812B` RGB LED (`GPIO48`), UART0 serial monitor
- **`firmware/diagram_stick.json` (`unit_left` / `unit_right`)**:
  - 2x `MT6701` gimbal sensors (`mt_x` on `CS=10`, `mt_y` on `CS=9`, shared `SCK=12 / MISO=13`)
  - 1x `PCF8574` grip expander (`0x20`) on `I2C SDA=17 / SCL=18` with `4.7k` pull-ups
  - `CONFIG / PAIR` button (`GPIO21`), `WS2812B` RGB LED (`GPIO48`), UART0 serial monitor

## 3. Running Locally in VS Code

1. **Build the custom chip WASM binaries** (requires `wokwi-cli`):
   ```bash
   cd firmware/wokwi_chips
   wokwi-cli chip compile mt6701.chip.c -o mt6701.chip.wasm
   wokwi-cli chip compile pcf8574.chip.c -o pcf8574.chip.wasm
   ```
2. **Build the target firmware environment** (`unit_console` by default, or `unit_left` / `unit_right`):
   ```bash
   pio run -d firmware -e unit_console
   ```
3. **Launch Wokwi in VS Code**:
   - Ensure the **Wokwi Simulator** extension is installed.
   - Open `firmware/diagram.json` and run **`Wokwi: Start Simulator`** (`F1`).
4. **Switching to Joystick Gimbal Simulation (`diagram_stick.json`)**:
   - Build `pio run -d firmware -e unit_left`.
   - Temporarily point `firmware/wokwi.toml` to `.pio/build/unit_left/firmware.bin` / `.elf` and `diagram = "diagram_stick.json"` (or invoke `wokwi-cli firmware --diagram-file firmware/diagram_stick.json`).

## 4. Running in the Browser on wokwi.com

1. Open a new **ESP32-S3** project on `wokwi.com`.
2. In the **Custom Chips** tab, add two chips named `mt6701` and `pcf8574`, pasting `mt6701.chip.json` + `mt6701.chip.c` and `pcf8574.chip.json` + `pcf8574.chip.c` (`wokwi.com` compiles `.c` to `.wasm` automatically in-browser).
3. Replace `diagram.json` with either `firmware/diagram.json` or `firmware/diagram_stick.json` and upload the compiled PlatformIO `firmware.bin`.

## 5. Interactive Verification Checklist

- **Gimbal & Magnet Health (`diagram_stick.json`)**: Sweep `mt_x` / `mt_y` `angleDeg` across `0°..360°`; set `magStatus = 1` or `2` and confirm the status RGB LED switches to the terracotta-red `LED_WARN_MAG` blink.
- **Grip Pinky Shift (`diagram_stick.json`)**: Toggle `SW0..SW3` with `SW4` (`0` vs `1`) on `pcf_grip` to test shifted button layer mapping.
- **Console Boot-Hold Config (`diagram.json`)**: Hold `btn_start` (or set `pcf_console` `SW1=1`) or hold `btn_cfg` (`GPIO21`) during boot to trigger `[BOOT] Setup mode active`.
- **Parity Self-Test (Host)**: Run the native C++ parity suite against `cockpit_core` (`firmware/wokwi_chips/test_wokwi_chips.cpp`) to verify bit-exact 24-bit CRC6 across all 16,384 angles (`0x000000UL` valid exact-`0°`) and PCF8574 active-low I2C behavior, plus `cd firmware && pio test -e native` (`25` unit tests).

## 6. Firmware & Bus Hardening Summary

- **`100 kHz` I2C (`PCF8574T`):** Matches the `NXP PCF8574T` Standard-mode `100 kHz` rating across the `220 mm` grip shaft cable.
- **`1 MHz` SPI (`MT6701`):** Clean signal integrity over the `220 mm` hollow shaft harness (paired with `33 Ω R_SCK` series damping on `main_controller` `GPIO12`).
- **`0x000000UL` Exact-`0°` Decode & 5-Frame Glitch Hold:** `mt6701_decode_frame()` treats `0x000000UL` (`angle14 = 0`, `mg = 0`, `CRC6 = 0`) as a valid `0°` reading; only `0xFFFFFFUL` (disconnected floating MISO) or `> 5` consecutive CRC errors fail, holding the last valid reading through transient glitches.
- **`>= 4.35 V` Software USB/Charging Detection (`is_usb_rail_mv`):** Detects `>= 4350 mV` on `BATT_ADC` (`GPIO1`) so sticks plugged into charge-only `5 V` bricks or Console `L-CHG` / `R-CHG` remain awake instead of entering battery idle deep sleep.
