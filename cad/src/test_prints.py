"""Fast-print home FDM verification prints before ordering SLS/MJF PA12.

Exports:
- tolerance_test_block()
- grip_fit_test_left()
"""

from __future__ import annotations

import build123d as bd
from . import params as P
from .helpers import rounded_plate, f608_bearing_cutter, f683_bearing_cutter
from .grip import (
    PINKY_POS,
    R1_BASE,
    R2_BASE,
    THUMB_BTNS_UV,
    TRIGGER_POS,
    build_grip_outer_solid,
    thumb_faceplate_plane,
)


def tolerance_test_block() -> bd.Part:
    """Compact test block with sample bores for F608-2RS, 625-2RS, F683ZZ, magnet cup, and inserts."""
    w, length, h = 98.0, 48.0, 12.0
    base = rounded_plate(w, length, h, radius=4.0)

    with bd.BuildPart() as bp:
        bd.add(base)

        # 1. F608-2RS stepped bore (22.12 mm thru + 25.3 x 1.6 mm flange recess at top)
        with bd.Locations(bd.Plane(origin=(-31.0, 7.0, h), z_dir=(0, 0, -1), x_dir=(1, 0, 0))):
            bd.add(f608_bearing_cutter(h + 1.0), mode=bd.Mode.SUBTRACT)

        # 2. 625-2RS blind pocket (16.12 mm x 7.0 mm deep + 6.0 mm center thru hole)
        with bd.Locations((0.0, 9.0, h - 7.0)):
            bd.Cylinder(
                radius=P.B625_BORE_D / 2.0,
                height=8.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((0.0, 9.0, -0.5)):
            bd.Cylinder(
                radius=3.0,
                height=h + 1.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 3. F683ZZ stepped bore (7.12 mm thru + 8.25 x 0.9 mm flange recess at top)
        with bd.Locations(bd.Plane(origin=(24.0, 11.0, h), z_dir=(0, 0, -1), x_dir=(1, 0, 0))):
            bd.add(f683_bearing_cutter(h + 1.0), mode=bd.Mode.SUBTRACT)

        # 4. 6x2.5 mm magnet press cup (6.08 x 2.6 mm)
        with bd.Locations((39.0, 11.0, h - P.MAGNET_CUP_DEPTH)):
            bd.Cylinder(
                radius=P.MAGNET_CUP_ID / 2.0,
                height=P.MAGNET_CUP_DEPTH + 0.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 5. M4x6 heat-set insert pilot (5.6 mm x 6.5 mm deep)
        with bd.Locations((-35.0, -14.0, h - P.M4_INSERT_DEPTH)):
            bd.Cylinder(
                radius=P.M4_INSERT_PILOT_D / 2.0,
                height=P.M4_INSERT_DEPTH + 0.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 6. M3x4 heat-set insert pilot (4.2 mm x 5.0 mm deep)
        with bd.Locations((-16.0, -14.0, h - P.M3_INSERT_DEPTH)):
            bd.Cylinder(
                radius=P.M3_INSERT_PILOT_D / 2.0,
                height=P.M3_INSERT_DEPTH + 0.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 7. M2.5 heat-set insert pilot (3.5 mm x 4.5 mm deep)
        with bd.Locations((3.0, -14.0, h - P.M25_INSERT_DEPTH)):
            bd.Cylinder(
                radius=P.M25_INSERT_PILOT_D / 2.0,
                height=P.M25_INSERT_DEPTH + 0.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 8. M2.5 self-tap pilot (2.2 mm x 6.0 mm deep)
        with bd.Locations((21.0, -14.0, h - 6.0)):
            bd.Cylinder(
                radius=P.M25_SELFTAP_PILOT_D / 2.0,
                height=6.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 9. M2.5 clearance thru-hole (2.7 mm)
        with bd.Locations((38.0, -14.0, -0.5)):
            bd.Cylinder(
                radius=P.M25_CLEAR_D / 2.0,
                height=h + 1.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Engraved simple index markers on top face
        labels = [
            (-31.0, 21.5, "F608"),
            (0.0, 21.5, "625"),
            (24.0, 21.5, "F683"),
            (39.0, 21.5, "MAG"),
            (-35.0, -5.0, "M4"),
            (-16.0, -5.0, "M3"),
            (3.0, -5.0, "M2.5i"),
            (21.0, -5.0, "2.2"),
            (38.0, -5.0, "2.7"),
        ]
        for lx, ly, txt in labels:
            with bd.BuildSketch(bd.Plane(origin=(lx, ly, h), z_dir=(0, 0, 1), x_dir=(1, 0, 0))):
                bd.Text(txt, font_size=3.6)
            bd.extrude(amount=-0.5, mode=bd.Mode.SUBTRACT)

    return bp.part


def grip_fit_test_left() -> bd.Part:
    """Fast-print 1-piece 158 mm ergonomic shell preview matching 26-deg Engcon/Caldaro Left grip."""
    outer = build_grip_outer_solid(wall_inset=0.0)
    cavity = build_grip_outer_solid(wall_inset=3.0)
    tp = thumb_faceplate_plane(0.0)

    with bd.BuildPart() as bp:
        bd.add(outer)
        bd.add(cavity, mode=bd.Mode.SUBTRACT)
        # Open bottom 14 mm shaft bore into cavity for zero trapped volume & stick test mount
        with bd.Locations((0.0, 0.0, -0.5)):
            bd.Cylinder(
                radius=7.0,
                height=36.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # Dummy R1 horizontal thumb roller protrusion on 26-deg faceplate
        with bd.Locations(tp):
            with bd.Locations(bd.Plane(origin=(R1_BASE[0], R1_BASE[1], R1_BASE[2]), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.THUMB_ROLLER_OD / 2.0,
                    height=P.THUMB_ROLLER_W,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
        # Dummy R2 vertical thumb roller protrusion on 26-deg faceplate
        with bd.Locations(tp):
            with bd.Locations(bd.Plane(origin=(R2_BASE[0], R2_BASE[1], R2_BASE[2]), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
                bd.Cylinder(
                    radius=P.THUMB_ROLLER_OD / 2.0,
                    height=P.THUMB_ROLLER_W,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
        # Dummy 3x thumb button tactile dimples on 26-deg faceplate
        for bu, bv in THUMB_BTNS_UV:
            with bd.Locations(tp):
                with bd.Locations((bu, bv, -4.0)):
                    bd.Cylinder(
                        radius=4.0,
                        height=6.2,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    )
        # Dummy index trigger paddle (+Y)
        with bd.Locations((TRIGGER_POS[0], TRIGGER_POS[1] + 5.0, TRIGGER_POS[2] - 8.0)):
            bd.Box(7.6, 12.0, 22.0)
        # Dummy pinky shift button dimple (+Y lower waist)
        with bd.Locations(bd.Plane(origin=(PINKY_POS[0], 15.0, PINKY_POS[2]), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(
                radius=4.0,
                height=8.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part
