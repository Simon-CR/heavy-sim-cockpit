"""Symmetric Side Console V3 (324 x 140 mm, 22-deg slope, Forward-Folding 7" Clamshell).

Standardized world orientation:
  -Y = Operator (LOW front edge Z=38.0 mm, desk-edge lip, chamfered wrist lip)
  +Y = Desk / Monitor / Rear (HIGH rear edge Z=94.56 mm, 192.6 x 36.6 mm rear I/O bay @ Z=24.0,
       3x upper cooling louvers @ Z=62.0, M5 hinge bosses @ X=+/-68 mm & 144-deg hard stop blocks)
  +Z = Up

Exports:
- console_housing()
- console_rear_io_plate()
- console_faceplate_center()
- console_faceplate_left()
- console_faceplate_right()
- console_lid_housing()
- console_lid_back_cover()
- console_7in_clamp_bar()
- console_desk_edge_lip()
- console_devkit_cradle()
- console_cat_dial_knob()
- console_ignition_wing_knob()
- console_lever_arm()
- console_lever_knob()
"""

from __future__ import annotations

import math
import build123d as bd
from . import params as P
from .helpers import d_bore_cutter, mount_pattern_coords, rounded_plate


# ---------------------------------------------------------------------------
# Shared Layout Constants (Single Source of Truth for verify_assembly_fit.py)
# ---------------------------------------------------------------------------
LEFT_LEVER_XS = (-146.0, -120.0)       # 26.0 mm pitch on 56 mm Left Lever Wing
LEFT_LEVER_Y_SLP = -4.0

# 6 center-bay controls in console_faceplate_center local XY (tray surface at Z_slp = -10.0)
# Y_slp = Y_local + P.CONSOLE_CENTER_CY_SLP (-2.0 mm)
CENTER_CONTROLS: list[dict] = [
    {
        "name": "IGN_WING",
        "x": -58.0,
        "y": 24.0,
        "cutout_d": P.CONSOLE_CUTOUT_WING_SEL_D,
        "pin_xy": (-58.0, 34.5),
        "pin_d": P.CONSOLE_CUTOUT_WING_PIN_D,
        "knob_h": P.CONSOLE_WING_KNOB_H,
        "outer_r": P.CONSOLE_WING_KNOB_W / 2.0,
        "rear_depth": 15.0,
        "label": "IGN",
        "label_xy": (-58.0, 4.0),
    },
    {
        "name": "START",
        "x": 0.0,
        "y": 24.0,
        "cutout_d": P.CONSOLE_CUTOUT_START_D,
        "knob_h": 7.0,
        "outer_r": 12.0,
        "rear_depth": 24.0,
        "label": "START",
        "label_xy": (0.0, 4.0),
    },
    {
        "name": "TOGGLE_3WAY",
        "x": 58.0,
        "y": 24.0,
        "cutout_d": P.CONSOLE_CUTOUT_TOGGLE_D,
        "knob_h": 15.0,
        "outer_r": 10.0,
        "rear_depth": 18.0,
        "label": "3-WAY",
        "label_xy": (58.0, 4.0),
    },
    {
        "name": "TOGGLE_LIGHTS",
        "x": -58.0,
        "y": -14.0,
        "cutout_d": P.CONSOLE_CUTOUT_TOGGLE_D,
        "knob_h": 15.0,
        "outer_r": 10.0,
        "rear_depth": 18.0,
        "label": "LIGHTS",
        "label_xy": (-58.0, -34.0),
    },
    {
        "name": "CAT_DIAL",
        "x": 0.0,
        "y": -14.0,
        "cutout_d": P.CONSOLE_CUTOUT_EC11_D,
        "knob_h": P.CONSOLE_CAT_DIAL_INSTALLED_H,
        "outer_r": P.CONSOLE_CAT_KNOB_OD / 2.0,
        "rear_depth": 7.5,
        "label": "CAT RPM",
        "label_xy": (0.0, -34.0),
    },
    {
        "name": "AMBER_QUICK",
        "x": 58.0,
        "y": -14.0,
        "cutout_d": P.CONSOLE_CUTOUT_AMBER_D,
        "knob_h": 7.0,
        "outer_r": 10.5,
        "rear_depth": 20.0,
        "label": "QUICK",
        "label_xy": (58.0, -34.0),
    },
]

RIGHT_SAFETY_CONTROLS: list[dict] = [
    {"name": "ESTOP", "x_local": 0.0, "y_local": -18.0, "d": P.CONSOLE_CUTOUT_ESTOP_D, "label": "E-STOP", "label_y": -45.0},
    {"name": "MASTER", "x_local": 0.0, "y_local": 32.0, "d": P.CONSOLE_CUTOUT_MASTER_D, "label": "MASTER", "label_y": 11.0},
]

IO_PLATE_PORTS = (
    (-72.0, "L-CHG"),
    (-24.0, "PC-LINK"),
    (24.0, "5V-PWR"),
    (72.0, "R-CHG"),
)

# Back cover M3 corner mounts (clear 192.96 x 110.76 screen & +/-87..103 clamp bars)
LID_COVER_MOUNT_PTS = (
    (-82.0, -60.5),
    (82.0, -60.5),
    (82.0, 60.5),
    (-82.0, 60.5),
)


def console_slope_plane() -> bd.Plane:
    """Return the 22-deg sloped top deck plane of console_housing.

    At Y = -70.0 (operator front), Z = 38.0 mm.
    At Y = +70.0 (desk rear), Z = 38.0 + 140 * tan(22 deg) = 94.56 mm (avg 66.28 mm).
    """
    ang = math.radians(P.CONSOLE_SLOPE_DEG)
    z_mid = P.CONSOLE_FRONT_Z + (P.CONSOLE_D / 2.0) * math.tan(ang)
    return bd.Plane(
        origin=(0.0, 0.0, z_mid),
        z_dir=(0.0, -math.sin(ang), math.cos(ang)),
        x_dir=(1.0, 0.0, 0.0),
    )


def console_mount_coords() -> list[tuple[float, float]]:
    """Return all 16 bottom M4 mount insert coordinates (60.1x60.1 & 75x75 at 0 deg and 25 deg)."""
    pts: list[tuple[float, float]] = []
    for ang_deg in P.CONSOLE_MOUNT_ANGLES_DEG:
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        for pat in P.CONSOLE_MOUNT_PATTERNS:
            for x0, y0 in mount_pattern_coords(pat):
                pts.append((x0 * ca - y0 * sa, x0 * sa + y0 * ca))
    return pts


def _center_faceplate_mount_coords() -> list[tuple[float, float]]:
    """6x M3 screw positions in console_faceplate_center local XY."""
    return [
        (-90.0, -50.0),
        (0.0, -50.0),
        (90.0, -50.0),
        (-90.0, 50.0),
        (0.0, 50.0),
        (90.0, 50.0),
    ]


def _wing_faceplate_mount_coords() -> list[tuple[float, float]]:
    """4x M3 screw positions in 50 x 132 mm wing faceplate local XY."""
    return [(-20.0, -60.0), (20.0, -60.0), (20.0, 60.0), (-20.0, 60.0)]


def _slope_top_y_slp() -> float:
    """Half-length along the 22-deg sloped deck (140 / cos(22 deg) / 2 = 75.50 mm)."""
    return (P.CONSOLE_D / 2.0) / math.cos(math.radians(P.CONSOLE_SLOPE_DEG))


def _engrave_bold_text(plane: bd.Plane, text: str, font_size: float, depth: float = 0.6) -> None:
    """Engrave clean bold Arial text into an active BuildPart context with zero OCCT warnings."""
    with bd.BuildSketch(plane) as sk:
        bd.Text(text, font_size=font_size, font="Arial", font_style=bd.FontStyle.BOLD)
    bd.extrude(sk.sketch, amount=-depth, mode=bd.Mode.SUBTRACT)


def _slope_xy_plane(sp: bd.Plane, x_slp: float, y_slp: float, z_slp: float) -> bd.Plane:
    """Return a plane parallel to slope_plane anchored at slope-local (x_slp, y_slp, z_slp)."""
    return bd.Plane(
        origin=sp.from_local_coords((x_slp, y_slp, z_slp)),
        x_dir=sp.x_dir,
        z_dir=sp.z_dir,
    )


def _slope_yz_plane(sp: bd.Plane, x_slp: float = 0.0) -> bd.Plane:
    """Return a YZ cross-section plane in slope_plane coordinates (sketch X=Y_slp, Y=Z_slp, Z=X_slp)."""
    return bd.Plane(
        origin=sp.from_local_coords((x_slp, 0.0, 0.0)),
        x_dir=sp.y_dir,
        z_dir=sp.x_dir,
    )


def console_housing() -> bd.Part:
    """Symmetric 324 x 140 mm 22-deg sloped enclosure with 12 mm recessed center clamshell bay."""
    cw, cd, wall = P.CONSOLE_W, P.CONSOLE_D, P.CONSOLE_WALL
    max_h = 112.0
    slope_plane = console_slope_plane()
    pcb_cy = P.CONSOLE_PCB_CY
    rear_wall_yc = cd / 2.0 - wall / 2.0  # +68.5 mm
    y_slp_half = _slope_top_y_slp()        # 75.50 mm
    cy_slp = P.CONSOLE_CENTER_CY_SLP       # -2.0 mm

    outer = rounded_plate(cw, cd, max_h, radius=6.0)
    inner = rounded_plate(cw - 2.0 * wall, cd - 2.0 * wall, max_h, radius=4.0)

    # Build top-deck solid block strictly inside the rounded outer shell (Z_slp = -14.0..+8.0 -> clears B10K pots at -16.0)
    with bd.BuildPart() as deck_bp:
        with bd.Locations(slope_plane):
            with bd.Locations((0.0, 0.0, -14.0)):
                bd.Box(cw + 4.0, 2.0 * y_slp_half + 10.0, 22.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.add(outer, mode=bd.Mode.INTERSECT)

    all_m4_pts = console_mount_coords()
    lip_m4_pts = [(-P.CONSOLE_DESK_LIP_MOUNT_X, P.CONSOLE_DESK_LIP_MOUNT_Y), (P.CONSOLE_DESK_LIP_MOUNT_X, P.CONSOLE_DESK_LIP_MOUNT_Y)]
    all_floor_m4_pts = all_m4_pts + lip_m4_pts

    with bd.BuildPart() as bp:
        # 1. Base outer shell minus lower cavity
        bd.add(outer)
        with bd.Locations((0.0, 0.0, P.CONSOLE_FLOOR_T)):
            bd.add(inner, mode=bd.Mode.SUBTRACT)

        # 2. Fuse solid top deck block (Z_slp = -14.0 .. +8.0, sliced later at Z_slp = 0.0)
        bd.add(deck_bp.part)

        # 3. Carve main open cavity under Left & Right wings (keeps Z_slp = -2.0 .. 0.0 top skin for flush wing plates)
        for sx in (-1.0, 1.0):
            with bd.Locations(slope_plane):
                with bd.Locations((sx * P.CONSOLE_WING_CENTER_X, 0.0, -40.0)):
                    bd.Box(50.0, 134.0, 38.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            # Wing 2.0 mm flush faceplate pockets (50.6 x 132.6 x 2.0 mm at Z_slp = -2.0 .. 0.0)
            with bd.BuildSketch(_slope_xy_plane(slope_plane, sx * P.CONSOLE_WING_CENTER_X, 0.0, -2.0)) as sk_wp:
                bd.RectangleRounded(P.CONSOLE_FACEPLATE_WING_W + 0.6, P.CONSOLE_FACEPLATE_WING_D + 0.6, 3.2)
            bd.extrude(sk_wp.sketch, amount=6.0, mode=bd.Mode.SUBTRACT)

        # 4. Carve open wiring/switch window under Center Bay (Z_slp < -12.0) while leaving 14 mm M3 perimeter flange
        with bd.Locations(slope_plane):
            with bd.Locations((0.0, cy_slp + 2.0, -42.0)):
                bd.Box(164.0, 80.0, 32.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 5. Add Wing M3 corner insert tabs (Z_slp = -10.0 .. -2.0) fused solidly into outer/center walls
        for sx in (-1.0, 1.0):
            for lx, ly in _wing_faceplate_mount_coords():
                wx = sx * P.CONSOLE_WING_CENTER_X + lx
                with bd.Locations(slope_plane):
                    with bd.Locations((wx, ly, -10.0)):
                        bd.Cylinder(radius=4.2, height=8.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                    # Bridge solidly (+2 mm overlap) into outer wall (+/-159) or center bay wall (+/-109)
                    rim_dir = 1.0 if lx > 0 else -1.0
                    with bd.Locations((wx + rim_dir * 3.5, ly, -10.0)):
                        bd.Box(8.0, 8.0, 8.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 6. Universal 0-deg & 25-deg M4x6 mount bosses + desk-edge lip M4 bosses (Z=3.5..8.0)
        for mx, my in all_floor_m4_pts:
            with bd.Locations((mx, my, 3.5)):
                bd.Cylinder(radius=P.M4_BOSS_OD / 2.0, height=4.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 7. main_controller (70 x 50 mm) M3 standoffs centered at X=0, Y=0 (Z=3.5..12.0)
        for sx, sy in mount_pattern_coords(P.MAIN_PCB_HOLE_PITCH_X, P.MAIN_PCB_HOLE_PITCH_Y):
            with bd.Locations((sx, pcb_cy + sy, 3.5)):
                bd.Cylinder(radius=3.5, height=P.MAIN_PCB_STANDOFF_Z - 3.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 8. 4x internal M3 heat-set insert bosses flanking rear I/O bay (X=+/-103.0, Z=13.0 & 35.0)
        for bx in (-P.CONSOLE_IO_MOUNT_X, P.CONSOLE_IO_MOUNT_X):
            for bz in P.CONSOLE_IO_MOUNT_ZS:
                with bd.Locations(bd.Plane(origin=(bx, rear_wall_yc, bz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(radius=P.M3_BOSS_OD / 2.0, height=5.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 9. Slice top cleanly at Z_slp = 0.0 along the 22-deg slope plane (95 mm tall box clears Z=38..112)
        with bd.Locations(slope_plane):
            bd.Box(360.0, 220.0, 95.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 10. Carve 212 mm Center Recessed Clamshell Bay (197 x 114 x 12.0 mm pocket -> Z_slp=-12.0..0.0)
        with bd.BuildSketch(_slope_xy_plane(slope_plane, 0.0, cy_slp, -P.CONSOLE_CENTER_POCKET_DEPTH)):
            bd.RectangleRounded(P.CONSOLE_FACEPLATE_CENTER_W + 2.0, P.CONSOLE_FACEPLATE_CENTER_D + 1.0, 3.2)
        bd.extrude(amount=14.0, mode=bd.Mode.SUBTRACT)

        # Smooth ramped front wrist lip leading from front rim (Y_slp=-66..-59) into the -10 mm switch tray
        with bd.BuildSketch(_slope_yz_plane(slope_plane)):
            with bd.BuildLine():
                bd.Polyline([
                    (-66.0, 0.2),
                    (-58.5, -10.0),
                    (-58.5, 0.2),
                    (-66.0, 0.2),
                ])
            bd.make_face()
        bd.extrude(amount=98.5, both=True, mode=bd.Mode.SUBTRACT)

        # Soft outer front wrist bevel along -Y = -75.5 edge across center bay
        with bd.BuildSketch(_slope_yz_plane(slope_plane)):
            with bd.BuildLine():
                bd.Polyline([
                    (-76.0, -3.5),
                    (-72.0, 0.2),
                    (-76.0, 0.2),
                    (-76.0, -3.5),
                ])
            bd.make_face()
        bd.extrude(amount=106.0, both=True, mode=bd.Mode.SUBTRACT)

        with bd.Locations(slope_plane):
            # Dual 40 x 36 mm friction hinge leaf seats (X = +/-68.0, Y_slp = +57..+67, recessed 2.5 mm)
            for hx in (-P.CONSOLE_HINGE_X, P.CONSOLE_HINGE_X):
                with bd.Locations((hx, 62.0, -2.5)):
                    bd.Box(42.0, 10.0, 3.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                # M5 heat-set insert pilot (7.0 mm OD pilot, 8.0 mm deep) at X = +/-68, Y_slp = +63.0
                with bd.Locations((hx, 63.0, -10.5)):
                    bd.Cylinder(radius=3.5, height=8.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

            # Subtle 5V USB-C power jumper routing notch at rear center tray lip (X=0, Y_slp=+54..+66)
            with bd.Locations((0.0, 60.0, -12.0)):
                bd.Box(16.0, 14.0, 13.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 11. Carve 144-deg clamshell rear hinge cove across center bay (X in [-106.5, +106.5])
        # plus integrated hard rear mechanical hinge stop pads at X = +/-68 mm (58-deg monitor tilt)
        with bd.BuildSketch(_slope_yz_plane(slope_plane)) as sk_cove:
            with bd.BuildLine():
                bd.Polyline([
                    (70.8, 1.0),
                    (76.2, -6.4),
                    (76.2, 4.0),
                    (70.8, 4.0),
                    (70.8, 1.0),
                ])
            bd.make_face()
        bd.extrude(sk_cove.sketch, amount=106.5, both=True, mode=bd.Mode.SUBTRACT)

        # Raised 144-deg hard stop pads inside the cove at X = +/-68.0 (+/-18 mm), fused monolithically from Y_slp=69.0..72.5
        for hx in (-P.CONSOLE_HINGE_X, P.CONSOLE_HINGE_X):
            with bd.BuildSketch(_slope_yz_plane(slope_plane, hx)) as sk_stop:
                with bd.BuildLine():
                    bd.Polyline([
                        (69.0, -5.0),
                        (72.5, -5.0),
                        (72.5, -2.2),
                        (71.8, 0.35),
                        (71.2, 0.35),
                        (70.8, 0.0),
                        (69.0, 0.0),
                        (69.0, -5.0),
                    ])
                bd.make_face()
            bd.extrude(sk_stop.sketch, amount=18.0, both=True)

        # 12. Add solid M3 boss pads under center bay (-19.0..-12.0) & drill M3 insert pilots for all 3 faceplates
        with bd.Locations(slope_plane):
            for fx, fy_local in _center_faceplate_mount_coords():
                with bd.Locations((fx, cy_slp + fy_local, -19.0)):
                    bd.Cylinder(
                        radius=4.5,
                        height=7.0,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                with bd.Locations((fx, cy_slp + fy_local, -P.CONSOLE_CENTER_POCKET_DEPTH - P.M3_INSERT_DEPTH)):
                    bd.Cylinder(
                        radius=P.M3_INSERT_PILOT_D / 2.0,
                        height=P.M3_INSERT_DEPTH + 0.5,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
            for sx in (-1.0, 1.0):
                for lx, ly in _wing_faceplate_mount_coords():
                    with bd.Locations((sx * P.CONSOLE_WING_CENTER_X + lx, ly, -2.0 - P.M3_INSERT_DEPTH)):
                        bd.Cylinder(
                            radius=P.M3_INSERT_PILOT_D / 2.0,
                            height=P.M3_INSERT_DEPTH + 0.5,
                            mode=bd.Mode.SUBTRACT,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        )

        # 13. Bottom M4x6 insert pilots, 4x silicone feet pockets, PCB M3 pilots
        for mx, my in all_floor_m4_pts:
            with bd.Locations((mx, my, -0.2)):
                bd.Cylinder(radius=P.M4_INSERT_PILOT_D / 2.0, height=P.M4_INSERT_DEPTH + 0.2, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        for rx, ry in mount_pattern_coords(*P.CONSOLE_FOOT_PATTERN):
            with bd.Locations((rx, ry, -0.2)):
                bd.Cylinder(radius=P.CONSOLE_FOOT_RECESS_D / 2.0, height=P.CONSOLE_FOOT_RECESS_DEPTH + 0.2, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        for sx, sy in mount_pattern_coords(P.MAIN_PCB_HOLE_PITCH_X, P.MAIN_PCB_HOLE_PITCH_Y):
            with bd.Locations((sx, pcb_cy + sy, P.MAIN_PCB_STANDOFF_Z - P.M3_INSERT_DEPTH)):
                bd.Cylinder(radius=P.M3_INSERT_PILOT_D / 2.0, height=P.M3_INSERT_DEPTH + 0.2, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 14. Standardized Blank Modular Rear I/O Bay (192.6 x 36.6 mm @ Z=24.0 on +Y=+70.0 wall)
        with bd.BuildSketch(bd.Plane(origin=(0.0, rear_wall_yc - 3.0, P.CONSOLE_IO_BAY_Z), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.RectangleRounded(P.CONSOLE_IO_BAY_W, P.CONSOLE_IO_BAY_H, 2.5)
        bd.extrude(amount=6.0, mode=bd.Mode.SUBTRACT)

        for bx in (-P.CONSOLE_IO_MOUNT_X, P.CONSOLE_IO_MOUNT_X):
            for bz in P.CONSOLE_IO_MOUNT_ZS:
                with bd.Locations(bd.Plane(origin=(bx, cd / 2.0 + 0.2, bz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(radius=P.M3_INSERT_PILOT_D / 2.0, height=5.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 15. 3x upper rear cooling louvers (Z = 62.0 mm, X = -42, 0, +42)
        for vx in P.CONSOLE_LOUVER_XS:
            with bd.BuildSketch(bd.Plane(origin=(vx, rear_wall_yc - 3.0, P.CONSOLE_LOUVER_Z), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.RectangleRounded(24.0, 5.0, 2.0)
            bd.extrude(amount=6.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def console_rear_io_plate() -> bd.Part:
    """Bolt-in labeled 4-port USB-C I/O cartridge for console_housing +Y=+70.0 mm bay (Z=24.0)."""
    y_wall_in = P.CONSOLE_D / 2.0 - P.CONSOLE_WALL   # +67.0 mm
    y_wall_out = P.CONSOLE_D / 2.0                   # +70.0 mm
    bz_c = P.CONSOLE_IO_BAY_Z                        # 24.0 mm

    with bd.BuildPart() as bp:
        # Inner locating plug (Y=+67.0..+70.5)
        with bd.BuildSketch(bd.Plane(origin=(0.0, y_wall_in, bz_c), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.RectangleRounded(192.0, 36.0, 2.2)
        bd.extrude(amount=3.5)

        # Outer bolt-on flange (Y=+70.0..+72.0)
        with bd.BuildSketch(bd.Plane(origin=(0.0, y_wall_out, bz_c), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.RectangleRounded(216.0, 42.0, 3.0)
        bd.extrude(amount=2.0)

        # Recessed inner pocket (Y=+67.0..+70.0) leaving 2.0 mm local wall for 90-deg USB-C pigtails
        with bd.BuildSketch(bd.Plane(origin=(0.0, y_wall_in - 0.2, bz_c), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.RectangleRounded(185.0, 28.0, 2.0)
        bd.extrude(amount=3.2, mode=bd.Mode.SUBTRACT)

        # 4x M3 mounting clearance holes at (+/-103.0, Z=13.0 & 35.0)
        for bx in (-P.CONSOLE_IO_MOUNT_X, P.CONSOLE_IO_MOUNT_X):
            for bz in P.CONSOLE_IO_MOUNT_ZS:
                with bd.Locations(bd.Plane(origin=(bx, y_wall_out - 0.5, bz), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(radius=P.M3_CLEAR_D / 2.0, height=3.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 4x symmetrical USB-C bulkheads (28.0 mm M3 pitch) + engraved bold Arial labels
        for lx, label in IO_PLATE_PORTS:
            with bd.BuildSketch(bd.Plane(origin=(lx, y_wall_in - 0.5, 18.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.RectangleRounded(13.0, 7.5, 2.5)
            bd.extrude(amount=6.0, mode=bd.Mode.SUBTRACT)

            for dx in (-14.0, 14.0):
                with bd.Locations(bd.Plane(origin=(lx + dx, y_wall_in - 0.5, 18.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(radius=P.M3_CLEAR_D / 2.0, height=6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

            _engrave_bold_text(
                bd.Plane(origin=(lx, y_wall_out + 2.05, 31.0), z_dir=(0, 1, 0), x_dir=(-1, 0, 0)),
                label,
                font_size=4.4,
                depth=0.65,
            )

    return bp.part


def console_faceplate_center() -> bd.Part:
    """195 x 113 x 2.0 mm recessed center bay plate (printed flat Z=0..2.0 mm)."""
    pw, pd, pt = P.CONSOLE_FACEPLATE_CENTER_W, P.CONSOLE_FACEPLATE_CENTER_D, P.CONSOLE_PLATE_T

    with bd.BuildPart() as bp:
        bd.add(rounded_plate(pw, pd, pt, radius=3.0))

        for ctrl in CENTER_CONTROLS:
            with bd.Locations((ctrl["x"], ctrl["y"], -0.5)):
                bd.Cylinder(radius=ctrl["cutout_d"] / 2.0, height=pt + 1.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            if "pin_xy" in ctrl:
                px, py = ctrl["pin_xy"]
                with bd.Locations((px, py, -0.5)):
                    bd.Cylinder(radius=ctrl["pin_d"] / 2.0, height=pt + 1.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

            lx, ly = ctrl["label_xy"]
            _engrave_bold_text(
                bd.Plane(origin=(lx, ly, pt + 0.05), z_dir=(0, 0, 1), x_dir=(1, 0, 0)),
                ctrl["label"],
                font_size=4.2,
                depth=0.60,
            )

        for mx, my in _center_faceplate_mount_coords():
            with bd.Locations((mx, my, -0.5)):
                bd.Cylinder(radius=P.M3_CLEAR_D / 2.0, height=pt + 1.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

    return bp.part


def console_faceplate_left() -> bd.Part:
    """50 x 132 x 2.0 mm Left Lever Wing plate with 2x lever slots & underside B10K pot hangers.

    Exported upside-down flat on print bed (Z=0..2.0 plate, B10K hangers rising +Z=2.0..34.0)
    so it prints 100% flat with zero supports.
    """
    pw, pd, pt = P.CONSOLE_FACEPLATE_WING_W, P.CONSOLE_FACEPLATE_WING_D, P.CONSOLE_PLATE_T
    # Pot axis sits 24 mm below top surface -> Z = 24.0 in inverted print coordinates (Z=0 = top surface)
    pot_z = abs(P.CONSOLE_POT_CENTER_Z_SLP)
    local_xs = [wx - (-P.CONSOLE_WING_CENTER_X) for wx in LEFT_LEVER_XS]  # -12.0, +14.0

    with bd.BuildPart() as bp:
        bd.add(rounded_plate(pw, pd, pt, radius=3.0))

        # Underside B10K pot hanger brackets (rising +Z from Z=2.0..34.0)
        for lx in local_xs:
            # Inverted X mirror around Y? Keep local X unmirrored if rotated 180 deg around X when installed!
            # Wait: 180 deg around X keeps +X as +X and maps +Y -> -Y, +Z -> -Z.
            # So in print frame, lever slot & label Y is negated (-LEFT_LEVER_Y_SLP = +4.0).
            ly_print = -LEFT_LEVER_Y_SLP
            with bd.Locations((lx + 9.0, ly_print, pt - 0.5)):
                bd.Box(3.0, 26.0, 32.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations(bd.Plane(origin=(lx + 6.5, ly_print, pot_z), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
                bd.Cylinder(radius=P.CONSOLE_POT_SHAFT_D / 2.0, height=5.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations(bd.Plane(origin=(lx + 6.5, ly_print, pot_z + 7.5), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
                bd.Cylinder(radius=1.6, height=5.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

            with bd.BuildSketch(bd.Plane(origin=(lx, ly_print, -0.5), z_dir=(0, 0, 1), x_dir=(1, 0, 0))):
                bd.RectangleRounded(P.CONSOLE_LEVER_SLOT_W, P.CONSOLE_LEVER_SLOT_L, P.CONSOLE_LEVER_SLOT_W / 2.0 - 0.1)
            bd.extrude(amount=pt + 1.0, mode=bd.Mode.SUBTRACT)

        # Engraved THR / AUX labels on front-top surface (Z=0.0 facing down in print pose -> Y_slp=-44.0 when installed)
        for lx, lbl in zip(local_xs, ("THR", "AUX")):
            _engrave_bold_text(
                bd.Plane(origin=(lx, 44.0, -0.05), z_dir=(0, 0, -1), x_dir=(1, 0, 0)),
                lbl,
                font_size=4.4,
                depth=0.60,
            )

        for mx, my in _wing_faceplate_mount_coords():
            with bd.Locations((mx, my, -0.5)):
                bd.Cylinder(radius=P.M3_CLEAR_D / 2.0, height=pt + 1.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

    return bp.part


def console_faceplate_right() -> bd.Part:
    """50 x 132 x 2.0 mm Right Safety Wing plate (22.2 mm E-Stop + 12.2 mm Flip-Guard Master)."""
    pw, pd, pt = P.CONSOLE_FACEPLATE_WING_W, P.CONSOLE_FACEPLATE_WING_D, P.CONSOLE_PLATE_T

    with bd.BuildPart() as bp:
        bd.add(rounded_plate(pw, pd, pt, radius=3.0))

        for ctrl in RIGHT_SAFETY_CONTROLS:
            with bd.Locations((ctrl["x_local"], ctrl["y_local"], -0.5)):
                bd.Cylinder(radius=ctrl["d"] / 2.0, height=pt + 1.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            _engrave_bold_text(
                bd.Plane(origin=(ctrl["x_local"], ctrl["label_y"], pt + 0.05), z_dir=(0, 0, 1), x_dir=(1, 0, 0)),
                ctrl["label"],
                font_size=4.4,
                depth=0.60,
            )

        for mx, my in _wing_faceplate_mount_coords():
            with bd.Locations((mx, my, -0.5)):
                bd.Cylinder(radius=P.M3_CLEAR_D / 2.0, height=pt + 1.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

    return bp.part


def console_lid_housing() -> bd.Part:
    """212 x 132 x 32.0 mm forward-folding 7" protective clamshell lid (Option A open-back shroud).

    Print orientation (Z=0 flat at rear cover mating rim):
      - Z = 0.0..20.0 mm: 20.0 mm rear shroud clearing full 18.3 mm Waveshare 7" PCB + headers (+1.7 mm margin)
      - Z = 15.5..20.0 mm: 4x rear M3 clamp bosses at (+/-100.5, +/-52.0) for console_7in_clamp_bar
      - Z = 17.5..20.0 mm: 194.2 x 112.0 x 2.5 mm underside glass recess
      - Z = 20.0..21.5 mm: 1.5 mm front bezel with 156.0 x 88.0 mm viewing window
      - Z = 21.5..32.0 mm: 10.5 mm perimeter sun-hood skirt (12.0 mm skirt-to-glass -> 22.0 mm closed tray-to-glass)
      - +Y edge (Y=+66): twin M5 hinge knuckles at X=+/-68 mm + subtle 5V USB-C power jumper notch at X=0
    """
    lw, ld, lh = P.LID_W, P.LID_D, P.LID_TOTAL_H
    shroud_h = P.LID_REAR_SHROUD_DEPTH  # 20.0 mm
    bezel_t = P.LID_BEZEL_LIP_T         # 1.5 mm
    wall_x = 2.8                        # 212 - 5.6 = 206.4 mm inner X (clears clamp bars at +/-103.0)
    wall_y = 3.5                        # 132 - 7.0 = 125.0 mm inner Y

    outer = rounded_plate(lw, ld, lh, radius=5.0)
    inner_rear = rounded_plate(lw - 2.0 * wall_x, ld - 2.0 * wall_y, shroud_h + 1.0, radius=3.0)
    inner_hood = rounded_plate(lw - 2.0 * 3.5, ld - 2.0 * 3.5, lh - (shroud_h + bezel_t) + 1.0, radius=3.0)

    with bd.BuildPart() as bp:
        bd.add(outer)

        # Hollow rear PCB/screen cavity (Z = -0.5 .. 20.0)
        with bd.Locations((0.0, 0.0, -0.5)):
            bd.add(inner_rear, mode=bd.Mode.SUBTRACT)

        # Hollow front sun-hood / switch-shield cavity (Z = 21.5 .. 32.5)
        with bd.Locations((0.0, 0.0, shroud_h + bezel_t)):
            bd.add(inner_hood, mode=bd.Mode.SUBTRACT)

        # Viewing window (156.0 x 88.0 mm) through bezel
        with bd.BuildSketch(bd.Plane(origin=(0.0, 0.0, shroud_h - 0.5))):
            bd.RectangleRounded(P.SCREEN_7IN_VIEW_W, P.SCREEN_7IN_VIEW_H, 2.0)
        bd.extrude(amount=bezel_t + 1.5, mode=bd.Mode.SUBTRACT)

        # Underside glass recess (194.2 x 112.0 x 2.5 mm at Z = 17.5 .. 20.0)
        # Note: carve from Z = 17.5 upward by 2.5 mm inside bezel backup? Wait: bezel front is at Z=21.5,
        # glass front face sits at Z = 20.0 (21.5 - 1.5 bezel lip = 20.0!), glass pocket goes Z = 17.5..20.0?
        # Wait: 17.5..20.0 is ALREADY open inside inner_rear! So add a 2.5 mm perimeter frame wall at Z = 17.5..20.0
        # around 194.2 x 112.0 mm to locate the glass laterally!
        with bd.BuildSketch(bd.Plane(origin=(0.0, 0.0, shroud_h - P.SCREEN_7IN_RECESS_DEPTH))):
            bd.RectangleRounded(lw - 2.0 * wall_x + 0.5, ld - 2.0 * wall_y + 0.5, 3.0)
            bd.RectangleRounded(P.SCREEN_7IN_GLASS_W, P.SCREEN_7IN_GLASS_H, 2.0, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=P.SCREEN_7IN_RECESS_DEPTH + 0.2)

        # 4x rear M3 clamp bosses at (+/-100.5, +/-52.0) for console_7in_clamp_bar (Z = 12.5 .. 20.3)
        clamp_pts = [
            (-P.SCREEN_7IN_CLAMP_BOSS_X, P.SCREEN_7IN_CLAMP_BOSS_Y_MIN),
            (P.SCREEN_7IN_CLAMP_BOSS_X, P.SCREEN_7IN_CLAMP_BOSS_Y_MIN),
            (-P.SCREEN_7IN_CLAMP_BOSS_X, P.SCREEN_7IN_CLAMP_BOSS_Y_MAX),
            (P.SCREEN_7IN_CLAMP_BOSS_X, P.SCREEN_7IN_CLAMP_BOSS_Y_MAX),
        ]
        for bx, by in clamp_pts:
            with bd.Locations((bx, by, 12.5)):
                bd.Cylinder(radius=3.3, height=7.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((bx, by, 12.3)):
                bd.Cylinder(radius=P.M3_INSERT_PILOT_D / 2.0, height=5.2, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 4x corner M3 back-cover insert bosses at (+/-82.0, +/-60.5) (Z = 0.0 .. 19.5)
        for cx, cy in LID_COVER_MOUNT_PTS:
            with bd.Locations((cx, cy, 0.0)):
                bd.Cylinder(radius=4.0, height=shroud_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((cx, cy, -0.2)):
                bd.Cylinder(radius=P.M3_INSERT_PILOT_D / 2.0, height=P.M3_INSERT_DEPTH + 0.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Twin M5 hinge knuckles on +Y rear edge at X = +/-68.0 mm (mating to housing hinge bosses)
        # M5 mounting bore along +Y on rear knuckle face (Z_lid = 22.0..32.0 -> Z_slp = 0.0..+10.0)
        for hx in (-P.CONSOLE_HINGE_X, P.CONSOLE_HINGE_X):
            with bd.Locations((hx, ld / 2.0 - 0.5, 22.0)):
                bd.Box(34.0, 4.5, 10.0, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN))
            with bd.Locations(bd.Plane(origin=(hx, ld / 2.0 + 1.5, 27.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(radius=P.M5_CLEAR_D / 2.0, height=8.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER))

        # Subtle 5V USB-C power jumper notch at bottom (+Y) edge near hinge (X=0, Y=+64.5, Z=2.0..9.0)
        with bd.BuildSketch(bd.Plane(origin=(0.0, ld / 2.0 - 4.5, 5.5), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.RectangleRounded(14.0, 6.5, 2.0)
        bd.extrude(amount=6.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def console_lid_back_cover() -> bd.Part:
    """212 x 132 x 3.0 mm stepped armor backplate + 8.0 mm VESA-75 M4 pad (zero trapped voids)."""
    lw, ld, t = P.LID_W, P.LID_D, P.LID_BACK_COVER_T
    pad_t = P.LID_VESA_PAD_T - t  # 5.0 mm external pad -> 8.0 mm total at VESA-75 bosses

    with bd.BuildPart() as bp:
        bd.add(rounded_plate(lw, ld, t, radius=5.0))

        # Raised external VESA-75 armor pad (92 x 92 mm, Z = 3.0 .. 8.0 mm)
        with bd.Locations((0.0, 0.0, t - 0.5)):
            bd.add(rounded_plate(92.0, 92.0, pad_t + 0.5, radius=6.0))

        # 4x VESA-75 M4 insert pilots (75 x 75 mm, 6.5 mm deep from Z=8.0 -> leaves 1.5 mm solid backplate!)
        for vx, vy in mount_pattern_coords(P.MOUNT_PATTERN_VESA75):
            with bd.Locations((vx, vy, P.LID_VESA_PAD_T - P.M4_INSERT_DEPTH)):
                bd.Cylinder(radius=P.M4_INSERT_PILOT_D / 2.0, height=P.M4_INSERT_DEPTH + 0.2, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 4x corner M3 mounting holes + countersinks matching console_lid_housing
        for cx, cy in LID_COVER_MOUNT_PTS:
            with bd.Locations((cx, cy, -0.5)):
                bd.Cylinder(radius=P.M3_CLEAR_D / 2.0, height=t + 1.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((cx, cy, t - 1.5)):
                bd.Cylinder(radius=3.1, height=2.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Clean rear cooling louver vents flanking VESA-75 pad
        for vx in (-78.0, -68.0, -58.0, 58.0, 68.0, 78.0):
            with bd.BuildSketch(bd.Plane(origin=(vx, 0.0, -0.5))):
                bd.RectangleRounded(4.0, 44.0, 1.8)
            bd.extrude(amount=t + 1.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def console_7in_clamp_bar() -> bd.Part:
    """Qty 2/console: Symmetrical rear clamp strap (118 x 14 x 7 mm) with 2.5 mm outer ears for 212 mm lid.

    In local coordinates (mounted at X=+100.5 or rotated 180 deg at X=-100.5):
      - M3 clearance holes at (0.0, +/-52.0 mm) = 104.0 mm pitch
      - Outer ear radius / edge at +2.5 mm (X = 100.5 + 2.5 = 103.0 <= 103.2 mm inner shroud!)
      - Inward stepped retention flange: 6.5 mm wide (X in [-11.5, -5.0]), 2.5 mm step (Z=4.5..7.0)
    """
    with bd.BuildPart() as bp:
        # Inner continuous retention spine (X in [-11.5, -2.5], Y in [-59.0, +59.0], Z=0..4.5)
        with bd.Locations((-7.0, 0.0, 0.0)):
            bd.add(rounded_plate(9.0, 118.0, 4.5, radius=2.0))

        # Main central strap (X in [-11.5, +2.5], Y in [-48.0, +48.0], Z=0..4.5)
        with bd.Locations((-4.5, 0.0, 0.0)):
            bd.add(rounded_plate(14.0, 96.0, 4.5, radius=2.0))

        # Compact 2.5 mm outer M3 mounting ears at (0.0, +/-52.0) (fits inside 212 mm lid cavity)
        for sy in (-1.0, 1.0):
            with bd.Locations((0.0, sy * 52.0, 0.0)):
                bd.Cylinder(radius=2.5, height=4.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((-2.0, sy * 52.0, 0.0)):
                bd.Box(5.0, 5.0, 4.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Inward stepped retention flange (6.5 mm wide X in [-11.5, -5.0], 2.5 mm step Z=4.5..7.0)
        with bd.Locations((-8.25, 0.0, 4.5)):
            bd.add(rounded_plate(6.5, 108.0, 2.5, radius=1.5))

        # 2x M3 clearance holes at (0.0, +/-52.0 mm)
        for sy in (-1.0, 1.0):
            with bd.Locations((0.0, sy * 52.0, -0.5)):
                bd.Cylinder(radius=P.M3_CLEAR_D / 2.0, height=6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

    return bp.part


def console_desk_edge_lip() -> bd.Part:
    """Bolt-on 240 mm wide front desk-edge anti-slide stop lip + under-desk thumb-screw clamp block.

    Built in console_housing alignment:
      - Top flange bolts under Z=0 at X=+/-80.0, Y=-55.0 (Z=-5.0..0.0, Y=-70.0..-45.0)
      - Front vertical stop lip cradles -Y=-70.0 console face (Z=-48.0..+6.0, Y=-76.3..-70.3)
      - Lower under-desk thumb-screw clamp block (Z=-48.0..-40.0, Y=-76.3..-38.0) w/ M6 insert boss @ (0,-52)
    """
    w = P.CONSOLE_DESK_LIP_W  # 240.0 mm
    with bd.BuildPart() as bp:
        # Top mounting flange under front of console (Z=-5.0..0.0)
        with bd.Locations((0.0, -57.5, -5.0)):
            bd.add(rounded_plate(w, 25.0, 5.0, radius=3.0))

        # Front vertical anti-slide stop lip & desk drop apron (Z=-48.0..+6.0, Y=-76.3..-70.3)
        with bd.Locations((0.0, -73.3, -48.0)):
            bd.add(rounded_plate(w, 6.0, 54.0, radius=2.5))

        # Bridge connecting flange to vertical lip seamlessly (Z=-5.0..0.0, Y=-73.3..-67.5)
        with bd.Locations((0.0, -70.4, -5.0)):
            bd.Box(w - 4.0, 6.2, 5.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Integrated under-desk thumb-screw clamp block (96 mm wide, Z=-48.0..-39.0, Y=-76.3..-38.0)
        with bd.Locations((0.0, -57.15, -48.0)):
            bd.add(rounded_plate(96.0, 38.3, 9.0, radius=4.0))

        # Twin triangular gussets reinforcing vertical apron to lower clamp block
        for gx in (-40.0, 40.0):
            with bd.BuildSketch(bd.Plane(origin=(gx, 0.0, 0.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
                with bd.BuildLine():
                    bd.Polyline([(-70.5, -39.0), (-50.0, -39.0), (-70.5, -18.0), (-70.5, -39.0)])
                bd.make_face()
            bd.extrude(amount=3.0, both=True)

        # 2x M4 mounting holes + counterbores at (X=+/-80.0, Y=-55.0)
        for mx in (-P.CONSOLE_DESK_LIP_MOUNT_X, P.CONSOLE_DESK_LIP_MOUNT_X):
            with bd.Locations((mx, P.CONSOLE_DESK_LIP_MOUNT_Y, -5.5)):
                bd.Cylinder(radius=P.M4_CLEAR_D / 2.0, height=6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((mx, P.CONSOLE_DESK_LIP_MOUNT_Y, -5.2)):
                bd.Cylinder(radius=4.3, height=2.4, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Under-desk M6 thumb-screw bore (6.4 mm clearance / M6 heat-set insert pilot 8.0 mm at (0, -52.0))
        with bd.Locations((0.0, -52.0, -48.5)):
            bd.Cylinder(radius=4.0, height=10.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

    return bp.part


def console_cat_dial_knob() -> bd.Part:
    """Tier 1: Slim 30.0 mm OD x 13.5 mm tall knurled CAT Range/RPM dial knob (EC11 D-shaft)."""
    od, h = P.CONSOLE_CAT_KNOB_OD, P.CONSOLE_CAT_KNOB_H
    r = od / 2.0

    with bd.BuildPart() as bp:
        # Base skirt & knurled cylindrical grip (Z=0..11.5)
        bd.Cylinder(radius=r, height=h - 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Tapered upper cap (Z=11.5..13.5)
        with bd.Locations((0.0, 0.0, h - 2.0)):
            bd.Cone(bottom_radius=r, top_radius=r - 1.5, height=2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 24 vertical perimeter knurl flutes
        for i in range(24):
            ang = math.radians(i * 15.0)
            kx, ky = r * math.cos(ang), r * math.sin(ang)
            with bd.Locations((kx, ky, 1.5)):
                bd.Cylinder(radius=0.75, height=h - 3.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Top pointer index groove along +Y
        with bd.Locations((0.0, r * 0.55, h - 0.8)):
            bd.Box(1.8, r * 0.70, 1.2, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # EC11 6 mm D-shaft bore from bottom (Z=0..10.5, leaves 3.0 mm solid top cap)
        bd.add(d_bore_cutter(P.CONSOLE_DSHAFT_D, P.CONSOLE_DSHAFT_FLAT - P.CONSOLE_DSHAFT_D / 2.0, 10.5), mode=bd.Mode.SUBTRACT)

    return bp.part


def console_ignition_wing_knob() -> bd.Part:
    """Tier 1: Slim 27.0 mm wide x 13.0 mm tall flat CAT ignition wing-pointer (D-shaft)."""
    w, h = P.CONSOLE_WING_KNOB_W, P.CONSOLE_WING_KNOB_H

    with bd.BuildPart() as bp:
        # Round hub collar (OD 15.0 mm, Z=0..13.0)
        bd.Cylinder(radius=7.5, height=h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 27.0 mm flat CAT pointer wing (Z=4.0..13.0)
        with bd.Locations((0.0, 0.0, 4.0)):
            bd.add(rounded_plate(7.5, w, h - 4.0, radius=3.5))

        # Tapered front pointer chamfer on +Y tip
        with bd.Locations((0.0, w / 2.0 - 2.0, h - 1.2)):
            bd.Box(2.0, 6.0, 1.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 6 mm D-shaft bore from bottom (Z=0..10.0, leaves 3.0 mm solid top cap)
        bd.add(d_bore_cutter(P.CONSOLE_DSHAFT_D, P.CONSOLE_DSHAFT_FLAT - P.CONSOLE_DSHAFT_D / 2.0, 10.0), mode=bd.Mode.SUBTRACT)

    return bp.part


def console_lever_arm() -> bd.Part:
    """Excavator throttle/aux lever arm (3.2 mm neck for 4 mm slot, 6 mm D-shaft hub)."""
    with bd.BuildPart() as bp:
        with bd.Locations(bd.Plane(origin=(-5.0, 0.0, 0.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(radius=8.0, height=10.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        with bd.Locations((0.0, 0.0, 0.0)):
            bd.Box(3.2, 10.0, 56.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        with bd.Locations((0.0, 0.0, 56.0)):
            bd.Box(3.2, 8.0, 10.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        with bd.Locations(bd.Plane(origin=(-5.5, 0.0, 0.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(
                radius=P.CONSOLE_DSHAFT_D / 2.0,
                height=11.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((0.0, 2.35, 0.0)):
            bd.Box(10.0, 1.5, 5.0)

        with bd.Locations((0.0, 0.0, -8.5)):
            bd.Cylinder(radius=1.4, height=7.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        with bd.Locations(bd.Plane(origin=(-3.0, 0.0, 61.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(radius=1.6, height=6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

    return bp.part


def console_lever_knob() -> bd.Part:
    """Ergonomic excavator T-grip knob for console_lever_arm (22 mm wide for 26 mm lever pitch)."""
    with bd.BuildPart() as bp:
        with bd.Locations(bd.Plane(origin=(-11.0, 0.0, 9.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(radius=9.0, height=22.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((0.0, 0.0, 0.0)):
            bd.add(rounded_plate(12.0, 14.0, 10.0, radius=3.5))

        with bd.Locations((0.0, 0.0, -0.5)):
            bd.Box(3.5, 8.3, 11.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations(bd.Plane(origin=(-8.0, 0.0, 5.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(
                radius=P.M3_CLEAR_D / 2.0,
                height=16.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part


def console_devkit_cradle() -> bd.Part:
    """Optional bolt-in ESP32-S3-DevKitC-1 cradle for console_housing M3 standoffs (74 x 50 x 11 mm).

    Mounts onto console_housing's existing 62 x 42 mm M3 standoffs at (0, 0, Z=12.0).
    Twin raised rails (64 x 2.5 mm, Z=3.0..11.0 at Y=+/-6.25 mm) form a 10.0 mm center SMD
    clearance trough while keeping outer sides (|Y| > 7.5 mm) and both USB-C ends completely
    open so 22.86 mm / 25.4 mm header rows (pins up or down) and 62-70 mm clones fit freely.
    """
    plate_w = 74.0
    plate_l = 50.0
    plate_t = 3.0
    rail_l = 64.0
    rail_w = 2.5
    rail_y_center = 6.25
    rail_top_z = 11.0

    with bd.BuildPart() as bp:
        # 1. Base plate (74.0 x 50.0 x 3.0 mm, Z=0..3.0)
        bd.add(rounded_plate(plate_w, plate_l, plate_t, radius=3.0))

        # 2. Twin raised support rails along X (Z=3.0..11.0, 0.5 mm overlap into base plate)
        for sy in (-1.0, 1.0):
            with bd.Locations((0.0, sy * rail_y_center, plate_t - 0.5)):
                bd.Box(
                    rail_l,
                    rail_w,
                    (rail_top_z - plate_t) + 0.5,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # 3. 4x M3 clearance holes at exact main_controller standoff pattern (+/-31.0, +/-21.0 mm)
        for hx, hy in mount_pattern_coords(P.MAIN_PCB_HOLE_PITCH_X, P.MAIN_PCB_HOLE_PITCH_Y):
            with bd.Locations((hx, hy, -0.5)):
                bd.Cylinder(
                    radius=P.M3_CLEAR_D / 2.0,
                    height=plate_t + 1.0,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # 4. 4x zip-tie pass-through slots (5.0 x 2.4 mm) at (X=+/-18.0 mm, Y=+/-9.5 mm)
        for sx in (-18.0, 18.0):
            for sy in (-9.5, 9.5):
                with bd.BuildSketch(bd.Plane(origin=(sx, sy, -0.5))):
                    bd.RectangleRounded(5.0, 2.4, 0.8)
                bd.extrude(amount=plate_t + 1.0, mode=bd.Mode.SUBTRACT)

    return bp.part
