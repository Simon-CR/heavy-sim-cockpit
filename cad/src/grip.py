"""Real-scale industrial Engcon/Caldaro/Danfoss ergonomic split grips (158 mm, 26-deg thumb faceplate).

Standardized world orientation:
  -Y = Operator (thumb saddle, R1/R2 rollers, 3x thumb buttons, 60 mm palm/wrist shelf)
  +Y = Desk / Front (index_trigger, pinky shift switch)
  +Z = Up (height = 158.0 mm)

Exports:
- build_grip_outer_solid(): Shared outer ergonomic body (used by grip_fit_test_left).
- grip_left_front(), grip_left_back()
- grip_right_front(), grip_right_back()
- grip_tpu_palm_pad_left(), grip_tpu_palm_pad_right()
- grip_tpu_finger_pad_left(), grip_tpu_finger_pad_right()
- thumb_roller_wheel()
- index_trigger()
- thumb_button_cap()
"""

from __future__ import annotations

import functools
import math
import build123d as bd
from . import params as P


# 26-deg tilted thumb faceplate plane & control layout (Left grip local frame)
THUMB_ORIGIN = (16.5, -20.5, 134.0)
R1_BASE = (-13.0, 2.5, -6.5)        # (u, v_base, w) -> Z_wheel=0 at v=+2.5, pocket v in [-2.05, +15.35]
R2_BASE = (4.0, -18.0, -6.5)        # (u_base, v, w) -> Z_wheel=0 at u=+4.0, pocket u in [-0.55, +16.85]
THUMB_BTNS_UV = [
    (13.0, 11.0),                   # SW1: Top-right thumb button
    (14.0, -1.5),                   # SW2: Mid-right thumb button
    (-16.5, -15.0),                 # SW3: Lower-left thumb button
]
PINKY_POS = (1.5, 18.0, 44.0)       # SW5: Pinky shift on +Y lower waist
TRIGGER_POS = (13.0, 16.0, 108.0)   # SW4: Index trigger pivot on +Y upper neck

# 75A TPU comfort pad retention tab Z heights & pull-through mushroom nipple (X, Z) coords
PALM_TAB_ZS = (44.0, 78.0)
PALM_NIPPLES_XZ = ((2.0, 42.0), (9.0, 72.0), (4.0, 85.0))
FINGER_TAB_ZS = (68.5,)
FINGER_NIPPLES_XZ = ((6.0, 61.0), (9.0, 76.0))

# Optional 10.0 x 3.4 mm LRA/ERM haptic coin-motor retention cradle on inner lower-palm back wall
COIN_MOTOR_D = 10.0
COIN_MOTOR_H = 3.4
COIN_MOTOR_CRADLE_XZ = (-2.5, 32.0)
COIN_MOTOR_CRADLE_OD = 14.6
COIN_MOTOR_CRADLE_ID = 10.6
COIN_MOTOR_CRADLE_DEPTH = 3.6
COIN_MOTOR_NOTCH_W = 3.5


def thumb_faceplate_plane(w_offset: float = 0.0) -> bd.Plane:
    """Return the 26-deg tilted thumb faceplate plane (+z_dir toward operator, +y_dir up slope)."""
    ang = math.radians(P.GRIP_THUMB_TILT_DEG)
    n = (0.0, -math.cos(ang), math.sin(ang))
    origin = (
        THUMB_ORIGIN[0],
        THUMB_ORIGIN[1] + n[1] * w_offset,
        THUMB_ORIGIN[2] + n[2] * w_offset,
    )
    return bd.Plane(origin=origin, z_dir=n, x_dir=(1.0, 0.0, 0.0))


def _teardrop_face(
    plane: bd.Plane,
    w_x: float,
    d_y: float,
    front_ratio: float = 0.74,
) -> bd.Face:
    """Create a clean analytical teardrop face (+Y narrower finger wrap, -Y fuller palm heel)."""
    wb = max(3.0, w_x / 2.0)
    wf = max(2.2, (w_x * front_ratio) / 2.0)
    hy = max(3.0, d_y / 2.0)
    r = min(wf * 0.85, hy * 0.85)
    with bd.BuildSketch(plane) as sk:
        with bd.BuildLine():
            bd.Polyline([(-wb, -hy), (wb, -hy), (wf, hy), (-wf, hy), (-wb, -hy)])
        bd.make_face()
        bd.fillet(sk.vertices(), radius=r)
    return sk.sketch.faces()[0]


@functools.lru_cache(maxsize=6)
def build_grip_outer_solid(wall_inset: float = 0.0) -> bd.Part:
    """Build the 158 mm industrial Engcon/Caldaro teardrop ergonomic body with 26-deg thumb faceplate.

    - wall_inset == 0.0: Full outer ergonomic body with lower palm shelf, brow shrouds, and bottom flange.
    - wall_inset < 0.0 (e.g. -0.4): Uniformly expanded outer shell for proud 75A TPU comfort pad contour.
    - 0.0 < wall_inset < 2.5 (e.g. 1.5): Uniformly inset recess core keeping exact 8-station spline curvature.
    - wall_inset >= 2.5 (e.g. 3.0): Hollowed inner cavity core (3.5 mm barrel wall, trimmed below Z=28 / above Z=152.5).
    """
    # Stations: (z, cx, cy, width_x, depth_y, front_ratio)
    stations = [
        (5.5, 0.0, 0.0, 28.0, 28.0, 1.00),         # Neck above 24 mm flange
        (22.0, -3.0, -2.0, 44.0, 42.0, 0.82),      # Lower palm transition
        (44.0, 3.0, -1.0, 45.0, 42.0, 0.74),       # Lower pinky waist (clears 26x36 PCB + 2 mm TPU pocket wall)
        (76.0, 7.5, 0.0, 45.0, 48.0, 0.74),        # 45x48 mm contoured palm barrel (houses 36x26 PCB)
        (104.0, 13.0, 1.0, 43.0, 45.0, 0.74),      # Upper neck / index trigger collar
        (126.0, 16.5, -5.0, 56.0, 48.0, 0.82),     # 56 mm wide thumb head flare
        (146.0, 18.0, -2.0, 52.0, 40.0, 0.85),     # Sloped upper thumb head
        (158.0, 19.0, 2.0, 34.0, 26.0, 1.00),      # 158 mm top crown
    ]

    eff_inset = wall_inset + 0.5 if wall_inset >= 2.5 else wall_inset
    faces = []
    for z, x0, y0, w, d, fr in stations:
        w_eff = max(6.0, w - 2.0 * eff_inset)
        d_eff = max(6.0, d - 2.0 * eff_inset)
        plane = bd.Plane(origin=(x0, y0, z), z_dir=(0, 0, 1), x_dir=(1, 0, 0))
        faces.append(_teardrop_face(plane, w_eff, d_eff, front_ratio=fr))

    body = bd.loft(faces)

    # Slice flat 26-deg thumb faceplate onto the upper thumb head (w > 0 above Z~114)
    face_offset = -wall_inset if wall_inset > 0.0 else 0.0
    tp = thumb_faceplate_plane(face_offset)
    with bd.BuildPart() as bp:
        bd.add(body)
        with bd.Locations(tp):
            with bd.Locations((0.0, 0.0, 0.0)):
                bd.Box(80.0, 62.0, 30.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        if wall_inset >= 2.5:
            # Keep solid flange/palm shelf transition below Z=28 and solid top crown above Z=152.5
            with bd.Locations((0.0, 0.0, 28.0)):
                bd.Box(120.0, 120.0, 40.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
            with bd.Locations((0.0, 0.0, 152.5)):
                bd.Box(120.0, 120.0, 20.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        if wall_inset == 0.0:
            # Integrated 60 mm lower ergonomic palm/wrist shelf (Z = 12..28 mm)
            shelf_faces = [
                _teardrop_face(bd.Plane((0.0, 0.0, 10.0)), 32.0, 32.0, 0.90),
                _teardrop_face(bd.Plane((-7.0, -5.0, 19.0)), 60.0, 44.0, 0.85),
                _teardrop_face(bd.Plane((-1.0, -2.0, 29.0)), 42.0, 40.0, 0.80),
            ]
            bd.add(bd.loft(shelf_faces))

            # Add raised protective brow shrouds over R1/R2 MT6701 pod upper edges (w=0..+3.0 mm)
            # so 18x18 mm pods stay 100% enclosed while roller drums protrude +2.5 mm proud of faceplate
            with bd.Locations(tp):
                with bd.Locations((R1_BASE[0], R1_BASE[1] - 4.5, -2.0)):
                    bd.Box(22.0, 5.5, 5.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                with bd.Locations((R2_BASE[0] - 4.5, R2_BASE[1], -2.0)):
                    bd.Box(5.5, 22.0, 5.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

            # Bottom 24 mm mount flange (Z=0..5.5 mm) + smooth 27 mm collar blend
            bd.Cylinder(
                radius=P.GRIP_FLANGE_OD / 2.0,
                height=5.5,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            bd.Cylinder(
                radius=13.5,
                height=6.2,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part


def _tactile_switch_cradle(depth_start: float = 5.5) -> tuple[bd.Part, bd.Part]:
    """Return (cradle_solid, pocket_cutter) along -Z from Z=-depth_start..-(depth_start+6.5) for 6x6 switch."""
    with bd.BuildPart() as solid_bp:
        with bd.Locations((0.0, 0.0, -depth_start)):
            bd.Box(10.0, 10.0, 6.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    with bd.BuildPart() as cut_bp:
        # 6.4 x 6.4 mm switch body pocket (depth_start..depth_start+4.2) + wire slot on +Y side
        with bd.Locations((0.0, 0.0, -depth_start + 0.5)):
            bd.Box(6.4, 6.4, 4.7, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        with bd.Locations((0.0, 3.8, -depth_start - 1.5)):
            bd.Box(4.0, 4.0, 5.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    return solid_bp.part, cut_bp.part


def _y_at_xz(part: bd.Part, x: float, z: float, side: str) -> float:
    """Return exact outer/inner surface Y coordinate of `part` at (x, z) on 'back' (-Y) or 'front' (+Y)."""
    sec = bd.section(part, bd.Plane((0.0, 0.0, z)))
    line = bd.Edge.make_line((x, -45.0, z), (x, 45.0, z))
    pts = sec.intersect(line)
    ys = sorted(v.Y for v in pts.vertices())
    if not ys:
        raise RuntimeError(f"No intersection at X={x}, Z={z} on side={side}")
    return ys[0] if side == "back" else ys[-1]


def _nipple_clearance_y(cavity: bd.Part, x: float, z: float, side: str) -> float:
    """Return extreme Y of inner cavity across a 2.2 mm radius neighborhood so mushroom heads clear curved walls."""
    r = P.GRIP_TPU_NIPPLE_HEAD_OD / 2.0
    ys = []
    for dx in (-r, 0.0, r):
        for dz in (-r, 0.0, r):
            if dx * dx + dz * dz <= r * r + 0.02:
                ys.append(_y_at_xz(cavity, x + dx, z + dz, side))
    return max(ys) if side == "back" else min(ys)


def _make_box(x_lo: float, x_hi: float, y_lo: float, y_hi: float, z_lo: float, z_hi: float) -> bd.Solid:
    """Create a standalone axis-aligned Solid box without touching any active BuildPart context."""
    return bd.Solid.make_box(x_hi - x_lo, y_hi - y_lo, z_hi - z_lo).translate((x_lo, y_lo, z_lo))


def _apply_pad_pocket_cuts(
    recess_core: bd.Part,
    cavity: bd.Part,
    side: str,
    z_min: float,
    z_max: float,
    tab_zs: tuple[float, ...],
    nipples_xz: tuple[tuple[float, float], ...],
) -> None:
    """Subtract 1.5 mm recessed comfort pocket, 1.1 mm seam tab pockets, and 3.2 mm nipple holes inside BuildPart."""
    is_back = side == "back"
    y_lo = -60.0 if is_back else P.GRIP_TPU_SEAM_FRAME_Y
    y_hi = -P.GRIP_TPU_SEAM_FRAME_Y if is_back else 60.0
    pocket_mask = _make_box(-60.0, 60.0, y_lo, y_hi, z_min, z_max)
    bd.add(pocket_mask - recess_core, mode=bd.Mode.SUBTRACT)

    tab_half_z = P.GRIP_TPU_TAB_Z_H / 2.0 + 0.15
    for tz in tab_zs:
        tz_lo, tz_hi = tz - tab_half_z, tz + tab_half_z
        if is_back:
            b_lo, b_hi = -(P.GRIP_TPU_SEAM_FRAME_Y + 0.1), -P.GRIP_TPU_TAB_POCKET_Y + 0.1
            s_lo, s_hi = -P.GRIP_TPU_TAB_POCKET_Y, 0.2
        else:
            b_lo, b_hi = P.GRIP_TPU_TAB_POCKET_Y - 0.1, P.GRIP_TPU_SEAM_FRAME_Y + 0.1
            s_lo, s_hi = -0.2, P.GRIP_TPU_TAB_POCKET_Y

        bridge_mask = _make_box(-60.0, 60.0, b_lo, b_hi, tz_lo, tz_hi)
        seam_mask = _make_box(-60.0, 60.0, s_lo, s_hi, tz_lo, tz_hi)
        bd.add(bridge_mask - recess_core, mode=bd.Mode.SUBTRACT)
        bd.add(seam_mask - cavity, mode=bd.Mode.SUBTRACT)

    hole_r = P.GRIP_TPU_NIPPLE_HOLE_D / 2.0
    y_dir = (0.0, 1.0, 0.0) if is_back else (0.0, -1.0, 0.0)
    for nx, nz in nipples_xz:
        yr = _y_at_xz(recess_core, nx, nz, side)
        yc = _nipple_clearance_y(cavity, nx, nz, side)
        y_start = yr - 1.5 if is_back else yr + 1.5
        hole_len = abs(yc - yr) + 3.5
        with bd.Locations(bd.Plane(origin=(nx, y_start, nz), z_dir=y_dir, x_dir=(1, 0, 0))):
            bd.Cylinder(
                radius=hole_r,
                height=hole_len,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )


def _build_tpu_pad(
    side: str,
    z_min: float,
    z_max: float,
    tab_zs: tuple[float, ...],
    nipples_xz: tuple[tuple[float, float], ...],
) -> bd.Part:
    """Build a 1.9 mm thick 3D-contoured 75A TPU comfort pad (+0.4 mm proud) with seam tabs and mushroom nipples."""
    is_back = side == "back"
    recess_core = build_grip_outer_solid(wall_inset=P.GRIP_TPU_RECESS_DEPTH)
    pad_outer = build_grip_outer_solid(wall_inset=-P.GRIP_TPU_PROUD_HEIGHT)
    cavity = build_grip_outer_solid(wall_inset=3.0)
    tab_outer = build_grip_outer_solid(wall_inset=0.5)
    tab_inner = build_grip_outer_solid(wall_inset=2.8)

    y_lo = -60.0 if is_back else P.GRIP_TPU_SEAM_FRAME_Y
    y_hi = -P.GRIP_TPU_SEAM_FRAME_Y if is_back else 60.0
    z_lo = z_min + P.GRIP_TPU_Z_TRIM
    z_hi = z_max - P.GRIP_TPU_Z_TRIM
    main_mask = _make_box(-60.0, 60.0, y_lo, y_hi, z_lo, z_hi)

    with bd.BuildPart() as bp:
        bd.add((pad_outer - recess_core) & main_mask)

        tab_half_z = P.GRIP_TPU_TAB_Z_H / 2.0
        for tz in tab_zs:
            tz_lo, tz_hi = tz - tab_half_z, tz + tab_half_z
            if is_back:
                w_lo, w_hi = -3.2, -0.02
                f_lo, f_hi = -P.GRIP_TPU_TAB_T, -0.02
            else:
                w_lo, w_hi = 0.02, 3.2
                f_lo, f_hi = 0.02, P.GRIP_TPU_TAB_T
            wing_mask = _make_box(-60.0, 60.0, w_lo, w_hi, tz_lo, tz_hi)
            foot_mask = _make_box(-60.0, 60.0, f_lo, f_hi, tz_lo, tz_hi)
            bd.add((tab_outer - recess_core) & wing_mask)
            bd.add((tab_outer - tab_inner) & foot_mask)

        stem_r = P.GRIP_TPU_NIPPLE_STEM_D / 2.0
        head_r1 = P.GRIP_TPU_NIPPLE_HEAD_OD / 2.0
        head_r2 = P.GRIP_TPU_NIPPLE_HEAD_TIP_OD / 2.0
        y_dir = (0.0, 1.0, 0.0) if is_back else (0.0, -1.0, 0.0)
        for nx, nz in nipples_xz:
            yr = _y_at_xz(recess_core, nx, nz, side)
            yc = _nipple_clearance_y(cavity, nx, nz, side)
            if is_back:
                y_start = yr - 1.30
                y_end = max(yr + 2.20, yc + 0.08)
                stem_len = y_end - y_start
                head_start = y_end - 0.05
            else:
                y_start = yr + 1.30
                y_end = min(yr - 2.20, yc - 0.08)
                stem_len = y_start - y_end
                head_start = y_end + 0.05

            with bd.Locations(bd.Plane(origin=(nx, y_start, nz), z_dir=y_dir, x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=stem_r,
                    height=stem_len,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            with bd.Locations(bd.Plane(origin=(nx, head_start, nz), z_dir=y_dir, x_dir=(1, 0, 0))):
                bd.Cone(
                    bottom_radius=head_r1,
                    top_radius=head_r2,
                    height=P.GRIP_TPU_NIPPLE_HEAD_H,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

    return bp.part


@functools.lru_cache(maxsize=1)
def _build_left_grip_complete_halves() -> tuple[bd.Part, bd.Part]:
    """Construct grip_left_front (Y >= 0) and grip_left_back (Y <= 0) cleanly."""
    outer = build_grip_outer_solid(wall_inset=0.0)
    recess_core = build_grip_outer_solid(wall_inset=P.GRIP_TPU_RECESS_DEPTH)
    cavity = build_grip_outer_solid(wall_inset=3.0)

    with bd.BuildPart() as hollowed:
        bd.add(outer)
        bd.add(cavity, mode=bd.Mode.SUBTRACT)
        # Continuous 10 mm open wire channel from Z=0 up into the cavity
        with bd.Locations((0.0, 0.0, -0.5)):
            bd.Cylinder(
                radius=P.SHAFT_ID / 2.0,
                height=36.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    split_box_front = bd.Box(240.0, 150.0, 220.0, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN)).move(
        bd.Location((0.0, 0.0, -10.0))
    )
    split_box_back = bd.Box(240.0, 150.0, 220.0, align=(bd.Align.CENTER, bd.Align.MAX, bd.Align.MIN)).move(
        bd.Location((0.0, 0.0, -10.0))
    )

    # 4x Clamshell M3 bolt positions (clear of wire channel, PCB, trigger, pinky, and rollers)
    clamshell_bolts = [
        (-19.0, 22.0),
        (11.0, 22.0),
        (-2.5, 102.0),
        (29.0, 102.0),
    ]

    # ------------------------------------------------------------------
    # FRONT HALF (Y >= 0): index_trigger + microswitch cradle, pinky shift + cradle
    # ------------------------------------------------------------------
    with bd.BuildPart() as front_bp:
        bd.add(hollowed.part & split_box_front)
        # Bottom flange M3 insert at (0, +8.5)
        with bd.Locations((0.0, P.GRIP_FLANGE_BOLT_R, -0.2)):
            bd.Cylinder(
                radius=P.M3_INSERT_PILOT_D / 2.0,
                height=P.M3_INSERT_DEPTH + 0.7,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # Clamshell bosses & M3 insert pilots
        for bx, bz in clamshell_bolts:
            with bd.Locations(bd.Plane(origin=(bx, -1.0, bz), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.M3_BOSS_OD / 2.0,
                    height=9.0,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
                bd.Cylinder(
                    radius=P.M3_INSERT_PILOT_D / 2.0,
                    height=P.M3_INSERT_DEPTH + 1.5,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # Index trigger microswitch cradle (SW4) anchored solidly to +Y inner wall (Y=20..22.5)
        # Sits below trigger upper arm (Z=88..102, Y=9..16.5)straddling the 8.4 mm trigger slot
        with bd.Locations((TRIGGER_POS[0], 15.5, 95.0)):
            bd.Box(12.4, 14.0, 15.0)
        with bd.Locations((TRIGGER_POS[0], 13.5, 95.5)):
            bd.Box(6.4, 7.2, 13.2, mode=bd.Mode.SUBTRACT)
            # Wire exit downward (-Z)
            with bd.Locations((0.0, -2.0, -7.0)):
                bd.Box(4.0, 4.0, 5.0, mode=bd.Mode.SUBTRACT)

        # Index trigger slot on +Y front face (clears Z=87..113, Y=10..36)
        with bd.Locations((TRIGGER_POS[0], 23.0, 100.0)):
            bd.Box(8.4, 26.0, 26.0, mode=bd.Mode.SUBTRACT)
        # Trigger pivot pin hole along X at (X=13.0, Y=16.0, Z=108.0)
        with bd.Locations(bd.Plane(origin=(4.0, TRIGGER_POS[1], TRIGGER_POS[2]), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(
                radius=1.6,
                height=18.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Pinky shift (SW5) stepped bore + internal 6x6 tactile switch backstop cradle (tied solidly into Y=17..20 wall)
        pinky_plane = bd.Plane(origin=(PINKY_POS[0], 20.0, PINKY_POS[2]), z_dir=(0, 1, 0), x_dir=(1, 0, 0))
        with bd.Locations(pinky_plane):
            with bd.Locations((0.0, 0.0, -2.5)):
                bd.Box(10.0, 10.0, 9.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
            with bd.Locations((0.0, 0.0, -5.5)):
                bd.Box(6.4, 6.4, 4.2, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
            with bd.Locations((0.0, 3.8, -6.5)):
                bd.Box(4.0, 4.0, 4.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
            with bd.Locations((0.0, 0.0, -6.0)):
                bd.Cylinder(radius=4.2, height=8.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((0.0, 0.0, -5.5)):
                bd.Cylinder(radius=5.2, height=3.5, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Front middle/ring finger-wrap 1.5 mm recessed comfort pocket + seam tab pockets + 3.2 mm nipple holes
        _apply_pad_pocket_cuts(
            recess_core,
            cavity,
            side="front",
            z_min=P.GRIP_TPU_FINGER_Z_MIN,
            z_max=P.GRIP_TPU_FINGER_Z_MAX,
            tab_zs=FINGER_TAB_ZS,
            nipples_xz=FINGER_NIPPLES_XZ,
        )

    front_part = front_bp.part & split_box_front

    # ------------------------------------------------------------------
    # BACK HALF (Y <= 0): 26-deg thumb saddle, 17.4 mm roller pockets, pods, 3x switch cradles, PCB
    # ------------------------------------------------------------------
    tp = thumb_faceplate_plane(0.0)
    # Reinforcement block behind 26-deg faceplate, strictly trimmed to outer solid
    with bd.BuildPart() as reinf_bp:
        with bd.Locations(tp):
            with bd.Locations((0.0, 0.0, -25.0)):
                bd.Box(68.0, 64.0, 28.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    reinf_trimmed = reinf_bp.part & outer

    with bd.BuildPart() as back_bp:
        bd.add(hollowed.part & split_box_back)
        bd.add(reinf_trimmed)

        # Bottom flange M3 insert at (0, -8.5)
        with bd.Locations((0.0, -P.GRIP_FLANGE_BOLT_R, -0.2)):
            bd.Cylinder(
                radius=P.M3_INSERT_PILOT_D / 2.0,
                height=P.M3_INSERT_DEPTH + 0.7,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Clamshell bosses starting at Y=+1.0
        for bx, bz in clamshell_bolts:
            with bd.Locations(bd.Plane(origin=(bx, 1.0, bz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.M3_BOSS_OD / 2.0,
                    height=11.0,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # Internal grip_control_pcb (26x36 mm in XZ, centered at X=8.5, Z=74.0, F.Cu at Y=-2.5)
        pcb_cx, pcb_cz = 8.5, 74.0
        with bd.BuildPart() as pcb_bosses_bp:
            for dx, dz in [(-9.0, -14.0), (9.0, 14.0)]:
                with bd.Locations(bd.Plane(origin=(pcb_cx + dx, -24.0, pcb_cz + dz), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(
                        radius=P.M25_BOSS_OD / 2.0,
                        height=19.9,  # Stops at Y = -4.1 (B.Cu face, F.Cu at Y=-2.5!)
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
        bd.add(pcb_bosses_bp.part & outer)
        for dx, dz in [(-9.0, -14.0), (9.0, 14.0)]:
            with bd.Locations(bd.Plane(origin=(pcb_cx + dx, -12.5, pcb_cz + dz), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.M25_SELFTAP_PILOT_D / 2.0,
                    height=8.8,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # Optional 10.0 x 3.4 mm LRA/ERM haptic coin-motor retention cradle on inner lower-palm back wall
        hm_x, hm_z = COIN_MOTOR_CRADLE_XZ
        hm_y_wall = _y_at_xz(cavity, hm_x, hm_z, "back")
        with bd.BuildPart() as haptic_cup_bp:
            with bd.Locations(bd.Plane(origin=(hm_x, hm_y_wall - 1.8, hm_z), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=COIN_MOTOR_CRADLE_OD / 2.0,
                    height=1.8 + COIN_MOTOR_CRADLE_DEPTH,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
        bd.add(haptic_cup_bp.part & outer)

    with bd.BuildPart() as back_cut:
        bd.add(back_bp.part)

        # Carve 10.6 mm coin-motor pocket from inner back wall (+Y) + 3.5 mm +Z wire-exit notch toward PCB
        with bd.Locations(bd.Plane(origin=(hm_x, hm_y_wall, hm_z), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(
                radius=COIN_MOTOR_CRADLE_ID / 2.0,
                height=COIN_MOTOR_CRADLE_DEPTH + 1.4,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((hm_x, hm_y_wall, hm_z + 4.5)):
            bd.Box(
                COIN_MOTOR_NOTCH_W,
                COIN_MOTOR_CRADLE_DEPTH + 1.4,
                4.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN),
            )

        # Clamshell M3 through-holes + counterbores from -Y exterior
        for bx, bz in clamshell_bolts:
            with bd.Locations(bd.Plane(origin=(bx, 2.0, bz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.M3_CLEAR_D / 2.0,
                    height=40.0,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
                with bd.Locations((0.0, 0.0, 11.0)):
                    bd.Cylinder(
                        radius=3.1,
                        height=30.0,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )

        # Open wire routing tunnel upward from central palm cavity behind thumb faceplate (open at Y=0)
        with bd.Locations((12.0, -3.5, 98.0)):
            bd.Cylinder(
                radius=6.0,
                height=34.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # ------------------------------------------------------------------
        # R1: Primary Horizontal Thumb Roller (axis along +v of 26-deg thumb faceplate)
        # 17.4 mm axial pocket: v in [v_base - 4.55, v_base + 12.85] -> 0.35 mm clearance/side
        # NO F683ZZ pockets in grip walls! Bearings live ONLY inside thumb_roller_wheel.
        # ------------------------------------------------------------------
        r1_u, r1_vb, r1_w = R1_BASE
        with bd.Locations(tp):
            with bd.Locations((r1_u, r1_vb - 4.55, r1_w)):
                # 17.4 mm axial cylindrical pocket + open thumb slot toward +w
                with bd.Locations(bd.Plane(origin=(0.0, 0.0, 0.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(
                        radius=10.2,
                        height=P.THUMB_ROLLER_POCKET_W,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                with bd.Locations((0.0, 0.0, 0.0)):
                    bd.Box(
                        20.4,
                        P.THUMB_ROLLER_POCKET_W,
                        14.0,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN),
                    )
                # Cantilevered non-ferrous M3x22 axle screw bore from spring side (+v)
                # Enters from v = +21.55 down to v = +4.65 (stops 1.65 mm clear of magnet cup!)
                with bd.Locations(bd.Plane(origin=(0.0, P.THUMB_ROLLER_POCKET_W + 9.2, 0.0), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(
                        radius=P.M3_SELFTAP_PILOT_D / 2.0,
                        height=9.5,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                # M3 screw head counterbore on +v top face
                with bd.Locations(bd.Plane(origin=(0.0, P.THUMB_ROLLER_POCKET_W + 9.2, 0.0), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                    bd.Cylinder(
                        radius=3.1,
                        height=3.0,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )

            # R1 mt6701_sensor_pod bay: F.Cu at v_fcu = r1_vb - 7.05 (1.20 mm air gap), B.Cu at -8.65
            # Open central U-cutaway for U1 & J1 (JST-GH 5P points -w into grip cavity!)
            with bd.Locations((r1_u, r1_vb - 7.05, r1_w)):
                # Main PCB pocket (18.6 x 18.6 mm in u-w, v = -2.2..0 -> leaves 2.2 mm pocket depth)
                bd.Box(18.6, 2.5, 18.6, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.MAX, bd.Align.CENTER))
                # Open U1/J1 clearance window forward toward roller (+v) and backward (-v) for cable
                bd.Box(11.0, 6.0, 17.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER))
                # Deeper J1 wire routing channel inward (-w)
                with bd.Locations((0.0, -2.0, -7.0)):
                    bd.Box(11.0, 12.0, 12.0, mode=bd.Mode.SUBTRACT)
                # 2x M2.5 self-tap pilots at u = +/-6.5
                for du in (-P.POD_PCB_HOLE_X, P.POD_PCB_HOLE_X):
                    with bd.Locations(bd.Plane(origin=(du, 0.2, 0.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                        bd.Cylinder(
                            radius=P.M25_SELFTAP_PILOT_D / 2.0,
                            height=2.3,
                            mode=bd.Mode.SUBTRACT,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        )

        # ------------------------------------------------------------------
        # R2: Secondary Vertical Thumb Roller (axis along +u of 26-deg thumb faceplate)
        # ------------------------------------------------------------------
        r2_ub, r2_v, r2_w = R2_BASE
        with bd.Locations(tp):
            with bd.Locations((r2_ub - 4.55, r2_v, r2_w)):
                with bd.Locations(bd.Plane(origin=(0.0, 0.0, 0.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
                    bd.Cylinder(
                        radius=10.2,
                        height=P.THUMB_ROLLER_POCKET_W,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                with bd.Locations((0.0, 0.0, 0.0)):
                    bd.Box(
                        P.THUMB_ROLLER_POCKET_W,
                        20.4,
                        14.0,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN),
                    )
                # Cantilevered M3x22 axle screw bore from +u side
                with bd.Locations(bd.Plane(origin=(P.THUMB_ROLLER_POCKET_W + 9.2, 0.0, 0.0), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
                    bd.Cylinder(
                        radius=P.M3_SELFTAP_PILOT_D / 2.0,
                        height=9.5,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
                with bd.Locations(bd.Plane(origin=(P.THUMB_ROLLER_POCKET_W + 9.2, 0.0, 0.0), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
                    bd.Cylinder(
                        radius=3.1,
                        height=3.0,
                        mode=bd.Mode.SUBTRACT,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )

            # R2 mt6701_sensor_pod bay: F.Cu at u_fcu = r2_ub - 7.05 (1.20 mm air gap)
            with bd.Locations((r2_ub - 7.05, r2_v, r2_w)):
                bd.Box(2.5, 18.6, 18.6, mode=bd.Mode.SUBTRACT, align=(bd.Align.MAX, bd.Align.CENTER, bd.Align.CENTER))
                bd.Box(6.0, 11.0, 17.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER))
                with bd.Locations((-2.0, 0.0, -7.0)):
                    bd.Box(12.0, 11.0, 12.0, mode=bd.Mode.SUBTRACT)
                for dv in (-P.POD_PCB_HOLE_X, P.POD_PCB_HOLE_X):
                    with bd.Locations(bd.Plane(origin=(0.2, dv, 0.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
                        bd.Cylinder(
                            radius=P.M25_SELFTAP_PILOT_D / 2.0,
                            height=2.3,
                            mode=bd.Mode.SUBTRACT,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        )

        # ------------------------------------------------------------------
        # 3x Thumb Button Stepped Bores + Internal Tactile Switch Backstop Cradles
        # ------------------------------------------------------------------
        cradle_s, cradle_c = _tactile_switch_cradle(depth_start=5.5)
        for bu, bv in THUMB_BTNS_UV:
            with bd.Locations(tp):
                with bd.Locations((bu, bv, 0.0)):
                    bd.add(cradle_s)
                    bd.add(cradle_c, mode=bd.Mode.SUBTRACT)
                    with bd.Locations((0.0, 0.0, -6.5)):
                        bd.Cylinder(
                            radius=4.2,
                            height=8.0,
                            mode=bd.Mode.SUBTRACT,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        )
                    with bd.Locations((0.0, 0.0, -6.8)):
                        bd.Cylinder(
                            radius=5.2,
                            height=3.3,
                            mode=bd.Mode.SUBTRACT,
                            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        )

        # Back palm-swell 1.5 mm recessed comfort pocket + seam tab pockets + 3.2 mm nipple holes
        _apply_pad_pocket_cuts(
            recess_core,
            cavity,
            side="back",
            z_min=P.GRIP_TPU_PALM_Z_MIN,
            z_max=P.GRIP_TPU_PALM_Z_MAX,
            tab_zs=PALM_TAB_ZS,
            nipples_xz=PALM_NIPPLES_XZ,
        )

    back_part = back_cut.part & split_box_back
    return front_part, back_part


def grip_left_front() -> bd.Part:
    front, _ = _build_left_grip_complete_halves()
    return front


def grip_left_back() -> bd.Part:
    _, back = _build_left_grip_complete_halves()
    return back


def grip_right_front() -> bd.Part:
    return grip_left_front().mirror(bd.Plane.YZ)


def grip_right_back() -> bd.Part:
    return grip_left_back().mirror(bd.Plane.YZ)


@functools.lru_cache(maxsize=1)
def grip_tpu_palm_pad_left() -> bd.Part:
    """Left back palm-swell 75A TPU comfort pad (1.9 mm thick, +0.4 mm proud, 4x seam tabs, 3x mushroom nipples)."""
    return _build_tpu_pad(
        side="back",
        z_min=P.GRIP_TPU_PALM_Z_MIN,
        z_max=P.GRIP_TPU_PALM_Z_MAX,
        tab_zs=PALM_TAB_ZS,
        nipples_xz=PALM_NIPPLES_XZ,
    )


def grip_tpu_palm_pad_right() -> bd.Part:
    """Right back palm-swell 75A TPU comfort pad (mirrored)."""
    return grip_tpu_palm_pad_left().mirror(bd.Plane.YZ)


@functools.lru_cache(maxsize=1)
def grip_tpu_finger_pad_left() -> bd.Part:
    """Left front finger-wrap 75A TPU comfort pad (1.9 mm thick, +0.4 mm proud, 2x seam tabs, 2x mushroom nipples)."""
    return _build_tpu_pad(
        side="front",
        z_min=P.GRIP_TPU_FINGER_Z_MIN,
        z_max=P.GRIP_TPU_FINGER_Z_MAX,
        tab_zs=FINGER_TAB_ZS,
        nipples_xz=FINGER_NIPPLES_XZ,
    )


def grip_tpu_finger_pad_right() -> bd.Part:
    """Right front finger-wrap 75A TPU comfort pad (mirrored)."""
    return grip_tpu_finger_pad_left().mirror(bd.Plane.YZ)


def thumb_roller_wheel() -> bd.Part:
    """18 mm OD knurled thumb roller with dual F683ZZ pockets (assemblable via top keyway), 6x2.5 magnet cup, spring slot."""
    w = P.THUMB_ROLLER_W  # 10.0 mm
    r_outer = P.THUMB_ROLLER_OD / 2.0  # 9.0 mm
    boss_h = P.MAGNET_CUP_DEPTH + 1.6  # 4.2 mm -> 1.6 mm solid web behind 2.6 mm magnet cup
    with bd.BuildPart() as bp:
        # Main wheel drum (Z = 0..10.0 mm)
        bd.Cylinder(
            radius=r_outer,
            height=w,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        # Bottom magnet cup boss (Z = -4.2..0.0 mm, tapered -4.2..-2.7 from R=4.00..4.35 for J1 clearance)
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline([
                    (0.0, -boss_h),
                    (4.00, -boss_h),
                    (4.35, -boss_h + 1.4),
                    (4.60, -boss_h + 1.8),
                    (4.60, 0.0),
                    (0.0, 0.0),
                    (0.0, -boss_h),
                ])
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z)
        # Top torsion spring collar (Z = 9.5..12.5 mm, OD 12.0 mm)
        with bd.Locations((0.0, 0.0, w - 0.5)):
            bd.Cylinder(
                radius=6.0,
                height=3.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # 24 axial knurl grooves around circumference
        for i in range(24):
            ang = i * (360.0 / 24.0)
            rad = math.radians(ang)
            kx = (r_outer + 0.15) * math.cos(rad)
            ky = (r_outer + 0.15) * math.sin(rad)
            with bd.Locations(bd.Location((kx, ky, w / 2.0), (0, 0, ang))):
                bd.Box(1.0, 1.0, w + 0.2, mode=bd.Mode.SUBTRACT)

        # Middle bearing-flip assembly chamber (Z = 2.2..9.5 mm, 9.2 mm ID)
        with bd.Locations((0.0, 0.0, 2.2)):
            bd.Cylinder(
                radius=4.6,
                height=7.3,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Bottom F683ZZ seat (flange UP at Z=2.2..3.1, body at Z=0.0..2.2 -> 7.12 mm ID)
        with bd.Locations((0.0, 0.0, 0.0)):
            bd.Cylinder(
                radius=P.F683_BORE_D / 2.0,
                height=2.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((0.0, 0.0, 2.2)):
            bd.Cylinder(
                radius=P.F683_FLANGE_RECESS_D / 2.0,
                height=1.1,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Top F683ZZ seat (Z=9.5..12.5 mm: 7.12 mm bore + 8.25 mm flange recess at Z=11.6..12.5)
        with bd.Locations(bd.Plane(origin=(0.0, 0.0, w + 2.5), z_dir=(0, 0, -1), x_dir=(1, 0, 0))):
            bd.Cylinder(
                radius=P.F683_FLANGE_RECESS_D / 2.0,
                height=P.F683_FLANGE_RECESS_DEPTH,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            bd.Cylinder(
                radius=P.F683_BORE_D / 2.0,
                height=3.2,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Edge-on bearing insertion keyway slot through top seat (8.3 x 3.4 mm, Z=9.0..12.6)
        # Allows dropping bottom F683ZZ edge-on down into 9.2 mm chamber before pressing top F683ZZ!
        with bd.Locations((0.0, 0.0, 9.0)):
            bd.Box(
                8.3,
                3.4,
                3.7,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 6x2.5 mm diametric magnet cup (6.08 x 2.6 mm) opening at Z=-4.2 (1.6 mm solid web to Z=0.0)
        with bd.Locations((0.0, 0.0, -boss_h - 0.05)):
            bd.Cylinder(
                radius=P.MAGNET_CUP_ID / 2.0,
                height=P.MAGNET_CUP_DEPTH + 0.05,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Torsion spring anchor slot at top collar (Z = w..w+2.5)
        with bd.Locations((0.0, 4.8, w + 1.5)):
            bd.Box(2.2, 4.0, 2.5, mode=bd.Mode.SUBTRACT)

    return bp.part


def index_trigger() -> bd.Part:
    """Ergonomic front index trigger paddle (7.6 mm thick, M3 pivot hole)."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.YZ):
            with bd.BuildLine():
                pts = [
                    (0.0, 0.0),
                    (10.0, 0.0),
                    (13.5, -10.0),
                    (9.5, -22.0),
                    (4.5, -22.0),
                    (6.5, -11.0),
                    (0.0, -6.5),
                    (0.0, 0.0),
                ]
                bd.Polyline(pts)
            bd.make_face()
        bd.extrude(amount=3.8, both=True)
        # Pivot bore along X at (Y=3.5, Z=-3.0)
        with bd.Locations(bd.Plane(origin=(-5.0, 3.5, -3.0), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(
                radius=1.6,
                height=10.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
    return bp.part


def thumb_button_cap() -> bd.Part:
    """8.0 mm OD concave tactile button cap with anti-fallout collar."""
    with bd.BuildPart() as bp:
        bd.Cylinder(
            radius=4.8,
            height=1.5,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        with bd.Locations((0.0, 0.0, 1.0)):
            bd.Cylinder(
                radius=P.THUMB_BTN_CAP_OD / 2.0,
                height=5.8,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations(bd.Location((0.0, 0.0, 11.5), (90.0, 0.0, 0.0))):
            bd.Sphere(radius=6.0, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, -0.5)):
            bd.Box(
                3.4,
                3.4,
                3.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
    return bp.part
