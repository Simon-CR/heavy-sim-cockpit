"""21700 protected battery holster, 4040 extrusion clip, and ESP32-S3 USB dongle enclosure.

Exports:
- battery_holster_21700()
- battery_holster_lid()
- battery_mount_4040_clip()
- usb_dongle_case_top()
- usb_dongle_case_bottom()
"""

from __future__ import annotations

import build123d as bd
from . import params as P
from .helpers import rounded_plate


def _dovetail_profile(w_narrow: float, w_wide: float, depth: float) -> bd.Sketch:
    """Create a symmetric 45-deg dovetail cross-section in XY (Y=0..depth)."""
    hw1 = w_narrow / 2.0
    hw2 = w_wide / 2.0
    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.BuildLine():
            bd.Polyline([
                (-hw1, 0.0),
                (hw1, 0.0),
                (hw2, depth),
                (-hw2, depth),
                (-hw1, 0.0),
            ])
        bd.make_face()
    return sk.sketch


def battery_holster_21700() -> bd.Part:
    """Quick-slide 21700 protected cell holster with dovetail rail & 40 mm M4 keyhole wings."""
    cav_d = P.BAT_CAVITY_D  # 22.2 mm
    cav_l = P.BAT_CAVITY_L  # 75.5 mm
    wall = 2.8
    od = cav_d + 2.0 * wall  # 27.8 mm
    total_h = cav_l + 3.0    # 78.5 mm

    with bd.BuildPart() as bp:
        # Main cylindrical cell body (Z = 0..78.5)
        bd.Cylinder(
            radius=od / 2.0,
            height=total_h,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        # Top lid mounting flange ears (X in [-17.5, +17.5], Z = 72.5..78.5)
        with bd.Locations((0.0, 0.0, total_h - 6.0)):
            bd.add(rounded_plate(35.0, od, 6.0, radius=4.0))

        # Back 40 mm M4 keyhole mounting plate (embedded 2 mm into cylinder wall to avoid tangency)
        plate_y = -od / 2.0 - 1.0
        with bd.Locations((0.0, plate_y, 40.0)):
            bd.Box(52.0, 6.0, 52.0)

        # Male dovetail rail on back of plate (Y = -od/2-4 .. -od/2-9, Z = 14..66)
        with bd.BuildSketch(bd.Plane(origin=(0.0, -od / 2.0 - 4.0, 14.0), z_dir=(0, 0, 1), x_dir=(1, 0, 0))):
            with bd.BuildLine():
                bd.Polyline([
                    (-11.0, 0.0),
                    (11.0, 0.0),
                    (14.5, -5.0),
                    (-14.5, -5.0),
                    (-11.0, 0.0),
                ])
            bd.make_face()
        bd.extrude(amount=52.0)

        # ------------------------------------------------------------------
        # SUBTRACTIONS
        # ------------------------------------------------------------------
        # 21700 cell cavity (22.2 x 75.5 mm opening at top)
        with bd.Locations((0.0, 0.0, 3.0)):
            bd.Cylinder(
                radius=cav_d / 2.0,
                height=cav_l + 1.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # JST-PH wire exit notch on front-top rim (+Y side)
        with bd.Locations((0.0, od / 2.0 - 2.0, total_h - 3.0)):
            bd.Box(7.0, 8.0, 7.0, mode=bd.Mode.SUBTRACT)

        # 2x M3 heat-set insert pilots in top ears (X=+/-13.5, Y=0)
        for lx in (-13.5, 13.5):
            with bd.Locations((lx, 0.0, total_h - P.M3_INSERT_DEPTH)):
                bd.Cylinder(
                    radius=P.M3_INSERT_PILOT_D / 2.0,
                    height=P.M3_INSERT_DEPTH + 0.5,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # 40.0 mm horizontal M4 keyhole slots on rear mounting wings (X = +/-20.0, Z = 40.0)
        for wx in (-P.REAR_MOUNT_PITCH / 2.0, P.REAR_MOUNT_PITCH / 2.0):
            # Lower head insertion bore (8.4 mm dia)
            with bd.Locations(bd.Plane(origin=(wx, -od / 2.0 - 5.0, 35.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(radius=4.2, height=6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            # Upper M4 lock slot (4.4 mm wide x 9 mm tall)
            with bd.Locations((wx, plate_y, 39.5)):
                bd.Box(P.M4_CLEAR_D, 6.0, 9.0, mode=bd.Mode.SUBTRACT)

    return bp.part


def battery_holster_lid() -> bd.Part:
    """Retention lid for 21700 holster with JST-PH wire notch and 2x M3 screw holes."""
    od = P.BAT_CAVITY_D + 5.6  # 27.8 mm
    with bd.BuildPart() as bp:
        bd.add(rounded_plate(35.0, od, 3.0, radius=4.0))
        # Inner centering plug (21.6 mm OD x 2.2 mm)
        with bd.Locations((0.0, 0.0, -2.2)):
            bd.Cylinder(
                radius=(P.BAT_CAVITY_D - 0.6) / 2.0,
                height=2.2,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # JST-PH wire clearance notch on +Y edge
        with bd.Locations((0.0, od / 2.0 - 1.5, 0.5)):
            bd.Box(7.0, 6.0, 7.0, mode=bd.Mode.SUBTRACT)
        # 2x M3 screw clearance holes at X=+/-13.5
        for lx in (-13.5, 13.5):
            with bd.Locations((lx, 0.0, -0.5)):
                bd.Cylinder(
                    radius=P.M3_CLEAR_D / 2.0,
                    height=4.0,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
    return bp.part


def battery_mount_4040_clip() -> bd.Part:
    """Adapter clip mating holster dovetail to 40x40 mm extrusion (M5/M6 T-nut) or 40 mm M4 plate."""
    with bd.BuildPart() as bp:
        # Main block (52 x 14 x 48 mm)
        with bd.Locations((0.0, 0.0, 0.0)):
            bd.add(rounded_plate(52.0, 14.0, 48.0, radius=3.0))

        # 4040 T-slot alignment key on -Y back face (8.0 mm wide x 2.5 mm proud, vertical along Z)
        with bd.Locations((0.0, -8.25, 24.0)):
            bd.Box(8.0, 2.5, 44.0)

        # Female dovetail slot on +Y front face (Y = +1.8..+7.0)
        with bd.BuildSketch(bd.Plane(origin=(0.0, 7.2, -0.5), z_dir=(0, 0, 1), x_dir=(1, 0, 0))):
            with bd.BuildLine():
                bd.Polyline([
                    (-11.3, 0.0),
                    (11.3, 0.0),
                    (14.8, -5.3),
                    (-14.8, -5.3),
                    (-11.3, 0.0),
                ])
            bd.make_face()
        bd.extrude(amount=49.0, mode=bd.Mode.SUBTRACT)

        # Center M5/M6 T-nut bolt hole (6.4 mm thru + 11.0 mm counterbore from +Y)
        with bd.Locations(bd.Plane(origin=(0.0, -10.5, 24.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=P.M6_CLEAR_D / 2.0, height=20.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations(bd.Plane(origin=(0.0, -1.5, 24.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=5.5, height=10.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 40.0 mm horizontal M4 clearance holes (X = +/-20.0, Z = 24.0) for mounting to housing rear wall
        for wx in (-P.REAR_MOUNT_PITCH / 2.0, P.REAR_MOUNT_PITCH / 2.0):
            with bd.Locations(bd.Plane(origin=(wx, -10.5, 24.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(radius=P.M4_CLEAR_D / 2.0, height=20.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

    return bp.part


def usb_dongle_case_bottom() -> bd.Part:
    """Bottom snap-fit shell for Seeed XIAO ESP32-S3 / Waveshare ESP32-S3-Zero (24.5x19 mm bay)."""
    wall = 2.2
    iw, il = P.DONGLE_BAY_W, P.DONGLE_BAY_L  # 19.0 x 24.5 mm
    ow, ol = iw + 2.0 * wall, il + 2.0 * wall
    h = 6.2

    with bd.BuildPart() as bp:
        bd.add(rounded_plate(ow, ol, h, radius=3.0))
        # Inner PCB bay (Z=2.0..6.5)
        with bd.Locations((0.0, 0.0, 2.0)):
            bd.add(rounded_plate(iw, il, 5.0, radius=1.5), mode=bd.Mode.SUBTRACT)
        # Snap-fit step lip around top rim (Z=4.7..6.5)
        with bd.Locations((0.0, 0.0, 4.7)):
            bd.add(rounded_plate(iw + 1.8, il + 1.8, 2.0, radius=2.2), mode=bd.Mode.SUBTRACT)
        # USB-C front cutout at Y = -ol/2 (Z=3.5..8.0)
        with bd.Locations((0.0, -ol / 2.0, 5.5)):
            bd.Box(10.4, 6.0, 4.4, mode=bd.Mode.SUBTRACT)
        # PCB edge rest rails inside bay (1.6 mm lift so bottom SMD parts clear floor)
        for rx in (-iw / 2.0 + 0.8, iw / 2.0 - 0.8):
            with bd.Locations((rx, 0.0, 2.0)):
                bd.Box(1.6, il - 4.0, 1.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return bp.part


def usb_dongle_case_top() -> bd.Part:
    """Top snap-fit shell for ESP32-S3 receiver dongle with Boot button & LED holes."""
    wall = 2.2
    iw, il = P.DONGLE_BAY_W, P.DONGLE_BAY_L
    ow, ol = iw + 2.0 * wall, il + 2.0 * wall
    h = 5.2

    with bd.BuildPart() as bp:
        bd.add(rounded_plate(ow, ol, h, radius=3.0))
        # Inner cavity (Z=0..3.4)
        with bd.Locations((0.0, 0.0, -0.2)):
            bd.add(rounded_plate(iw, il, 3.6, radius=1.5), mode=bd.Mode.SUBTRACT)
        # Mating male snap lip protruding downward (Z=-1.3..0.0)
        with bd.Locations((0.0, 0.0, -1.3)):
            bd.add(rounded_plate(iw + 1.6, il + 1.6, 1.3, radius=2.1))
        with bd.Locations((0.0, 0.0, -1.5)):
            bd.add(rounded_plate(iw, il, 1.6, radius=1.5), mode=bd.Mode.SUBTRACT)
        # USB-C top arch clearance at Y = -ol/2
        with bd.Locations((0.0, -ol / 2.0, 0.0)):
            bd.Box(10.4, 6.0, 3.4, mode=bd.Mode.SUBTRACT)
        # Config/Boot button access hole (3.2 mm) & LED window (2.5 mm)
        with bd.Locations((-3.5, 2.0, 2.0)):
            bd.Cylinder(radius=1.6, height=5.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((3.5, -2.0, 2.0)):
            bd.Cylinder(radius=1.25, height=5.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return bp.part
