"""Shared physical dimensions & tolerances locked in docs/SPEC_CONTRACT.md.

All units are millimeters (mm) unless otherwise noted.
World orientation convention:
  -Y = Operator (front / wrist / thumb side)
  +Y = Desk / Monitor / Rear (USB-C, SW_PWR, SW_CFG, D_RGB, 40 mm battery rail)
  +Z = Up
"""

from __future__ import annotations

import json
import math
from pathlib import Path

# ---------------------------------------------------------------------------
# Fabrication & Wall Rules (JLCPCB SLS/MJF PA12 & Home FDM PETG/ASA)
# ---------------------------------------------------------------------------
SLS_MIN_WALL = 1.5
STRUCTURAL_MIN_WALL = 2.0
ENCLOSURE_MIN_WALL = 2.5

# ---------------------------------------------------------------------------
# Universal Commercial Desk-Mount Bolt Patterns (M4 Heat-Set Inserts)
# ---------------------------------------------------------------------------
MOUNT_PATTERN_WARTHOG = 60.1   # 60.1 x 60.1 mm (Thrustmaster / Virpil / Monstertech)
MOUNT_PATTERN_VESA75 = 75.0    # 75.0 x 75.0 mm (VESA 75)
MOUNT_PATTERN_WIDE = 90.0      # 90.0 x 90.0 mm (Hikig / Meza / J-PEIN)
GIMBAL_MOUNT_PATTERNS = (MOUNT_PATTERN_WARTHOG, MOUNT_PATTERN_VESA75, MOUNT_PATTERN_WIDE)
CONSOLE_MOUNT_PATTERNS = (MOUNT_PATTERN_WARTHOG, MOUNT_PATTERN_VESA75)
CONSOLE_MOUNT_ANGLES_DEG = (0.0, 25.0)
CONSOLE_FOOT_PATTERN = (260.0, 104.0)  # Rubber foot recess X x Y pitch (4 corners on 324x140 mm base)
CONSOLE_FOOT_RECESS_D = 16.0
CONSOLE_FOOT_RECESS_DEPTH = 1.5

# ---------------------------------------------------------------------------
# Fasteners & Brass Heat-Set Inserts
# ---------------------------------------------------------------------------
M4_INSERT_PILOT_D = 5.6
M4_INSERT_DEPTH = 6.5
M4_CLEAR_D = 4.4
M4_BOSS_OD = 10.5

M3_INSERT_PILOT_D = 4.2
M3_INSERT_DEPTH = 5.0
M3_CLEAR_D = 3.3
M3_SELFTAP_PILOT_D = 2.5
M3_BOSS_OD = 8.0

M25_INSERT_PILOT_D = 3.5
M25_INSERT_DEPTH = 4.5
M25_SELFTAP_PILOT_D = 2.2
M25_CLEAR_D = 2.7
M25_BOSS_OD = 6.5

M5_CLEAR_D = 5.3
M6_CLEAR_D = 6.4
M8_CLEAR_D = 8.2
M8_NUT_AF = 13.2               # M8 hex nut across flats (13.0 mm nominal + 0.2 clearance)
M8_NUT_DEPTH = 6.8

# ---------------------------------------------------------------------------
# Bearings (Flanged & Cam Followers)
# ---------------------------------------------------------------------------
# F608-2RS Flanged Ball Bearing (8 x 22 x 7 mm, flange 25 x 1.5 mm)
F608_ID = 8.0
F608_OD = 22.0
F608_WIDTH = 7.0
F608_FLANGE_OD = 25.0
F608_FLANGE_T = 1.5
F608_BORE_D = 22.12
F608_FLANGE_RECESS_D = 25.3
F608_FLANGE_RECESS_DEPTH = 1.6

# 625-2RS Cam Follower Ball Bearing (5 x 16 x 5 mm)
B625_ID = 5.0
B625_OD = 16.0
B625_WIDTH = 5.0
B625_BORE_D = 16.12

# F683ZZ Flanged Micro-Bearing (3 x 7 x 3 mm, flange 8.1 x 0.8 mm)
F683_ID = 3.0
F683_OD = 7.0
F683_WIDTH = 3.0
F683_FLANGE_OD = 8.1
F683_FLANGE_T = 0.8
F683_BORE_D = 7.12
F683_FLANGE_RECESS_D = 8.25
F683_FLANGE_RECESS_DEPTH = 0.9

# ---------------------------------------------------------------------------
# Return Springs
# ---------------------------------------------------------------------------
SPRING_OD = 8.0
SPRING_FREE_L = 25.0
SPRING_WIRE_D = 1.0

# ---------------------------------------------------------------------------
# Non-Ferrous Magnetic Sensor Zones (MT6701CT-STD + 6x2.5 mm Diametric N52)
# ---------------------------------------------------------------------------
MAGNET_OD = 6.0
MAGNET_T = 2.5
MAGNET_CUP_ID = 6.08
MAGNET_CUP_DEPTH = 2.6
MAGNET_AIR_GAP = 1.20          # Nominal gap: magnet top face to MT6701 IC top face
MT6701_IC_HEIGHT = 1.75        # SOP-8 height above F.Cu PCB top face
POD_FCU_TO_MAGNET = MT6701_IC_HEIGHT + MAGNET_AIR_GAP  # 2.95 mm exact
FERROUS_KEEPOUT_MIN = 15.0     # Minimum distance from steel bolts/springs to magnet/IC

# ---------------------------------------------------------------------------
# PCBs (Exact dimensions from docs/SPEC_CONTRACT.md & rear_edge_coords.json)
# ---------------------------------------------------------------------------
PCB_T = 1.6

MAIN_PCB_W = 70.0
MAIN_PCB_L = 50.0
MAIN_PCB_STANDOFF_Z = 12.0     # PCB bottom sits at Z=12.0 -> F.Cu at Z=13.6 mm
MAIN_PCB_FCU_Z = MAIN_PCB_STANDOFF_Z + PCB_T  # 13.6 mm
MAIN_PCB_HOLE_PITCH_X = 62.0   # +/-31.0 mm
MAIN_PCB_HOLE_PITCH_Y = 42.0   # +/-21.0 mm

POD_PCB_SIZE = 18.0            # 18.0 x 18.0 mm
POD_PCB_HOLE_X = 6.5           # (-6.5, 0) and (+6.5, 0) -> 13.0 mm pitch
POD_PCB_JST_Y = -6.0           # JST-GH 5P center at Y=-6.0 mm (4.25 mm tall)
POD_JST_HEIGHT = 4.25

GRIP_PCB_W = 36.0
GRIP_PCB_L = 26.0
GRIP_PCB_HOLE_XY = (14.0, 9.0)  # (-14, -9) and (+14, +9)


def load_main_pcb_rear_coords() -> dict:
    """Load exact rear-edge component coordinates from KiCad report."""
    report_path = (
        Path(__file__).resolve().parents[2]
        / "pcb"
        / "main_controller"
        / "reports"
        / "rear_edge_coords.json"
    )
    return json.loads(report_path.read_text(encoding="utf-8"))


MAIN_PCB_REAR_REPORT = load_main_pcb_rear_coords()

# ---------------------------------------------------------------------------
# Gimbal Dimensions (Raised Z=74/96 + Removable Shafts)
# ---------------------------------------------------------------------------
GIMBAL_HOUSING_W = 120.0
GIMBAL_HOUSING_L = 120.0
GIMBAL_HOUSING_H = 96.0
GIMBAL_BASEPLATE_W = 130.0
GIMBAL_BASEPLATE_L = 130.0
GIMBAL_BASEPLATE_T = 4.0
GIMBAL_WALL = 3.0
GIMBAL_PIVOT_Z = 74.0
GIMBAL_THROW_DEG = 20.0

GIMBAL_TOWER_INNER_SPAN = 76.0   # Towers at X = +/-38.0..+/-46.0
GIMBAL_OUTER_FRAME_X_SPAN = 73.0 # Drops inside 76.0 mm towers (1.5 mm/side)
GIMBAL_OUTER_FRAME_Y_SPAN = 76.0
GIMBAL_OUTER_FRAME_Y_INNER = 58.8
GIMBAL_INNER_YOKE_Y_SPAN = 57.0  # Drops inside 58.8 mm frame (0.9 mm/side)

GIMBAL_SHAFT_JOURNAL_D = 7.94    # Fits F608-2RS 8.0 mm inner race
GIMBAL_SHAFT_BORE_D = 8.10       # Keyed D-bore in frame & yoke
GIMBAL_D_FLAT_CHORD_Y = 2.55     # Flat offset from shaft center (5.8 mm across D)
CAM_COUPLER_OD = 18.3            # Keyed sleeve OD inside cam bore (>= 1.5 mm around M8 hex pocket)
CAM_COUPLER_BORE_D = 18.45
CAM_COUPLER_FLAT_Y = 8.10        # >= 1.5 mm wall outside 13.2 mm hex flat (6.6 mm)
CAM_COUPLER_FLATS_BORE_Y = 8.20

# Cam kinematics (centered at cam hub, lobe pointing -Z)
CAM_ARM_PIVOT_U = -26.0
CAM_ARM_PIVOT_V = -27.5
CAM_SPRING_ANCHOR_U = 26.0
CAM_SPRING_ANCHOR_V = 4.0

SHAFT_OD = 14.0
SHAFT_ID = 10.0
GRIP_FLANGE_OD = 24.0
GRIP_FLANGE_Z = 120.0            # Bottom of 4 mm grip flange (top at Z=124.0, clears raised dust cover)
GRIP_FLANGE_BOLT_R = 8.5         # 2x M3 through-holes at +/-8.5 mm

GIMBAL_PCB_CY = (GIMBAL_HOUSING_L / 2.0 - GIMBAL_WALL) + MAIN_PCB_REAR_REPORT["rear_edge_y_kicad"]  # +32.0 mm

# ---------------------------------------------------------------------------
# Grip Dimensions (Real-Scale Industrial Engcon / Caldaro / Danfoss 158 mm)
# ---------------------------------------------------------------------------
GRIP_HEIGHT = 158.0
GRIP_CANT_DEG = 10.0
GRIP_THUMB_TILT_DEG = 26.0       # 26-deg ergonomic thumb faceplate tilt
GRIP_THUMB_FACE_W = 56.0
THUMB_ROLLER_OD = 18.0
THUMB_ROLLER_W = 10.0
THUMB_ROLLER_TOTAL_W = 16.7      # -4.2 (magnet cup) .. +12.5 (spring collar)
THUMB_ROLLER_POCKET_W = 17.4     # 0.35 mm clearance per side
THUMB_ROLLER_THROW_DEG = 35.0
THUMB_BTN_CAP_OD = 8.0

# Ergonomic 75A TPU Comfort Pads (recessed pockets + seam tabs + mushroom nipples)
GRIP_TPU_RECESS_DEPTH = 1.5      # Pocket depth inward from outer grip contour (preserves >=2.0 mm rigid wall)
GRIP_TPU_PROUD_HEIGHT = 0.4      # Soft-touch protrusion outside outer grip contour (1.9 mm pad thickness)
GRIP_TPU_PALM_Z_MIN = 32.0       # Back palm-swell pocket Z bounds (above Z=22 M3 bolt, below Z=102 M3 bolt)
GRIP_TPU_PALM_Z_MAX = 92.0
GRIP_TPU_FINGER_Z_MIN = 54.0     # Front finger-wrap pocket Z bounds (above Z=44 SW5 pinky, below Z=87 trigger)
GRIP_TPU_FINGER_Z_MAX = 83.0
GRIP_TPU_SEAM_FRAME_Y = 2.5      # Solid plastic frame bordering Y=0 parting seam
GRIP_TPU_Z_TRIM = 0.20           # Top/bottom Z assembly clearance inside pocket
GRIP_TPU_TAB_Z_H = 8.0           # Seam-clamped retention tab height in Z
GRIP_TPU_TAB_POCKET_Y = 1.1      # 1.1 mm parting-seam pocket depth (clamps 1.0 mm TPU tab)
GRIP_TPU_TAB_T = 1.0             # 1.0 mm thick TPU clamping tab
GRIP_TPU_NIPPLE_HOLE_D = 3.2     # 3.2 mm shell through-hole for 3.0 mm stem
GRIP_TPU_NIPPLE_STEM_D = 3.0
GRIP_TPU_NIPPLE_HEAD_OD = 4.4    # 4.4 -> 2.8 mm beveled mushroom head (1.2 mm tall)
GRIP_TPU_NIPPLE_HEAD_TIP_OD = 2.8
GRIP_TPU_NIPPLE_HEAD_H = 1.2

# ---------------------------------------------------------------------------
# Battery Holster & Rear Mount Interface
# ---------------------------------------------------------------------------
BAT_21700_MAX_L = 75.0
BAT_21700_MAX_D = 21.7
BAT_CAVITY_L = 75.5
BAT_CAVITY_D = 22.2
REAR_MOUNT_PITCH = 40.0
REAR_MOUNT_Z = 32.0

# Rear Wireless Upgrade Cable Port (+Y wall, pre-crimped JST-PH 2P pass-through)
WIRELESS_PORT_X = -36.0        # 7.0 mm clear of -X/+Y tower & left M4 battery boss, 5.5 mm clear of 52 mm holster
WIRELESS_PORT_Z = 32.0         # Aligned with REAR_MOUNT_Z, >14 mm above J_USB/SW_CFG, >24 mm below moving gimbal
WIRELESS_PORT_W = 9.0          # Passes pre-crimped 5.9 x 4.5 mm JST-PH 2P plug without de-pinning
WIRELESS_PORT_H = 7.0
WIRELESS_PORT_R = 1.5

DONGLE_BAY_L = 24.5
DONGLE_BAY_W = 19.0

# ---------------------------------------------------------------------------
# Side Console V3 Dimensions (Symmetric 324 x 140 mm, 22-deg Slope, 7" Clamshell)
# ---------------------------------------------------------------------------
CONSOLE_W = 324.0
CONSOLE_D = 140.0
CONSOLE_FRONT_Z = 38.0
CONSOLE_SLOPE_DEG = 22.0
CONSOLE_REAR_Z = CONSOLE_FRONT_Z + CONSOLE_D * math.tan(math.radians(CONSOLE_SLOPE_DEG))  # 94.56 mm
CONSOLE_AVG_H = CONSOLE_FRONT_Z + (CONSOLE_D / 2.0) * math.tan(math.radians(CONSOLE_SLOPE_DEG))  # 66.28 mm
CONSOLE_WALL = 3.0
CONSOLE_FLOOR_T = 4.0
CONSOLE_PCB_CY = 0.0  # Centered at X=0, Y=0 -> >=39 mm to rear I/O plug & clears all 16 M4 mount bosses

# 3-Zone Top Deck (56 mm Left Wing + 212 mm Recessed Center Clamshell Bay + 56 mm Right Wing)
CONSOLE_WING_W = 56.0
CONSOLE_CENTER_BAY_W = 212.0
CONSOLE_CENTER_POCKET_DEPTH = 12.0  # 12.0 mm housing pocket -> 10.0 mm tray floor after 2.0 mm faceplate
CONSOLE_CENTER_TRAY_Z = -10.0
CONSOLE_PLATE_T = 2.0
CONSOLE_FACEPLATE_CENTER_W = 195.0
CONSOLE_FACEPLATE_CENTER_D = 113.0
CONSOLE_FACEPLATE_WING_W = 50.0
CONSOLE_FACEPLATE_WING_D = 132.0
CONSOLE_WING_CENTER_X = 134.0
CONSOLE_CENTER_CY_SLP = -2.0  # Centers 113 mm tray & 132 mm lid in [-58.5..+54.5] & [-68.0..+64.0]

# Standardized Blank Modular Rear I/O Bay & Cooling Louvers (+Y = +70.0 mm wall)
CONSOLE_IO_BAY_W = 192.6
CONSOLE_IO_BAY_H = 36.6
CONSOLE_IO_BAY_Z = 24.0
CONSOLE_IO_MOUNT_X = 103.0
CONSOLE_IO_MOUNT_ZS = (13.0, 35.0)
CONSOLE_LOUVER_Z = 62.0
CONSOLE_LOUVER_XS = (-42.0, 0.0, 42.0)

# Bottom Desk-Edge Anti-Slide Lip Mount (Y = -55 mm, 240 mm wide)
CONSOLE_DESK_LIP_W = 240.0
CONSOLE_DESK_LIP_MOUNT_X = 80.0
CONSOLE_DESK_LIP_MOUNT_Y = -55.0

# Dual 40 x 36 mm Constant-Torque Friction Hinges & 144-deg Hard Stops
CONSOLE_HINGE_X = 68.0
CONSOLE_HINGE_Y_SLP_MIN = 60.0
CONSOLE_HINGE_Y_SLP_MAX = 66.0
CONSOLE_HINGE_PIVOT_Y_SLP = 66.0
CONSOLE_HINGE_PIVOT_Z_SLP = 5.0
CONSOLE_HINGE_MAX_OPEN_DEG = 144.0  # 58-deg upright monitor tilt toward operator

# Modular Faceplate Cutouts, Pots & Slim Knobs
CONSOLE_CUTOUT_WING_SEL_D = 9.2
CONSOLE_CUTOUT_WING_PIN_D = 3.2
CONSOLE_CUTOUT_START_D = 19.2
CONSOLE_CUTOUT_EC11_D = 7.2
CONSOLE_CUTOUT_TOGGLE_D = 12.2  # 12.2 mm flat-paddle toggles
CONSOLE_CUTOUT_AMBER_D = 16.2
CONSOLE_CUTOUT_ESTOP_D = 22.2
CONSOLE_CUTOUT_MASTER_D = 12.2
CONSOLE_LEVER_SLOT_W = 4.0
CONSOLE_LEVER_SLOT_L = 64.0
CONSOLE_POT_BODY_D = 16.0
CONSOLE_POT_SHAFT_D = 7.2
CONSOLE_POT_CENTER_Z_SLP = -24.0  # Clears -14.0 mm underside of center bay pocket by 2.0 mm
CONSOLE_DSHAFT_D = 6.15
CONSOLE_DSHAFT_FLAT = 4.65
CONSOLE_CAT_KNOB_OD = 30.0
CONSOLE_CAT_KNOB_H = 13.5
CONSOLE_CAT_DIAL_INSTALLED_H = 14.0
CONSOLE_WING_KNOB_W = 27.0
CONSOLE_WING_KNOB_H = 13.0

# Waveshare ESP32-S3-Touch-LCD-7 & 2-Piece Protective Clamshell Lid (Option A)
SCREEN_7IN_GLASS_W = 194.2
SCREEN_7IN_GLASS_H = 112.0
SCREEN_7IN_RECESS_DEPTH = 2.5
SCREEN_7IN_VIEW_W = 156.0
SCREEN_7IN_VIEW_H = 88.0
SCREEN_7IN_REAL_W = 192.96
SCREEN_7IN_REAL_H = 110.76
SCREEN_7IN_REAL_THICK = 18.3  # Full real Waveshare module thickness (glass + PCB + rear headers)
SCREEN_7IN_CLAMP_BOSS_X = 100.5  # Centered inside 212 mm lid (X_outer=106.0)
SCREEN_7IN_CLAMP_BOSS_Y_MIN = -52.0
SCREEN_7IN_CLAMP_BOSS_Y_MAX = 52.0

LID_W = 212.0
LID_D = 132.0
LID_SKIRT_DEPTH = 12.0  # 10.0 mm tray + 12.0 mm skirt = 22.0 mm closed tray-to-glass cavity
LID_BEZEL_LIP_T = 1.5
LID_REAR_SHROUD_DEPTH = 20.0  # Behind glass front -> 1.7 mm clearance over 18.3 mm Waveshare module
LID_TOTAL_H = 32.0  # 10.5 mm open sun-hood + 1.5 mm bezel + 20.0 mm rear shroud = 32.0 mm
LID_BACK_COVER_T = 3.0
LID_VESA_PAD_T = 8.0  # 3.0 mm plate + 5.0 mm external VESA-75 pad -> 1.5 mm solid above 6.5 mm M4 insert
