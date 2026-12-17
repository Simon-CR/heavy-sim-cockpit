"""2-axis heavy-duty cam-and-follower gimbal assembly (build123d).

Standardized world orientation:
  -Y = Operator
  +Y = Desk / Monitor / Rear (main_controller rear edge, battery rail)
  +Z = Up (GIMBAL_PIVOT_Z = 74.0 mm, GIMBAL_HOUSING_H = 96.0 mm)

Exports:
- gimbal_base_housing()
- gimbal_wireless_port_plug()
- gimbal_outer_frame()
- gimbal_inner_yoke()
- gimbal_magnet_shaft_stub()
- cam_hub_coupler()
- cam_arm()
- cam_arm_metal_sketch()
- cam_profile_sketch()
- cam_soft_center()
- cam_linear_nocenter()
- gimbal_top_dust_cover()
"""

from __future__ import annotations

import math
import build123d as bd
from . import params as P
from .helpers import (
    d_bore_cutter,
    f608_bearing_cutter,
    hex_prism_cutter,
    mount_pattern_coords,
    rounded_plate,
    stepped_cylinder,
    subtract_main_pcb_rear_cutouts,
)


def gimbal_base_housing() -> bd.Part:
    """120x120x96 mm gimbal housing on 130x130 mm baseplate with +Y rear PCB cutouts & removable-shaft towers."""
    hw, hl, hh = P.GIMBAL_HOUSING_W, P.GIMBAL_HOUSING_L, P.GIMBAL_HOUSING_H
    bw, bl, bt = P.GIMBAL_BASEPLATE_W, P.GIMBAL_BASEPLATE_L, P.GIMBAL_BASEPLATE_T
    wall = P.GIMBAL_WALL
    pz = P.GIMBAL_PIVOT_Z  # 74.0 mm
    pcb_cy = P.GIMBAL_PCB_CY  # +32.0 mm (rear edge flush against inner +Y wall at +57.0)

    base = rounded_plate(bw, bl, bt, radius=6.0)
    shell_outer = rounded_plate(hw, hl, hh - 3.5, radius=6.0)
    shell_inner = rounded_plate(hw - 2.0 * wall, hl - 2.0 * wall, hh, radius=4.0)

    with bd.BuildPart() as bp:
        bd.add(base)
        with bd.Locations((0.0, 0.0, 3.5)):
            bd.add(shell_outer)
        with bd.Locations((0.0, 0.0, 4.0)):
            bd.add(shell_inner, mode=bd.Mode.SUBTRACT)

        # Universal M4x6 mount bosses (60.1x60.1, 75x75, 90x90 mm) inside floor (Z=3.5..8.5)
        all_mount_pts: list[tuple[float, float]] = []
        for pat in P.GIMBAL_MOUNT_PATTERNS:
            all_mount_pts.extend(mount_pattern_coords(pat))
        for mx, my in all_mount_pts:
            with bd.Locations((mx, my, 3.5)):
                bd.Cylinder(
                    radius=P.M4_BOSS_OD / 2.0,
                    height=5.0,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # main_controller (70x50mm) M3 standoffs (62x42mm, centered at X=0, Y=+32.0, Z_top=12.0)
        for sx, sy in mount_pattern_coords(P.MAIN_PCB_HOLE_PITCH_X, P.MAIN_PCB_HOLE_PITCH_Y):
            with bd.Locations((sx, pcb_cy + sy, 3.5)):
                bd.Cylinder(
                    radius=3.5,
                    height=P.MAIN_PCB_STANDOFF_Z - 3.5,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # 4x Corner M3 top dust cover towers (Z=3.5..96.0 at +/-52, +/-52)
        for cx, cy in mount_pattern_coords(104.0):
            with bd.Locations((cx, cy, 3.5)):
                bd.Cylinder(
                    radius=4.5,
                    height=hh - 3.5,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # +Y Rear battery 40.0 mm M4 boss pads inside +Y wall (Y=+49..+57.5, Z=32.0)
        for bx in (-P.REAR_MOUNT_PITCH / 2.0, P.REAR_MOUNT_PITCH / 2.0):
            with bd.Locations(bd.Plane(origin=(bx, 57.5, P.REAR_MOUNT_Z), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.M4_BOSS_OD / 2.0,
                    height=8.5,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # +X Bearing Tower (X=+38..+46, Y=-15..+15, Z=3.5..90.0) + lower floor gusset
        with bd.Locations((42.0, 0.0, 3.5)):
            bd.Box(8.0, 30.0, 86.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((51.5, 0.0, 3.5)):
            bd.Box(13.0, 24.0, 24.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # +X mt6701_sensor_pod open U-arms (exact F.Cu at X = +51.95 mm = +49.0 magnet + 2.95 mm)
        # Bracket arms sit at Y = +/-11.5 (outside 18x18 PCB) and step inward to Y = +/-6.5 stopping flush at X=51.95
        for sy in (-1.0, 1.0):
            with bd.Locations((48.9, sy * 11.5, pz)):
                bd.Box(5.8, 5.0, 8.0)
            with bd.Locations(bd.Plane(origin=(51.95, sy * P.POD_PCB_HOLE_X, pz), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
                bd.Cylinder(radius=3.25, height=4.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((49.975, sy * 9.0, pz)):
                bd.Box(3.95, 7.0, 6.5)

        # -X Arched Bearing Tower (leaves X=-38..-57 below Z=60 open for cam_arm & cam!)
        # Bearing block (X=-38..-46, Y=-15..+15, Z=60.0..91.5)
        with bd.Locations((-42.0, 0.0, 60.0)):
            bd.Box(8.0, 30.0, 31.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Top arch bridge to -X wall above cam hub (Z=87.5..91.5, Y=-15..+15, X=-45..-57.5)
        with bd.Locations((-51.25, 0.0, 87.5)):
            bd.Box(12.5, 30.0, 4.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # -Y and +Y tower support legs outside cam_arm sweep (Y=-42..-34 and Y=+34..+42, Z=3.5..91.5)
        for leg_y in (-38.0, 38.0):
            with bd.Locations((-47.75, leg_y, 3.5)):
                bd.Box(19.5, 8.0, 88.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Transition gussets tying legs to bearing block ABOVE spring anchor (Z=84.5..91.5, Y=+/-14..+/-36)
        for sign in (-1.0, 1.0):
            with bd.Locations((-42.0, sign * 25.0, 84.5)):
                bd.Box(8.0, 22.0, 7.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # -X cam_arm M5 pivot boss (from -X wall X=-57.5 to X=-46.0 at Y=-26.0, Z=pz + CAM_ARM_PIVOT_V=46.5)
        cam_piv_z = pz + P.CAM_ARM_PIVOT_V  # 46.5 mm
        cam_spr_z = pz + P.CAM_SPRING_ANCHOR_V  # 78.0 mm
        with bd.Locations(bd.Plane(origin=(-57.5, P.CAM_ARM_PIVOT_U, cam_piv_z), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(radius=5.5, height=11.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # -X M4 spring anchor boss (from -X wall X=-57.5 to X=-46.0 at Y=+26.0, Z=78.0)
        with bd.Locations(bd.Plane(origin=(-57.5, P.CAM_SPRING_ANCHOR_U, cam_spr_z), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(radius=P.M4_BOSS_OD / 2.0, height=11.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # +Y upper dry-clutch M4 boss (X=+18.0, Y=+52..+57.5, Z=84.0 — clear of battery & sensor pod)
        with bd.Locations(bd.Plane(origin=(18.0, 57.5, 84.0), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=P.M4_BOSS_OD / 2.0, height=5.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # ------------------------------------------------------------------
        # SUBTRACTIONS
        # ------------------------------------------------------------------
        # Bottom M4x6 insert pilot holes
        for mx, my in all_mount_pts:
            with bd.Locations((mx, my, -0.2)):
                bd.Cylinder(
                    radius=P.M4_INSERT_PILOT_D / 2.0,
                    height=P.M4_INSERT_DEPTH + 0.2,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # PCB standoff M3 insert pilots
        for sx, sy in mount_pattern_coords(P.MAIN_PCB_HOLE_PITCH_X, P.MAIN_PCB_HOLE_PITCH_Y):
            with bd.Locations((sx, pcb_cy + sy, P.MAIN_PCB_STANDOFF_Z - P.M3_INSERT_DEPTH)):
                bd.Cylinder(
                    radius=P.M3_INSERT_PILOT_D / 2.0,
                    height=P.M3_INSERT_DEPTH + 0.2,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # Top cover M3 insert pilots
        for cx, cy in mount_pattern_coords(104.0):
            with bd.Locations((cx, cy, hh - 5.5)):
                bd.Cylinder(
                    radius=P.M3_INSERT_PILOT_D / 2.0,
                    height=5.7,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # +Y rear wall PCB cutouts (exact alignment to rear_edge_coords.json)
        subtract_main_pcb_rear_cutouts(wall_y_center=58.5, wall_span=6.0)

        # +Y rear wireless upgrade cable pass-through slot (9.0 x 7.0 mm, r=1.5 mm at X=-36.0, Z=32.0)
        with bd.BuildSketch(
            bd.Plane(
                origin=(P.WIRELESS_PORT_X, 56.0, P.WIRELESS_PORT_Z),
                z_dir=(0, 1, 0),
                x_dir=(1, 0, 0),
            )
        ):
            bd.RectangleRounded(P.WIRELESS_PORT_W, P.WIRELESS_PORT_H, P.WIRELESS_PORT_R)
        bd.extrude(amount=5.5, mode=bd.Mode.SUBTRACT)

        # +Y rear battery 40.0 mm M4x6 insert holes (opening from Y=+60.2)
        for bx in (-P.REAR_MOUNT_PITCH / 2.0, P.REAR_MOUNT_PITCH / 2.0):
            with bd.Locations(bd.Plane(origin=(bx, 60.2, P.REAR_MOUNT_Z), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.M4_INSERT_PILOT_D / 2.0,
                    height=P.M4_INSERT_DEPTH + 0.2,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # F608-2RS Bearing pockets on -X and +X towers (flange on outer face +/-46.0)
        tower_f608 = stepped_cylinder(
            P.F608_FLANGE_RECESS_D,
            P.F608_FLANGE_RECESS_DEPTH + 0.5,
            P.F608_BORE_D,
            10.5,
        )
        with bd.Locations(bd.Plane(origin=(-46.5, 0.0, pz), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.add(tower_f608, mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Plane(origin=(46.5, 0.0, pz), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
            bd.add(tower_f608, mode=bd.Mode.SUBTRACT)

        # -X cam_arm M5 pivot hole & M4 spring anchor insert hole
        with bd.Locations(bd.Plane(origin=(-45.5, P.CAM_ARM_PIVOT_U, cam_piv_z), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(
                radius=P.M5_CLEAR_D / 2.0,
                height=16.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations(bd.Plane(origin=(-45.5, P.CAM_SPRING_ANCHOR_U, cam_spr_z), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(
                radius=P.M4_INSERT_PILOT_D / 2.0,
                height=P.M4_INSERT_DEPTH + 0.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # +X mt6701_sensor_pod M2.5 self-tap pilots + 5.5 mm outer screwdriver access holes
        for dy in (-P.POD_PCB_HOLE_X, P.POD_PCB_HOLE_X):
            with bd.Locations(bd.Plane(origin=(52.2, dy, pz), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
                bd.Cylinder(
                    radius=P.M25_SELFTAP_PILOT_D / 2.0,
                    height=5.5,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            with bd.Locations(bd.Plane(origin=(60.5, dy, pz), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
                bd.Cylinder(
                    radius=2.75,
                    height=4.5,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # Dry-clutch M4 insert hole from +Y exterior
        with bd.Locations(bd.Plane(origin=(18.0, 60.2, 84.0), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(
                radius=P.M4_INSERT_PILOT_D / 2.0,
                height=P.M4_INSERT_DEPTH + 0.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part


def gimbal_wireless_port_plug() -> bd.Part:
    """Snap-in sealing plug for the rear 9.0 x 7.0 mm JST-PH wireless upgrade port (Day-1 wired use)."""
    with bd.BuildPart() as bp:
        # Outer sealing bezel flange (Z = 0.0..2.0 mm, 12.6 x 10.6 mm, r = 2.0 mm)
        with bd.BuildSketch(bd.Plane.XY):
            bd.RectangleRounded(12.6, 10.6, 2.0)
        bd.extrude(amount=2.0)

        # Inner press-fit plug body (Z = 1.9..5.0 mm -> 0.20 mm/side clearance inside 9.0 x 7.0 mm slot)
        with bd.BuildSketch(bd.Plane.XY.offset(1.9)):
            bd.RectangleRounded(8.6, 6.6, 1.3)
        bd.extrude(amount=3.1)

        # Stepped lead-in nose (Z = 4.9..5.8 mm, 8.0 x 6.0 mm, r = 1.0 mm, overlapping cleanly)
        with bd.BuildSketch(bd.Plane.XY.offset(4.9)):
            bd.RectangleRounded(8.0, 6.0, 1.0)
        bd.extrude(amount=0.9)

        # Bottom pry-notch on mating edge (4.0 x 1.5 x 0.8 mm at Y = -5.3, Z = 1.2..2.0)
        with bd.Locations((0.0, -4.65, 1.2)):
            bd.Box(
                4.0,
                1.7,
                1.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part


def gimbal_outer_frame() -> bd.Part:
    """Drop-in X-axis frame (73.0 mm outer X span, 58.8 mm inner Y span) with removable shaft D-bores."""
    pz = P.GIMBAL_PIVOT_Z  # 74.0 mm
    ox = P.GIMBAL_OUTER_FRAME_X_SPAN  # 73.0 mm (X in [-36.5, +36.5])
    oy = P.GIMBAL_OUTER_FRAME_Y_SPAN  # 76.0 mm (Y in [-38.0, +38.0])
    iy = P.GIMBAL_OUTER_FRAME_Y_INNER  # 58.8 mm (Y in [-29.4, +29.4], wall = 8.6 mm)
    ix = 57.0  # X in [-28.5, +28.5], X wall = 8.0 mm

    with bd.BuildPart() as bp:
        # Main cradle ring (Z = 60.0..88.0 -> 28 mm tall, chamfered top at Y=+/-38 for dust cover clearance)
        with bd.Locations((0.0, 0.0, pz)):
            bd.Box(ox, oy, 28.0)
            bd.Box(ix, iy, 30.0, mode=bd.Mode.SUBTRACT)

        # Chamfer upper outer edges on -Y and +Y walls (Z=85..88) for +/-20 deg dust cover margin
        for sy in (-1.0, 1.0):
            with bd.Locations(bd.Location((0.0, sy * 38.0, pz + 14.0), (sy * 45.0, 0.0, 0.0))):
                bd.Box(ox + 2.0, 6.0, 6.0, mode=bd.Mode.SUBTRACT)

        # -X inner M8 hex nut seat boss (X=-28.5..-25.0, Z=pz, clears inner yoke by >5 mm)
        with bd.Locations(bd.Plane(origin=(-28.5, 0.0, pz), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.Cylinder(radius=10.5, height=3.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # +Y mt6701_sensor_pod open U-arms (exact F.Cu at Y = +43.95 mm = +41.0 magnet + 2.95 mm)
        # Arms extend from Y=+38.0 at X=+/-11.5 to Y=+43.95 at X=+/-6.5; U1 & J1 (Z=65.5..69.6) 100% open!
        for sx in (-1.0, 1.0):
            with bd.Locations((sx * 11.5, 40.9, pz)):
                bd.Box(5.0, 5.8, 8.0)
            with bd.Locations(bd.Plane(origin=(sx * P.POD_PCB_HOLE_X, 43.95, pz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(radius=3.25, height=4.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((sx * 9.0, 41.975, pz)):
                bd.Box(7.0, 3.95, 6.5)

        # -Y cam_arm M5 pivot drop lug (X=-26.0, Y=-29.4..-33.5, Z=46.5..62.0)
        cam_piv_z = pz + P.CAM_ARM_PIVOT_V  # 46.5 mm
        cam_spr_z = pz + P.CAM_SPRING_ANCHOR_V  # 78.0 mm
        with bd.Locations((P.CAM_ARM_PIVOT_U, -31.45, (cam_piv_z + 62.0) / 2.0)):
            bd.Box(11.0, 4.1, 62.0 - cam_piv_z + 10.0)
        with bd.Locations(bd.Plane(origin=(P.CAM_ARM_PIVOT_U, -29.4, cam_piv_z), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=5.5, height=4.1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # -Y spring anchor boss (X=+26.0, Y=-38.0..-33.5, Z=78.0)
        with bd.Locations(bd.Plane(origin=(P.CAM_SPRING_ANCHOR_U, -29.4, cam_spr_z), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=P.M4_BOSS_OD / 2.0, height=8.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Dry-clutch friction pad on +Y upper rim (X=+18.0, Y=+37.5..+39.5, Z=84.0)
        with bd.Locations(bd.Plane(origin=(18.0, 37.0, 84.0), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=3.5, height=2.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # ------------------------------------------------------------------
        # SUBTRACTIONS
        # ------------------------------------------------------------------
        # -X keyed 8.1 mm D-bore + M8 hex nut seat (from X=-25.0 outward to -36.5)
        with bd.Locations(bd.Plane(origin=(-37.0, 0.0, pz), z_dir=(1, 0, 0), x_dir=(0, 1, 0))):
            bd.add(d_bore_cutter(P.GIMBAL_SHAFT_BORE_D, P.GIMBAL_D_FLAT_CHORD_Y, 13.0), mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Plane(origin=(-24.8, 0.0, pz), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
            bd.add(hex_prism_cutter(P.M8_NUT_AF, P.M8_NUT_DEPTH), mode=bd.Mode.SUBTRACT)

        # +X keyed 8.1 mm D-bore for gimbal_magnet_shaft_stub + M3 washer spotface on X=+28.5
        with bd.Locations(bd.Plane(origin=(37.0, 0.0, pz), z_dir=(-1, 0, 0), x_dir=(0, 1, 0))):
            bd.add(d_bore_cutter(P.GIMBAL_SHAFT_BORE_D, P.GIMBAL_D_FLAT_CHORD_Y, 9.5), mode=bd.Mode.SUBTRACT)

        # Y-axis F608-2RS bearing pockets in -Y and +Y cross-beams (flanges on outer faces +/-38.0)
        with bd.Locations(bd.Plane(origin=(0.0, -38.0, pz), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.add(f608_bearing_cutter(7.1), mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Plane(origin=(0.0, -38.0, pz), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=5.2, height=10.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations(bd.Plane(origin=(0.0, 38.0, pz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.add(f608_bearing_cutter(7.1), mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Plane(origin=(0.0, 38.0, pz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(radius=5.2, height=10.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # +Y mt6701_sensor_pod M2.5 self-tap pilots (F.Cu at Y=+43.95)
        for dx in (-P.POD_PCB_HOLE_X, P.POD_PCB_HOLE_X):
            with bd.Locations(bd.Plane(origin=(dx, 44.2, pz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
                bd.Cylinder(
                    radius=P.M25_SELFTAP_PILOT_D / 2.0,
                    height=5.5,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # -Y cam_arm M5 pivot hole (at X=-26.0, Y=-33.5, Z=46.5) & M4 spring anchor insert hole (X=+26.0, Y=-38.0, Z=78.0)
        with bd.Locations(bd.Plane(origin=(P.CAM_ARM_PIVOT_U, -34.0, cam_piv_z), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(
                radius=P.M5_CLEAR_D / 2.0,
                height=6.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations(bd.Plane(origin=(P.CAM_SPRING_ANCHOR_U, -38.2, cam_spr_z), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.Cylinder(
                radius=P.M4_INSERT_PILOT_D / 2.0,
                height=P.M4_INSERT_DEPTH + 0.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part


def gimbal_inner_yoke() -> bd.Part:
    """Drop-in Y-axis inner yoke (57.0 mm outer Y span) with 14/10 mm hollow stick column & removable-shaft D-bores."""
    pz = P.GIMBAL_PIVOT_Z  # 74.0 mm
    hy = P.GIMBAL_INNER_YOKE_Y_SPAN / 2.0  # 28.5 mm (57.0 mm total Y span)
    flange_z = P.GRIP_FLANGE_Z  # 118.0..122.0 mm

    with bd.BuildPart() as bp:
        # Central hub & side arms spanning Y in [-28.5, +28.5]
        # Hollow central column (14 mm OD, Z = 58.0..122.0 mm)
        with bd.Locations((0.0, 0.0, 58.0)):
            bd.Cylinder(
                radius=P.SHAFT_OD / 2.0,
                height=(flange_z + 4.0) - 58.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Top 24 mm grip mount flange (Z = 118.0..122.0 mm)
        with bd.Locations((0.0, 0.0, flange_z)):
            bd.Cylinder(
                radius=P.GRIP_FLANGE_OD / 2.0,
                height=4.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Y-axis side hub block spanning Y in [-28.5, +28.5] with recessed center pockets at |Y| in [7.0, 18.0]
        # -Y pivot arm block (Y = -28.5..-17.5, X = -10..+10, Z = pz +/- 10)
        with bd.Locations((0.0, -23.0, pz)):
            bd.Box(20.0, 11.0, 20.0)
        # +Y pivot arm block (Y = +17.5..+28.5, X = -10..+10, Z = pz +/- 9)
        with bd.Locations((0.0, 23.0, pz)):
            bd.Box(18.0, 11.0, 18.0)

        # Structural side rails bridging +/-Y pivot blocks to central hollow column (X = +/-6.5..+/-10, Y = -20..+20)
        for sx in (-1.0, 1.0):
            with bd.Locations((sx * 7.5, 0.0, pz)):
                bd.Box(5.0, 42.0, 18.0)

        # ------------------------------------------------------------------
        # SUBTRACTIONS
        # ------------------------------------------------------------------
        # Continuous 10.0 mm hollow wire bore through stick column (Z=57..123)
        with bd.Locations((0.0, 0.0, 57.0)):
            bd.Cylinder(
                radius=P.SHAFT_ID / 2.0,
                height=(flange_z + 5.0) - 57.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 2x M3 through-holes on top 24 mm flange at (0, +/-8.5)
        for fy in (-P.GRIP_FLANGE_BOLT_R, P.GRIP_FLANGE_BOLT_R):
            with bd.Locations((0.0, fy, flange_z - 0.5)):
                bd.Cylinder(
                    radius=P.M3_CLEAR_D / 2.0,
                    height=5.0,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # -Y keyed 8.1 mm D-bore + M8 hex nut seat (nut pocket at Y=-17.5..-24.3, D-bore -24.3..-28.5)
        with bd.Locations(bd.Plane(origin=(0.0, -hy - 0.5, pz), z_dir=(0, 1, 0), x_dir=(1, 0, 0))):
            bd.add(d_bore_cutter(P.GIMBAL_SHAFT_BORE_D, P.GIMBAL_D_FLAT_CHORD_Y, 12.0), mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Plane(origin=(0.0, -17.3, pz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.add(hex_prism_cutter(P.M8_NUT_AF, P.M8_NUT_DEPTH), mode=bd.Mode.SUBTRACT)

        # +Y keyed 8.1 mm D-bore for gimbal_magnet_shaft_stub (from Y=+28.5 inward to +17.5)
        with bd.Locations(bd.Plane(origin=(0.0, hy + 0.5, pz), z_dir=(0, -1, 0), x_dir=(1, 0, 0))):
            bd.add(d_bore_cutter(P.GIMBAL_SHAFT_BORE_D, P.GIMBAL_D_FLAT_CHORD_Y, 12.0), mode=bd.Mode.SUBTRACT)

    return bp.part


def gimbal_magnet_shaft_stub() -> bd.Part:
    """Qty 4/set: Removable 7.94 mm journal + D-key + axial M3 retention + 6.08x2.6 mm magnet cup."""
    with bd.BuildPart() as bp:
        # Outer magnet cup collar (Z = -3.0..0.0 mm, tapered -3.0..-1.5 from R=4.00..4.35 for J1 clearance)
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline([
                    (0.0, -3.0),
                    (4.00, -3.0),
                    (4.35, -1.6),
                    (4.55, -1.3),
                    (4.55, 0.0),
                    (0.0, 0.0),
                    (0.0, -3.0),
                ])
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z)

        # Round journal riding inside F608-2RS inner race (Z = -0.1..7.5 mm, OD 7.94 mm)
        with bd.Locations((0.0, 0.0, -0.1)):
            bd.Cylinder(
                radius=P.GIMBAL_SHAFT_JOURNAL_D / 2.0,
                height=7.6,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Anti-rotation D-keyed shaft engaging frame/yoke bore (Z = 7.4..16.2 mm)
        with bd.Locations((0.0, 0.0, 7.4)):
            bd.add(d_bore_cutter(P.GIMBAL_SHAFT_JOURNAL_D, P.GIMBAL_D_FLAT_CHORD_Y - 0.12, 8.8))

        # 6.08 x 2.6 mm non-magnetic diametric magnet cup opening at Z = -3.0..-0.4
        with bd.Locations((0.0, 0.0, -3.05)):
            bd.Cylinder(
                radius=P.MAGNET_CUP_ID / 2.0,
                height=P.MAGNET_CUP_DEPTH + 0.05,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Axial M3 non-ferrous retention pilot from inner tip (Z = 8.2..16.5 -> >= 8.6 mm solid web behind magnet)
        with bd.Locations((0.0, 0.0, 8.2)):
            bd.Cylinder(
                radius=P.M3_SELFTAP_PILOT_D / 2.0,
                height=8.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part


def cam_hub_coupler() -> bd.Part:
    """Qty 4/set: Keyed PA12 hub sleeve coupling M8x35 bolt (flush 5.3 mm hex pocket) + cam against F608-2RS."""
    with bd.BuildPart() as bp:
        # Outer hex-head flange (Z = 0.0..3.5 mm, OD 21.0 mm)
        bd.Cylinder(
            radius=10.5,
            height=3.5,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        # Keyed D-drive sleeve for cam_soft_center / cam_linear_nocenter (Z = 3.4..8.5 mm, OD 18.3 mm)
        with bd.Locations((0.0, 0.0, 3.4)):
            bd.add(d_bore_cutter(P.CAM_COUPLER_OD, P.CAM_COUPLER_FLAT_Y, 5.1))
        # Bearing inner-race stand-off collar (Z = 8.4..9.5 mm, OD 11.6 mm -> clears F608 seal)
        with bd.Locations((0.0, 0.0, 8.4)):
            bd.Cylinder(
                radius=5.8,
                height=1.1,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Central 8.2 mm M8 through-bore
        with bd.Locations((0.0, 0.0, -0.5)):
            bd.Cylinder(
                radius=P.M8_CLEAR_D / 2.0,
                height=10.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Outer 13.2 mm AF hex socket for M8 bolt head (Z = -0.2..5.3 mm -> bolt head sits 100% flush!)
        with bd.Locations((0.0, 0.0, -0.2)):
            bd.add(hex_prism_cutter(P.M8_NUT_AF, 5.5), mode=bd.Mode.SUBTRACT)

    return bp.part


def cam_arm() -> bd.Part:
    """Flat-printable cam follower arm with 625-2RS boss and M4 brass-insert spring anchor."""
    with bd.BuildPart() as bp:
        # Main beam (52 mm center-to-center)
        with bd.BuildSketch(bd.Plane.XY):
            with bd.Locations((23.0, 0.0)):
                bd.RectangleRounded(58.0, 13.0, 6.0)
        bd.extrude(amount=5.0)

        # Raised 1.0 mm spacer boss at follower location (X=26.0, Y=0)
        with bd.Locations((26.0, 0.0, 5.0)):
            bd.Cylinder(radius=4.0, height=1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Pivot M5 hole at (0, 0)
        with bd.Locations((0.0, 0.0, -0.5)):
            bd.Cylinder(
                radius=P.M5_CLEAR_D / 2.0,
                height=7.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 625-2RS follower M5 bolt hole at (26.0, 0)
        with bd.Locations((26.0, 0.0, -0.5)):
            bd.Cylinder(
                radius=P.M5_CLEAR_D / 2.0,
                height=7.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # M4 steel bolt spring anchor (M4 insert pilot at 46.0, 0 — NO plastic hook!)
        with bd.Locations((46.0, 0.0, -0.5)):
            bd.Cylinder(
                radius=P.M4_INSERT_PILOT_D / 2.0,
                height=6.5,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

    return bp.part


def cam_arm_metal_sketch() -> bd.Sketch:
    """2D laser-cut 5.0 mm metal plate profile for cam_arm (4.4 mm M4 bolt + nyloc through-hole at X=46)."""
    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.Locations((23.0, 0.0)):
            bd.RectangleRounded(58.0, 13.0, 6.0)
        for hx in (0.0, 26.0):
            with bd.Locations((hx, 0.0)):
                bd.Circle(radius=P.M5_CLEAR_D / 2.0, mode=bd.Mode.SUBTRACT)
        with bd.Locations((46.0, 0.0)):
            bd.Circle(radius=P.M4_CLEAR_D / 2.0, mode=bd.Mode.SUBTRACT)
    return sk.sketch


def cam_profile_points(soft_center: bool) -> list[tuple[float, float]]:
    """Return 2D cam track points around (0, 0) with cam lobe pointing -Y (downward in world -Z)."""
    pts: list[tuple[float, float]] = []
    for i in range(65):
        ang_deg = -34.0 + 68.0 * (i / 64.0)
        ang = math.radians(ang_deg)
        a = abs(ang_deg)
        if soft_center:
            if a <= 22.0:
                r = 19.5 + 4.0 * 0.5 * (1.0 - math.cos(a * math.pi / 22.0))
            else:
                r = 23.5 + (a - 22.0) * 0.25
        else:
            r = 20.5 + max(0.0, a - 21.0) * 0.30
        pts.append((r * math.sin(ang), -r * math.cos(ang)))
    return pts


def cam_profile_sketch(soft_center: bool) -> bd.Sketch:
    """2D cam profile (closed perimeter with R=12.0 mm hub wrap + subtracted keyed coupler D-bore)."""
    pts = cam_profile_points(soft_center)
    # Close perimeter cleanly around hub (R=12.0 mm -> >= 2.75 mm radial wall around 18.45 mm bore)
    for i in range(17):
        ang_deg = 34.0 + (292.0 * i / 16.0)
        ang = math.radians(ang_deg)
        pts.append((12.0 * math.sin(ang), -12.0 * math.cos(ang)))
    pts.append(pts[0])

    r_bore = P.CAM_COUPLER_BORE_D / 2.0
    flat_y = P.CAM_COUPLER_FLATS_BORE_Y
    with bd.BuildSketch(bd.Plane.XY) as bore_sk:
        bd.Circle(radius=r_bore)
        if flat_y < r_bore:
            cut_h = r_bore - flat_y + 1.0
            with bd.Locations((0.0, flat_y + cut_h / 2.0)):
                bd.Rectangle(P.CAM_COUPLER_BORE_D + 2.0, cut_h, mode=bd.Mode.SUBTRACT)

    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.BuildLine():
            bd.Polyline(pts)
        bd.make_face()
        bd.add(bore_sk.sketch, mode=bd.Mode.SUBTRACT)

    return sk.sketch


def _build_cam_plate(soft_center: bool) -> bd.Part:
    """Build a 5.0 mm thick flat-printable cam plate (+/-20 deg throw, 18.45 mm coupler D-bore)."""
    with bd.BuildPart() as bp:
        bd.add(cam_profile_sketch(soft_center))
        bd.extrude(amount=5.0)
    return bp.part


def cam_soft_center() -> bd.Part:
    return _build_cam_plate(soft_center=True)


def cam_linear_nocenter() -> bd.Part:
    return _build_cam_plate(soft_center=False)


def gimbal_top_dust_cover() -> bd.Part:
    """Removable top cover sitting at Z=96.0 mm with raised dome (ceiling +6.5 mm) & 52 mm (+/-20, +/-20 deg) gaiter."""
    hw, hl = P.GIMBAL_HOUSING_W, P.GIMBAL_HOUSING_L
    plate = rounded_plate(hw, hl, 3.0, radius=6.0)
    lip_outer = rounded_plate(hw - 6.6, hl - 6.6, 2.0, radius=3.5)
    lip_inner = rounded_plate(hw - 10.6, hl - 10.6, 2.5, radius=2.5)
    dome_outer = rounded_plate(100.0, 100.0, 7.5, radius=8.0)
    dome_inner = rounded_plate(94.0, 94.0, 7.5, radius=6.0)

    with bd.BuildPart() as bp:
        bd.add(plate)
        # Inner alignment register lip (Z = -2.0..0.0)
        with bd.Locations((0.0, 0.0, -2.0)):
            bd.add(lip_outer)
        with bd.Locations((0.0, 0.0, -2.2)):
            bd.add(lip_inner, mode=bd.Mode.SUBTRACT)

        # Raised central dome (outer Z=2.5..10.0, inner ceiling at Z=6.5 mm above Z=96.0 -> Z_world=102.5)
        with bd.Locations((0.0, 0.0, 2.5)):
            bd.add(dome_outer)
        with bd.Locations((0.0, 0.0, -1.0)):
            bd.add(dome_inner, mode=bd.Mode.SUBTRACT)

        # Raised gaiter boot collar (OD 65 mm, Z=9.5..11.5)
        with bd.Locations((0.0, 0.0, 9.5)):
            bd.Cylinder(radius=32.5, height=2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Central (+/-20, +/-20 deg) circular shaft gaiter aperture (55.0 mm dia, clears 14 mm shaft by >1.5 mm)
        with bd.Locations((0.0, 0.0, -1.0)):
            bd.Cylinder(
                radius=27.5,
                height=14.0,
                mode=bd.Mode.SUBTRACT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # 4x M3 corner screw holes (+/-52.0, +/-52.0)
        for cx, cy in mount_pattern_coords(104.0):
            with bd.Locations((cx, cy, -2.5)):
                bd.Cylinder(
                    radius=P.M3_CLEAR_D / 2.0,
                    height=6.5,
                    mode=bd.Mode.SUBTRACT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

    return bp.part
