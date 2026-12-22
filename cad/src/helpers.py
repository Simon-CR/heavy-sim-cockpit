"""Reusable build123d mechanical primitives for heavy-sim-cockpit."""

from __future__ import annotations

import build123d as bd
from . import params as P


def rounded_plate(width: float, length: float, thickness: float, radius: float) -> bd.Part:
    """Create a centered-XY rounded rectangle extrusion along +Z from Z=0..thickness."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.RectangleRounded(width, length, radius)
        bd.extrude(amount=thickness)
    return bp.part


def stepped_cylinder(
    outer_d: float,
    outer_h: float,
    inner_d: float,
    inner_h: float,
) -> bd.Part:
    """Create a stepped cylinder along +Z (useful as a negative cutter for flanged bearings)."""
    with bd.BuildPart() as bp:
        bd.Cylinder(
            radius=outer_d / 2.0,
            height=outer_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        bd.Cylinder(
            radius=inner_d / 2.0,
            height=inner_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
    return bp.part


def f608_bearing_cutter(total_depth: float = 10.0) -> bd.Part:
    """Negative cutter for F608-2RS bearing (flange sits at Z=0..1.6, bore continues to total_depth)."""
    return stepped_cylinder(
        outer_d=P.F608_FLANGE_RECESS_D,
        outer_h=P.F608_FLANGE_RECESS_DEPTH,
        inner_d=P.F608_BORE_D,
        inner_h=total_depth,
    )


def f683_bearing_cutter(total_depth: float = 4.0) -> bd.Part:
    """Negative cutter for F683ZZ bearing (flange sits at Z=0..0.9, bore continues to total_depth)."""
    return stepped_cylinder(
        outer_d=P.F683_FLANGE_RECESS_D,
        outer_h=P.F683_FLANGE_RECESS_DEPTH,
        inner_d=P.F683_BORE_D,
        inner_h=total_depth,
    )


def mount_pattern_coords(pitch_x: float, pitch_y: float | None = None) -> list[tuple[float, float]]:
    """Return 4-corner coordinates (+/-pitch_x/2, +/-pitch_y/2)."""
    py = pitch_x if pitch_y is None else pitch_y
    hx, hy = pitch_x / 2.0, py / 2.0
    return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]


def make_insert_boss(
    boss_od: float,
    boss_h: float,
    pilot_d: float,
    pilot_depth: float,
    from_bottom: bool = True,
) -> tuple[bd.Part, bd.Part]:
    """Return (boss_solid, pilot_cutter) aligned at Z=0..boss_h."""
    with bd.BuildPart() as boss_bp:
        bd.Cylinder(
            radius=boss_od / 2.0,
            height=boss_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
    with bd.BuildPart() as hole_bp:
        z0 = 0.0 if from_bottom else boss_h - pilot_depth
        with bd.Locations((0.0, 0.0, z0)):
            bd.Cylinder(
                radius=pilot_d / 2.0,
                height=pilot_depth,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
    return boss_bp.part, hole_bp.part


def d_bore_cutter(diameter: float, flat_offset: float, depth: float) -> bd.Part:
    """Create a D-shaped shaft/bore cutter along +Z from Z=0..depth (flat on +Y side at y=flat_offset)."""
    r = diameter / 2.0
    with bd.BuildPart() as bp:
        bd.Cylinder(
            radius=r,
            height=depth,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        # Shave the +Y side above flat_offset
        if flat_offset < r:
            cut_h = r - flat_offset + 1.0
            with bd.Locations((0.0, flat_offset + cut_h / 2.0, -0.5)):
                bd.Box(
                    diameter + 2.0,
                    cut_h,
                    depth + 1.0,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
    return bp.part


def hex_prism_cutter(across_flats: float, depth: float) -> bd.Part:
    """Create a 6-sided regular hexagonal nut/bolt pocket cutter along +Z from Z=0..depth."""
    import math

    circumradius = across_flats / math.sqrt(3.0)
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.RegularPolygon(radius=circumradius, side_count=6)
        bd.extrude(amount=depth)
    return bp.part


def subtract_main_pcb_rear_cutouts(wall_y_center: float, wall_span: float = 6.0) -> None:
    """Subtract J_USB, SW_PWR, SW_CFG, and D_RGB cutouts on the +Y rear wall.

    Must be called inside an active bd.BuildPart() context.
    Coordinates come directly from pcb/main_controller/reports/rear_edge_coords.json
    with F.Cu UP at Z = P.MAIN_PCB_FCU_Z (13.6 mm) and x_cad = +x_kicad.
    """
    comps = P.MAIN_PCB_REAR_REPORT["components"]
    for name in ("J_USB", "SW_PWR", "SW_CFG", "D_RGB"):
        c = comps[name]
        cx = float(c["x_kicad"])
        cz = P.MAIN_PCB_FCU_Z + float(c["z_center_above_pcb_mm"])
        w = float(c["opening_w_mm"])
        h = float(c["opening_h_mm"])
        if name in ("SW_CFG", "D_RGB"):
            with bd.Locations(
                bd.Plane(
                    origin=(cx, wall_y_center - wall_span / 2.0, cz),
                    z_dir=(0, 1, 0),
                    x_dir=(1, 0, 0),
                )
            ):
                bd.Cylinder(
                    radius=w / 2.0,
                    height=wall_span,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
        else:
            with bd.Locations((cx, wall_y_center, cz)):
                bd.Box(w, wall_span, h, mode=bd.Mode.SUBTRACT)
