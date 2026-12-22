# Pre-Packed Multi-Plate Print Projects (`heavy-sim-cockpit` v1.0)

This folder contains ready-to-slice, multi-plate `.3mf` print projects generated deterministically from [`cad/stl/`](../stl/) by [`cad/build_print_plates.py`](../build_print_plates.py). Every mesh is mathematically oriented for flat bed contact, low center of gravity, and minimal overhangs (with `45°` diagonal layer orientation on the inner gimbal yoke for shear strength), packed with `>= 8 mm` part-to-part clearance and `>= 10 mm` bed margins (`3 mm` X-margin on the `324 mm` console housing on the `330 mm` H3C bed), and verified at `Z_min == 0.0 mm` with zero overlaps.

## 1. Project Files & Toolhead / AMS Slot Mapping

### `H3C_HeavySim_Cockpit_1Set.3mf` (Bambu Lab H3C, `330 × 320 × 325 mm`, Textured PEI Plate)
- **Process Baseline:** `0.20mm Standard @BBL H3C` (`5` wall loops, `5` top/bottom shells, `30%` gyroid infill, `5 mm` outer brim, crossing-wall reduction enabled) with per-part overrides listed below.
- **Filament Slots:**
  - **Slot 1 (`extruder=1`):** `Bambu ASA-CF @BBL H3C` (primary rigid housings, faceplates, cams, frames, optional grips & wireless parts)
  - **Slot 2 (`extruder=2`):** `Bambu ABS @BBL H3C` (optional Plate 10 Zero-SLS mechanical test plate)
  - **Slot 3 (`extruder=3`):** `Bambu PETG-CF @BBL H3C` (optional alternate rigid material slot)

| Plate | Plate Name | Parts (Qty) | Material / Slot | Key Overrides & Notes |
| :---: | :--- | :--- | :--- | :--- |
| **01** | `01_First_Fit_Tests_ASA-CF` | `tolerance_test_block` (1), `grip_fit_test_left` (1) | Slot 1 (`ASA-CF`) | Print first to verify bearing fits & `158 mm` grip ergonomics (`grip_fit_test_left` uses tree supports + outer brim). |
| **02** | `02_Console_Housing_ASA-CF` | `console_housing` (1) | Slot 1 (`ASA-CF`) | Centered `(165, 160)`; `25%` gyroid, `5` walls, tree supports, `6 mm` outer brim. |
| **03** | `03_Console_Lid_and_Cradle_ASA-CF` | `console_lid_housing` (1), `console_lid_back_cover` (1), `console_7in_clamp_bar` (2), `console_devkit_cradle` (1) | Slot 1 (`ASA-CF`) | `console_lid_housing` flipped `180° X` (flat top bezel on bed, tree supports); `console_devkit_cradle` is optional for DevKitC-1 prototype rigs. |
| **04** | `04_Console_Clamp_Rear_Knobs_ASA-CF` | `console_desk_edge_lip` (1), `console_rear_io_plate` (1), `console_lever_knob` (2), `console_cat_dial_knob` (1), `console_ignition_wing_knob` (1), `thumb_button_cap` (6) | Slot 1 (`ASA-CF`) | `console_desk_edge_lip` (`+90° X` flat apron down), `console_rear_io_plate` (`-90° X` outer flange down), `console_ignition_wing_knob` (`180° X`), `console_lever_knob` (`+90° Y`). |
| **05** | `05_Console_Faceplates_ASA-CF` | `console_faceplate_center` (1), `console_faceplate_left` (1), `console_faceplate_right` (1) | Slot 1 (`ASA-CF`) | `console_faceplate_left` includes tree supports for the angled toggle guard shroud. |
| **06** | `06_Gimbal_Bases_and_Covers_ASA-CF` | `gimbal_base_housing` (2), `gimbal_top_dust_cover` (2), `gimbal_wireless_port_plug` (2) | Slot 1 (`ASA-CF`) | `gimbal_top_dust_cover` flipped `180° X` with tree supports. |
| **07** | `07_Cams_Arms_Frames_100pct_ASA-CF` | `gimbal_outer_frame` (2), `cam_soft_center` (4), `cam_linear_nocenter` (4), `cam_arm` (4), `index_trigger` (2), `console_lever_arm` (2) | Slot 1 (`ASA-CF`) | `100%` infill, `6` wall loops across all high-load mechanical parts; `gimbal_outer_frame` (`180° X`) uses tree supports; triggers & lever arms laid flat (`+90° Y`). Skip parts ordered in SLS Nylon if using JLCPCB Folder 1. |
| **08** | `08_Left_Grip_Shells_Opt_H3C_ASA-CF` | `grip_left_front` (1), `grip_left_back` (1) | Slot 1 (`ASA-CF`) | Parting seams flat on bed (`+90° X` front, `-90° X` back) with tree supports. **Skip if printing grips on Snapmaker U1.** |
| **09** | `09_Right_Grip_Shells_Opt_H3C_ASA-CF` | `grip_right_front` (1), `grip_right_back` (1) | Slot 1 (`ASA-CF`) | Parting seams flat on bed (`+90° X` front, `-90° X` back) with tree supports. **Skip if printing grips on Snapmaker U1.** |
| **10** | `10_ZeroSLS_Test_45deg_ABS_SKIP_IF_SLS` | `gimbal_inner_yoke` (2), `cam_hub_coupler` (4), `thumb_roller_wheel` (4), `gimbal_magnet_shaft_stub` (4) | Slot 2 (`ABS`) | `100%` infill, `6` walls, tree supports; `gimbal_inner_yoke` tilted `45° X` so hollow shaft bridges layers diagonally for Z-shear strength. **Skip if ordering JLCPCB SLS Nylon.** |
| **11** | `11_Wireless_Battery_Dongle_Opt_ASA-CF` | `battery_holster_21700` (2), `battery_holster_lid` (2), `battery_mount_4040_clip` (2), `usb_dongle_case_bottom` (1), `usb_dongle_case_top` (1) | Slot 1 (`ASA-CF`) | Lids and dongle top flipped `180° X` flat side down. **Skip for Day-1 wired-only USB-C builds.** |

---

### `U1_HeavySim_TPU_and_Grips_1Set.3mf` (Snapmaker U1, `270 × 270 × 270.05 mm`, Textured PEI Plate)
- **Process Baseline:** `0.20mm Standard @Snapmaker U1 (0.4 nozzle)` (`4` wall loops, `25%` gyroid infill, tree supports with `0 mm` top Z-distance and `0 mm` interface spacing onto `T1` breakaway PLA).
- **Toolhead Mapping:**
  - **T0 (`extruder=1`):** `Generic TPU @U1 base` (`235°C` nozzle, `40°C` bed — load `75A–85A` or `95A` TPU)
  - **T1 (`extruder=2`):** `Snapmaker PLA SnapSpeed @U1` (`220°C` nozzle — breakaway support interface!)
  - **T2 (`extruder=3`):** `Generic PETG-CF @U1 base` (`255°C` nozzle, `80°C` bed)
  - **T3 (`extruder=4`):** `Snapmaker PLA SnapSpeed @U1` (`220°C` nozzle)

| Plate | Plate Name | Parts (Qty) | Toolheads | Key Overrides & Notes |
| :---: | :--- | :--- | :--- | :--- |
| **01** | `01_TPU_Comfort_Pads_T1_TPU_T2_PLA_Support` | `grip_tpu_palm_pad_left` (1), `grip_tpu_palm_pad_right` (1), `grip_tpu_finger_pad_left` (1), `grip_tpu_finger_pad_right` (1) | `T0` (TPU) + `T1` (PLA interface) | Hidden inner nipple faces oriented down (`-90° X` palm pads, `+90° X` finger pads) onto the `T1` PLA breakaway support interface so outer skin-contact faces print smooth with zero scars; `3` walls, `15%` gyroid. |
| **02** | `02_Left_Grip_Shells_T3_PETGCF_T2_PLA_Support` | `grip_left_front` (1), `grip_left_back` (1) | `T2` (PETG-CF) + `T1` (PLA interface) | Parting seams flat down (`+90° X` front, `-90° X` back); `5` walls, `25%` gyroid, `T1` PLA breakaway support interface. |
| **03** | `03_Right_Grip_Shells_T3_PETGCF_T2_PLA_Support` | `grip_right_front` (1), `grip_right_back` (1) | `T2` (PETG-CF) + `T1` (PLA interface) | Parting seams flat down (`+90° X` front, `-90° X` back); `5` walls, `25%` gyroid, `T1` PLA breakaway support interface. |

## 2. Regenerating Both `.3mf` Files

From the repository root:

```bash
python cad/build_print_plates.py
```

The script reads only relative paths under `cad/stl/`, verifies all `42/42` STLs are covered with `Z_min == 0.0`, `>= 8 mm` separation, and zero out-of-bounds parts, and writes deterministic LF-normalized `.3mf` archives to `cad/PRINT_PLATES/`.
