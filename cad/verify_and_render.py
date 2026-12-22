"""STL watertightness / void verification and Warm Sand/Espresso PNG rendering."""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

from src import params as P
from src import side_console as SC


# Grounded Earth Palette
BG_SAND = "#F4EFE6"
INK_ESPRESSO = "#2D241E"
COL_HOUSING = "#3D3128"     # Dark Espresso (housings/enclosures)
COL_PA12 = "#5A4B41"        # Charcoal Espresso (PA12 nylon structural)
COL_ACCENT = "#C45B33"      # Terracotta (grips / levers / triggers)
COL_BRASS = "#B88A3E"       # Warm Brass / Gold (rollers / cams / hardware)
COL_SLATE = "#7A7067"       # Muted Slate (covers / clips / dongle)


def verify_all_stls(stl_dir: Path) -> list[dict]:
    """Verify watertightness, consistent winding, positive volume, bbox, and zero trapped voids."""
    results: list[dict] = []
    stl_files = sorted(stl_dir.glob("*.stl"))
    if not stl_files:
        raise RuntimeError(f"No STL files found in {stl_dir}")

    failures = []
    for f in stl_files:
        mesh = trimesh.load(str(f))
        parts = mesh.split(only_watertight=False)
        wt = bool(mesh.is_watertight)
        wind = bool(mesh.is_winding_consistent)
        vol = float(mesh.volume) / 1000.0
        ext = [round(float(v), 2) for v in mesh.extents]
        n_shells = len(parts)
        ok = wt and wind and vol > 0.0 and all(e > 0.0 for e in ext) and n_shells == 1
        row = {
            "name": f.stem,
            "watertight": wt,
            "winding": wind,
            "shells": n_shells,
            "vol_cm3": round(vol, 3),
            "bbox": ext,
            "ok": ok,
        }
        results.append(row)
        status = "PASS" if ok else "FAIL"
        print(
            f"[VERIFY] {status} {f.stem:26s} wt={wt} wind={wind} shells={n_shells} "
            f"vol={vol:7.2f} cm3 bbox={ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f}"
        )
        if not ok:
            failures.append(row)

    if failures:
        raise RuntimeError(f"{len(failures)} STL verification failure(s): {[r['name'] for r in failures]}")
    return results


def verify_magnetic_keepouts() -> None:
    """Verify >= 15.0 mm keepout between gimbal MT6701 magnets and all carbon-steel spring/bolt anchors."""
    pz = P.GIMBAL_PIVOT_Z
    magnets = {
        "X_axis_magnet": np.array([48.95, 0.0, pz]),
        "Y_axis_magnet": np.array([0.0, 40.95, pz]),
    }
    steel_anchors = {
        "X_cam_arm_pivot": np.array([-43.5, P.CAM_ARM_PIVOT_U, pz + P.CAM_ARM_PIVOT_V]),
        "X_spring_anchor": np.array([-43.5, P.CAM_SPRING_ANCHOR_U, pz + P.CAM_SPRING_ANCHOR_V]),
        "X_cam_M8_bolt": np.array([-50.0, 0.0, pz]),
        "Y_cam_arm_pivot": np.array([P.CAM_ARM_PIVOT_U, -36.0, pz + P.CAM_ARM_PIVOT_V]),
        "Y_spring_anchor": np.array([P.CAM_SPRING_ANCHOR_U, -36.0, pz + P.CAM_SPRING_ANCHOR_V]),
        "Y_cam_M8_bolt": np.array([0.0, -42.0, pz]),
    }
    min_dist = float("inf")
    for m_name, m_pos in magnets.items():
        for s_name, s_pos in steel_anchors.items():
            d = float(np.linalg.norm(m_pos - s_pos))
            min_dist = min(min_dist, d)
            if d < P.FERROUS_KEEPOUT_MIN:
                raise RuntimeError(f"Ferrous keepout violation: {m_name} to {s_name} = {d:.2f} mm < 15.0 mm")
    print(f"[KEEPOUT] PASS: minimum magnet-to-steel distance = {min_dist:.2f} mm (>= {P.FERROUS_KEEPOUT_MIN:.1f} mm)")


def _transform_mesh(
    stl_path: Path,
    translate: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotate_xyz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> trimesh.Trimesh:
    mesh = trimesh.load(str(stl_path))
    rx, ry, rz = [math.radians(a) for a in rotate_xyz_deg]
    if rx:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(rx, [1, 0, 0]))
    if ry:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(ry, [0, 1, 0]))
    if rz:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(rz, [0, 0, 1]))
    mesh.apply_translation(translate)
    return mesh


def _shade_faces(mesh: trimesh.Trimesh, hex_color: str, alpha: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    rgb = np.array(matplotlib.colors.to_rgb(hex_color))
    normals = mesh.face_normals
    light1 = np.array([0.45, -0.55, 0.70])
    light1 /= np.linalg.norm(light1)
    light2 = np.array([-0.6, 0.4, 0.5])
    light2 /= np.linalg.norm(light2)
    diff = 0.55 * np.clip(normals @ light1, 0.0, 1.0) + 0.20 * np.clip(normals @ light2, 0.0, 1.0) + 0.35
    colors = np.clip(rgb[None, :] * diff[:, None], 0.0, 1.0)
    rgba = np.column_stack([colors, np.full(len(colors), alpha)])
    tris = mesh.vertices[mesh.faces]
    return tris, rgba


def _plot_meshes(
    ax,
    items: list[tuple[trimesh.Trimesh, str, float]],
    elev: float = 26.0,
    azim: float = -55.0,
    title: str = "",
) -> None:
    all_pts = []
    all_tris = []
    all_rgba = []
    for mesh, col, alpha in items:
        tris, rgba = _shade_faces(mesh, col, alpha)
        all_tris.append(tris)
        all_rgba.append(rgba)
        all_pts.append(mesh.bounds)

    poly = Poly3DCollection(
        np.concatenate(all_tris, axis=0),
        facecolors=np.concatenate(all_rgba, axis=0),
        edgecolors="none",
        antialiased=False,
    )
    ax.add_collection3d(poly)

    bounds = np.vstack(all_pts)
    mins = bounds[0::2].min(axis=0)
    maxs = bounds[1::2].max(axis=0)
    center = (mins + maxs) / 2.0
    span = float(np.max(maxs - mins)) * 0.44

    ax.set_xlim(center[0] - span, center[0] + span)
    ax.set_ylim(center[1] - span, center[1] + span)
    ax.set_zlim(center[2] - span, center[2] + span)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_facecolor(BG_SAND)
    ax.set_axis_off()
    if title:
        ax.set_title(title, color=INK_ESPRESSO, fontsize=11, fontweight="bold", pad=2)


def _save_fig(fig, out_path: Path, suptitle: str) -> None:
    fig.suptitle(suptitle, color=INK_ESPRESSO, fontsize=14, fontweight="bold", y=0.98)
    fig.patch.set_facecolor(BG_SAND)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.90, bottom=0.02, wspace=0.02)
    fig.savefig(str(out_path), dpi=180, bbox_inches="tight", facecolor=BG_SAND)
    plt.close(fig)
    print(f"[RENDER] Saved {out_path.name}")


def _transform_mesh_mat(stl_path: Path, mat: np.ndarray) -> trimesh.Trimesh:
    mesh = trimesh.load(str(stl_path))
    mesh.apply_transform(mat)
    return mesh


def _v3_console_items(s, open_deg: float = P.CONSOLE_HINGE_MAX_OPEN_DEG, exploded: bool = False) -> list[tuple[trimesh.Trimesh, str, float]]:
    """Build Symmetric Side Console V3 assembly in open tilted playing pose (22-deg slope + 144-deg hinge)."""
    sp = SC.console_slope_plane()
    sp_mat = np.eye(4)
    sp_mat[:3, 0] = tuple(sp.x_dir)
    sp_mat[:3, 1] = tuple(sp.y_dir)
    sp_mat[:3, 2] = tuple(sp.z_dir)
    sp_mat[:3, 3] = tuple(sp.origin)

    dz_fp = 32.0 if exploded else 0.0
    dy_io = 26.0 if exploded else 0.0
    dz_lip = -22.0 if exploded else 0.0
    dz_cov = 24.0 if exploded else 0.0

    piv = [0.0, P.CONSOLE_HINGE_PIVOT_Y_SLP, P.CONSOLE_HINGE_PIVOT_Z_SLP]
    hinge_rot = trimesh.transformations.rotation_matrix(math.radians(-open_deg), [1, 0, 0], piv)
    lid_slp_tf = (
        hinge_rot
        @ trimesh.transformations.translation_matrix([0.0, P.CONSOLE_CENTER_CY_SLP, P.LID_TOTAL_H])
        @ trimesh.transformations.rotation_matrix(math.radians(180.0), [0, 1, 0])
    )
    cov_slp_tf = (
        hinge_rot
        @ trimesh.transformations.translation_matrix([0.0, P.CONSOLE_CENTER_CY_SLP, P.LID_TOTAL_H + dz_cov])
    )
    bar_r_slp_tf = lid_slp_tf @ trimesh.transformations.translation_matrix([P.SCREEN_7IN_CLAMP_BOSS_X, 0.0, 8.0])
    bar_l_slp_tf = (
        lid_slp_tf
        @ trimesh.transformations.translation_matrix([-P.SCREEN_7IN_CLAMP_BOSS_X, 0.0, 8.0])
        @ trimesh.transformations.rotation_matrix(math.radians(180.0), [0, 0, 1])
    )

    items = [
        (_transform_mesh(s("console_housing"), (0, 0, 0)), COL_HOUSING, 1.0),
        (_transform_mesh(s("console_rear_io_plate"), (0, dy_io, 0)), COL_ACCENT, 1.0),
        (_transform_mesh(s("console_desk_edge_lip"), (0, 0, dz_lip)), COL_PA12, 1.0),
        (_transform_mesh_mat(s("console_faceplate_center"), sp_mat @ trimesh.transformations.translation_matrix([0.0, P.CONSOLE_CENTER_CY_SLP, -P.CONSOLE_CENTER_POCKET_DEPTH + dz_fp])), COL_SLATE, 0.98),
        (_transform_mesh_mat(s("console_faceplate_left"), sp_mat @ trimesh.transformations.translation_matrix([-P.CONSOLE_WING_CENTER_X, 0.0, dz_fp]) @ trimesh.transformations.rotation_matrix(math.radians(180.0), [1, 0, 0])), COL_SLATE, 0.98),
        (_transform_mesh_mat(s("console_faceplate_right"), sp_mat @ trimesh.transformations.translation_matrix([P.CONSOLE_WING_CENTER_X, 0.0, -P.CONSOLE_PLATE_T + dz_fp])), COL_SLATE, 0.98),
        (_transform_mesh_mat(s("console_cat_dial_knob"), sp_mat @ trimesh.transformations.translation_matrix([0.0, -14.0 + P.CONSOLE_CENTER_CY_SLP, P.CONSOLE_CENTER_TRAY_Z + 0.5 + dz_fp])), COL_BRASS, 1.0),
        (_transform_mesh_mat(s("console_ignition_wing_knob"), sp_mat @ trimesh.transformations.translation_matrix([-58.0, 24.0 + P.CONSOLE_CENTER_CY_SLP, P.CONSOLE_CENTER_TRAY_Z + dz_fp])), COL_ACCENT, 1.0),
        (_transform_mesh_mat(s("console_lid_housing"), sp_mat @ lid_slp_tf), COL_HOUSING, 0.96),
        (_transform_mesh_mat(s("console_lid_back_cover"), sp_mat @ cov_slp_tf), COL_SLATE, 0.96),
        (_transform_mesh_mat(s("console_7in_clamp_bar"), sp_mat @ bar_r_slp_tf), COL_BRASS, 1.0),
        (_transform_mesh_mat(s("console_7in_clamp_bar"), sp_mat @ bar_l_slp_tf), COL_BRASS, 1.0),
    ]
    for lx in SC.LEFT_LEVER_XS:
        items.append((_transform_mesh_mat(s("console_lever_arm"), sp_mat @ trimesh.transformations.translation_matrix([lx, SC.LEFT_LEVER_Y_SLP, P.CONSOLE_POT_CENTER_Z_SLP + dz_fp])), COL_PA12, 1.0))
        items.append((_transform_mesh_mat(s("console_lever_knob"), sp_mat @ trimesh.transformations.translation_matrix([lx, SC.LEFT_LEVER_Y_SLP, P.CONSOLE_POT_CENTER_Z_SLP + 56.0 + dz_fp])), COL_ACCENT, 1.0))
    return items


def render_all_views(stl_dir: Path, render_dir: Path) -> None:
    render_dir.mkdir(parents=True, exist_ok=True)
    s = lambda name: stl_dir / f"{name}.stl"

    # 1. cockpit_overview.png (Left stick + Right stick + V3 Side Console Open 144 deg + Dongle + Battery)
    def build_stick_assembly(x_off: float, left: bool) -> list[tuple[trimesh.Trimesh, str, float]]:
        g_front = "grip_left_front" if left else "grip_right_front"
        g_back = "grip_left_back" if left else "grip_right_back"
        g_palm = "grip_tpu_palm_pad_left" if left else "grip_tpu_palm_pad_right"
        g_finger = "grip_tpu_finger_pad_left" if left else "grip_tpu_finger_pad_right"
        grip_z = P.GRIP_FLANGE_Z + 4.0  # 122.0 mm
        return [
            (_transform_mesh(s("gimbal_base_housing"), (x_off, 0, 0)), COL_HOUSING, 1.0),
            (_transform_mesh(s("gimbal_top_dust_cover"), (x_off, 0, P.GIMBAL_HOUSING_H)), COL_SLATE, 0.85),
            (_transform_mesh(s("gimbal_outer_frame"), (x_off, 0, 0)), COL_PA12, 1.0),
            (_transform_mesh(s("gimbal_inner_yoke"), (x_off, 0, 0)), COL_BRASS, 1.0),
            (_transform_mesh(s(g_front), (x_off, 0, grip_z)), COL_ACCENT, 1.0),
            (_transform_mesh(s(g_back), (x_off, 0, grip_z)), COL_PA12, 1.0),
            (_transform_mesh(s(g_palm), (x_off, 0, grip_z)), COL_HOUSING, 1.0),
            (_transform_mesh(s(g_finger), (x_off, 0, grip_z)), COL_HOUSING, 1.0),
            (_transform_mesh(s("battery_holster_21700"), (x_off, 80.0, 4.0), (0, 0, 180)), COL_HOUSING, 1.0),
        ]

    console_items = _v3_console_items(s, open_deg=P.CONSOLE_HINGE_MAX_OPEN_DEG, exploded=False) + [
        (_transform_mesh(s("usb_dongle_case_bottom"), (0, -125.0, 0)), COL_BRASS, 1.0),
        (_transform_mesh(s("usb_dongle_case_top"), (0, -125.0, 6.2)), COL_ACCENT, 1.0),
    ]
    overview_items = build_stick_assembly(-265.0, True) + console_items + build_stick_assembly(265.0, False)

    fig = plt.figure(figsize=(15, 7.0))
    ax1 = fig.add_subplot(121, projection="3d")
    _plot_meshes(ax1, overview_items, elev=24, azim=-62, title="Front Isometric Assembly (-Y Operator)")
    ax2 = fig.add_subplot(122, projection="3d")
    _plot_meshes(ax2, overview_items, elev=58, azim=-90, title="Operator Overhead View (-Y Bottom)")
    _save_fig(fig, render_dir / "cockpit_overview.png", "heavy-sim-cockpit v1.0 — Symmetric V3 Clamshell & Dual Sticks")

    # 2. gimbal_exploded.png
    gimbal_items = [
        (_transform_mesh(s("gimbal_base_housing"), (0, 0, 0)), COL_HOUSING, 0.92),
        (_transform_mesh(s("gimbal_outer_frame"), (0, 0, 65.0)), COL_PA12, 1.0),
        (_transform_mesh(s("gimbal_inner_yoke"), (0, 0, 145.0)), COL_BRASS, 1.0),
        (_transform_mesh(s("gimbal_top_dust_cover"), (0, 0, 290.0)), COL_SLATE, 0.96),
        (_transform_mesh(s("gimbal_magnet_shaft_stub"), (62.0, 0.0, 140.0), (0, -90, 0)), COL_ACCENT, 1.0),
        (_transform_mesh(s("cam_hub_coupler"), (-72.0, 0.0, 140.0), (0, 90, 0)), COL_SLATE, 1.0),
        (_transform_mesh(s("cam_soft_center"), (-95.0, -25.0, 115.0), (0, 90, 0)), COL_ACCENT, 1.0),
        (_transform_mesh(s("cam_linear_nocenter"), (-95.0, 25.0, 115.0), (0, 90, 0)), COL_BRASS, 1.0),
        (_transform_mesh(s("cam_arm"), (-95.0, 0.0, 55.0), (0, 90, 0)), COL_PA12, 1.0),
        (_transform_mesh(s("gimbal_wireless_port_plug"), (P.WIRELESS_PORT_X, 82.0, P.WIRELESS_PORT_Z), (90, 0, 0)), COL_ACCENT, 1.0),
    ]
    fig = plt.figure(figsize=(14, 7.0))
    ax1 = fig.add_subplot(121, projection="3d")
    _plot_meshes(ax1, gimbal_items, elev=22, azim=-50, title="Exploded 2-Axis Removable-Shaft Gimbal")
    ax2 = fig.add_subplot(122, projection="3d")
    _plot_meshes(ax2, gimbal_items, elev=16, azim=135, title="+Y Rear Cutouts & Sensor / Cam Sides")
    _save_fig(fig, render_dir / "gimbal_exploded.png", "Raised 2-Axis Gimbal, Removable Shafts & Couplers (Exploded)")

    # 3. grip_engcon_detail.png
    grip_items = [
        (_transform_mesh(s("grip_left_front"), (-70.0, 16.0, 0)), COL_ACCENT, 1.0),
        (_transform_mesh(s("grip_left_back"), (-70.0, -16.0, 0)), COL_PA12, 1.0),
        (_transform_mesh(s("grip_tpu_finger_pad_left"), (-70.0, 16.0, 0)), COL_BRASS, 1.0),
        (_transform_mesh(s("grip_tpu_palm_pad_left"), (-70.0, -16.0, 0)), COL_BRASS, 1.0),
        (_transform_mesh(s("grip_right_front"), (70.0, 16.0, 0)), COL_ACCENT, 1.0),
        (_transform_mesh(s("grip_right_back"), (70.0, -16.0, 0)), COL_PA12, 1.0),
        (_transform_mesh(s("grip_tpu_finger_pad_right"), (70.0, 16.0, 0)), COL_BRASS, 1.0),
        (_transform_mesh(s("grip_tpu_palm_pad_right"), (70.0, -16.0, 0)), COL_BRASS, 1.0),
        (_transform_mesh(s("grip_fit_test_left"), (0.0, -90.0, 0)), COL_SLATE, 0.96),
        (_transform_mesh(s("thumb_roller_wheel"), (-15.0, 0.0, 40.0), (90, 0, 0)), COL_BRASS, 1.0),
        (_transform_mesh(s("index_trigger"), (15.0, 0.0, 50.0)), COL_BRASS, 1.0),
        (_transform_mesh(s("thumb_button_cap"), (0.0, 0.0, 20.0)), COL_ACCENT, 1.0),
    ]
    fig = plt.figure(figsize=(14, 7.0))
    ax1 = fig.add_subplot(121, projection="3d")
    _plot_meshes(ax1, grip_items, elev=20, azim=-55, title="158 mm Engcon Grips + 75A TPU Finger Pads")
    ax2 = fig.add_subplot(122, projection="3d")
    _plot_meshes(ax2, grip_items, elev=22, azim=145, title="26-Deg Faceplate, 75A TPU Palm Swell & Rollers")
    _save_fig(fig, render_dir / "grip_engcon_detail.png", "158 mm Engcon / Caldaro Split Grips, 75A TPU Pads & Rollers")

    # 4. side_console_detail.png (Symmetric V3 open 144-deg tilted pose + exploded modular plates/lid/lip)
    sc_items = _v3_console_items(s, open_deg=P.CONSOLE_HINGE_MAX_OPEN_DEG, exploded=True) + [
        (_transform_mesh(s("battery_holster_21700"), (-235.0, 0.0, 0.0)), COL_PA12, 1.0),
        (_transform_mesh(s("battery_holster_lid"), (-235.0, 0.0, 92.0)), COL_ACCENT, 1.0),
        (_transform_mesh(s("battery_mount_4040_clip"), (-235.0, -45.0, 10.0)), COL_BRASS, 1.0),
        (_transform_mesh(s("usb_dongle_case_bottom"), (230.0, 0.0, 0.0)), COL_PA12, 1.0),
        (_transform_mesh(s("usb_dongle_case_top"), (230.0, 0.0, 22.0)), COL_ACCENT, 1.0),
        (_transform_mesh(s("tolerance_test_block"), (230.0, -60.0, 0.0)), COL_BRASS, 1.0),
    ]
    fig = plt.figure(figsize=(15, 7.5))
    ax1 = fig.add_subplot(121, projection="3d")
    _plot_meshes(ax1, sc_items, elev=22, azim=-55, title="V3 Symmetric 324x140 (22-deg Slope, 144-deg Lid)")
    ax2 = fig.add_subplot(122, projection="3d")
    _plot_meshes(ax2, sc_items, elev=22, azim=135, title="+Y Rear I/O Bay, Louvers, Hinge Stops & VESA-75")
    _save_fig(fig, render_dir / "side_console_detail.png", "Symmetric Side Console V3 (Forward-Folding 7\" Clamshell) & Peripherals")


def main() -> None:
    cad_root = Path(__file__).resolve().parent
    stl_dir = cad_root / "stl"
    render_dir = cad_root / "renders"

    results = verify_all_stls(stl_dir)
    verify_magnetic_keepouts()
    render_all_views(stl_dir, render_dir)

    tot_stl_vol = sum(r["vol_cm3"] for r in results)
    print(
        f"\n[ALL CHECKS PASSED] {len(results)}/{len(results)} STL parts watertight, consistent, and void-free "
        f"(unique STL sum = {tot_stl_vol:.2f} cm3)."
    )


if __name__ == "__main__":
    main()
