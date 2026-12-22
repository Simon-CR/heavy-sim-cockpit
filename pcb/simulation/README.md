# main_controller Analog Power & Load-Sharing Simulation

SPICE and interactive CircuitJS models for the `heavy-sim-cockpit` `main_controller` power stage (`VBUS` 5 V USB-C, `D_USB` SS34, `Q_LS` AO3401A P-MOSFET load-sharing, `VBAT` 3.9 V Li-Ion cell, `SW_PWR` slide switch, `R_BAT1/2` 100k/100k ADC divider, `U_LDO` AP2112K-3.3, and `R_EN/C_EN` 10k/1 uF reset delay).

## Files

- **`power_load_sharing.cir`** — Standard ngspice / KiCad SPICE netlist matching `pcb/scripts/generate_all.py` component values and net names.
- **`verify_power_sim.py`** — Automated verifier (`ngspice` if available on `PATH`/WSL, otherwise exact coupled nonlinear Shockley-diode + AO3401A Shichman-Hodges + AP2112K-3.3 ODE nodal solver parsed directly from `power_load_sharing.cir`).
- **`power_load_sharing_falstad.txt`** — CircuitJS1 text netlist for live animated current-flow visualization in [falstad.com/circuit](https://www.falstad.com/circuit/circuitjs.html).

## Running Automated SPICE Verification

```bash
python pcb/simulation/verify_power_sim.py
```

Checks verified on every run:
1. **Zero Reverse Current on USB (`VBUS = 5 V`)**: `D_USB` conducts `V_SYS ~ 4.64 V`, `Q_LS` (`V_GS = +0.36 V`) is pinched off, and reverse current into `VBAT` is `< 0 nA` (only `-1 pA` reverse body-diode saturation).
2. **Seamless Hot-Unplug Switchover (`VBUS: 5 V -> 0 V`)**: `R_GATE = 22k` pulls `Q_LS` gate to `0 V`, conducting `300 mA` at `~53 mOhm` (`V_SYS >= 3.88 V >= 3.6 V`) with `0.00 mV` droop on `+3V3`.
3. **Off-State Drain (`SW_PWR = OFF`)**: Because `R_BAT1/2` (`100k/100k`), `U_LDO`, and `D_RGB` sit strictly downstream of `SW_PWR`, `V_SW = 0 V` and `I_VBAT < 1 uA`. *(Note: at elevated temperatures on physical hardware, `SS34` Schottky reverse leakage `I_R` and `MCP73831` standby reverse leakage bound true shelf life.)*
4. **`EN` Startup RC Delay**: `R_EN = 10k`, `C_EN = 1 uF` (`tau = 10.0 ms`) holds ESP32-S3 `EN` below `2.5 V` until `t ~ 14.3 ms`, safely after `+3V3` settles (`< 0.3 ms`).

## Hardware Design Note (Open-Circuit USB Unplug)

The SPICE test drives `VBUS` from `5 V -> 0 V` in `50 us` (active host discharge / load step). Under an **unloaded open-circuit** cable pull with a fully charged battery (`MCP73831` not charging), `C_CHG_IN` (`10 uF`) + `C_ESD` (`100 nF`) discharge 4.5x faster through `R_GATE` (`22k`, `tau = 222 ms`), while in normal operation `MCP73831` + `D_CHRG` (`~3 mA`) + charging load bleed `VBUS` even faster.

## Live Visual Simulation in Falstad

1. Open [falstad.com/circuit](https://www.falstad.com/circuit/circuitjs.html).
2. Choose **File -> Import From Text...**, paste the contents of `pcb/simulation/power_load_sharing_falstad.txt`, and click **OK**.
3. Toggle the **`USB PLUG (VBUS 5V)`** switch to watch current seamlessly shift from `D_USB` (`SS34`) to `Q_LS` (`AO3401A`) while `+3V3` stays steady at `3.3 V`.
4. Toggle **`SW_PWR`** open to watch `R_BAT1/2`, the LDO, and the `+3V3` rail drop to `0 V` with zero load drain.
