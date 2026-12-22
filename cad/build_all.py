"""Master CAD build script for heavy-sim-cockpit.

Exports all parts to:
- cad/step/<part>.step
- cad/stl/<part>.stl
- cad/ORDER_AND_PRINT/0_START_HERE_ORDER_GUIDE.md
- cad/ORDER_AND_PRINT/1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/ (10 .step, 1 single JLCPCB upload)
- cad/ORDER_AND_PRINT/2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/ (4 .step, optional SLA or home FDM)
- cad/ORDER_AND_PRINT/3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/ (22 .step in Grips 4 + Enclosures 10 + 8)
- cad/ORDER_AND_PRINT/4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/ (4 .stl + TPU_PRINT_AND_INSTALL_NOTES.txt)
- cad/ORDER_AND_PRINT/5_PRINT_AT_HOME_FIRST_FIT_TESTS/ (2 .stl)
- cad/ORDER_AND_PRINT/6_OPTIONAL_METAL_LASER_CUT_5MM_DXF/ (3 .dxf + 3 matching .step files + METAL_ORDER_NOTES.txt)
"""

from __future__ import annotations

import argparse
import io
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import build123d as bd
import trimesh

from src import battery_and_dongle, gimbal, grip, side_console, test_prints

MAX_JLCPCB_FILES_PER_BATCH = 10


@dataclass(frozen=True)
class PartSpec:
    name: str
    builder: Callable[[], bd.Part]
    tier: str       # "sls_core", "sla_knobs", "home_grips", "home_enclosures", "tpu_pads", "fdm_test"
    qty: int
    material: str


PART_CATALOG: list[PartSpec] = [
    # Folder 1 — JLCPCB 3201PA-F SLS Nylon Mechanical Core (10 .step files — 1 single upload)
    PartSpec("gimbal_inner_yoke", gimbal.gimbal_inner_yoke, "sls_core", 2, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("gimbal_outer_frame", gimbal.gimbal_outer_frame, "sls_core", 2, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("gimbal_magnet_shaft_stub", gimbal.gimbal_magnet_shaft_stub, "sls_core", 4, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("cam_hub_coupler", gimbal.cam_hub_coupler, "sls_core", 4, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("cam_arm", gimbal.cam_arm, "sls_core", 4, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("cam_soft_center", gimbal.cam_soft_center, "sls_core", 4, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("cam_linear_nocenter", gimbal.cam_linear_nocenter, "sls_core", 4, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("thumb_roller_wheel", grip.thumb_roller_wheel, "sls_core", 4, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("index_trigger", grip.index_trigger, "sls_core", 2, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),
    PartSpec("console_lever_arm", side_console.console_lever_arm, "sls_core", 2, "JLCPCB 3201PA-F SLS Nylon (Grayish Black)"),

    # Folder 2 — Optional JLCPCB SLA Resin (Imagine Black / 9000R) or Home FDM 0.12 mm Smooth Knobs (4 .step files)
    PartSpec("thumb_button_cap", grip.thumb_button_cap, "sla_knobs", 6, "JLCPCB SLA Resin (Imagine Black) or Home FDM"),
    PartSpec("console_lever_knob", side_console.console_lever_knob, "sla_knobs", 2, "JLCPCB SLA Resin (Imagine Black) or Home FDM"),
    PartSpec("console_cat_dial_knob", side_console.console_cat_dial_knob, "sla_knobs", 1, "JLCPCB SLA Resin (Imagine Black) or Home FDM"),
    PartSpec("console_ignition_wing_knob", side_console.console_ignition_wing_knob, "sla_knobs", 1, "JLCPCB SLA Resin (Imagine Black) or Home FDM"),

    # Folder 3 (Subfolder 1) — Home FDM Matte ASA / PETG-CF Grips (4 .step files)
    PartSpec("grip_left_front", grip.grip_left_front, "home_grips", 1, "Home FDM Matte ASA / PETG-CF"),
    PartSpec("grip_left_back", grip.grip_left_back, "home_grips", 1, "Home FDM Matte ASA / PETG-CF"),
    PartSpec("grip_right_front", grip.grip_right_front, "home_grips", 1, "Home FDM Matte ASA / PETG-CF"),
    PartSpec("grip_right_back", grip.grip_right_back, "home_grips", 1, "Home FDM Matte ASA / PETG-CF"),

    # Folder 3 (Subfolders 2-3) — Home FDM PETG / ASA Enclosures & Console (18 .step files)
    PartSpec("gimbal_base_housing", gimbal.gimbal_base_housing, "home_enclosures", 2, "Home FDM PETG / ASA"),
    PartSpec("gimbal_top_dust_cover", gimbal.gimbal_top_dust_cover, "home_enclosures", 2, "Home FDM PETG / ASA"),
    PartSpec("gimbal_wireless_port_plug", gimbal.gimbal_wireless_port_plug, "home_enclosures", 2, "Home FDM PETG / ASA"),
    PartSpec("battery_holster_21700", battery_and_dongle.battery_holster_21700, "home_enclosures", 2, "Home FDM PETG / ASA"),
    PartSpec("battery_holster_lid", battery_and_dongle.battery_holster_lid, "home_enclosures", 2, "Home FDM PETG / ASA"),
    PartSpec("battery_mount_4040_clip", battery_and_dongle.battery_mount_4040_clip, "home_enclosures", 2, "Home FDM PETG / ASA"),
    PartSpec("usb_dongle_case_top", battery_and_dongle.usb_dongle_case_top, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("usb_dongle_case_bottom", battery_and_dongle.usb_dongle_case_bottom, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_housing", side_console.console_housing, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_rear_io_plate", side_console.console_rear_io_plate, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_faceplate_center", side_console.console_faceplate_center, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_faceplate_left", side_console.console_faceplate_left, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_faceplate_right", side_console.console_faceplate_right, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_lid_housing", side_console.console_lid_housing, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_lid_back_cover", side_console.console_lid_back_cover, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_7in_clamp_bar", side_console.console_7in_clamp_bar, "home_enclosures", 2, "Home FDM PETG / ASA"),
    PartSpec("console_desk_edge_lip", side_console.console_desk_edge_lip, "home_enclosures", 1, "Home FDM PETG / ASA"),
    PartSpec("console_devkit_cradle", side_console.console_devkit_cradle, "home_enclosures", 1, "Home FDM PETG / ASA"),

    # Folder 5 — Home FDM Fast Fit Tests (2 .stl files)
    PartSpec("tolerance_test_block", test_prints.tolerance_test_block, "fdm_test", 1, "Home FDM PETG / ASA"),
    PartSpec("grip_fit_test_left", test_prints.grip_fit_test_left, "fdm_test", 1, "Home FDM PETG / ASA"),

    # Folder 4 — Home FDM 75A-85A TPU Ergonomic Comfort Pads (4 .stl files)
    PartSpec("grip_tpu_palm_pad_left", grip.grip_tpu_palm_pad_left, "tpu_pads", 1, "Home FDM 75A-85A TPU"),
    PartSpec("grip_tpu_palm_pad_right", grip.grip_tpu_palm_pad_right, "tpu_pads", 1, "Home FDM 75A-85A TPU"),
    PartSpec("grip_tpu_finger_pad_left", grip.grip_tpu_finger_pad_left, "tpu_pads", 1, "Home FDM 75A-85A TPU"),
    PartSpec("grip_tpu_finger_pad_right", grip.grip_tpu_finger_pad_right, "tpu_pads", 1, "Home FDM 75A-85A TPU"),
]


def _export_dxf_lf(sketch: bd.Sketch, out_path: Path) -> None:
    """Export a 2D build123d Sketch as a 1:1 mm ASCII DXF with strict LF line endings."""
    exporter = bd.ExportDXF(unit=bd.Unit.MM)
    exporter.add_shape(sketch)
    buf = io.BytesIO()
    exporter.write(buf)
    out_path.write_bytes(buf.getvalue().replace(b"\r\n", b"\n"))


def _copy_files_to_dir(src_items: list[tuple[Path, int]], dest_dir: Path) -> None:
    """Create dest_dir cleanly and copy src_files into it with _QTY{N} baked into filenames."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    for src, qty in src_items:
        shutil.copy2(src, dest_dir / f"{src.stem}_QTY{qty}{src.suffix}")


def export_metal_upgrade_files(folder6_dir: Path, step_dir: Path) -> None:
    """Export optional 5.0 mm metal 2D .dxf + matching single-solid 3D .step files and order notes."""
    _ = step_dir  # Metal STEPs are extruded directly from sketches so --metal-only is self-contained.
    folder6_dir.mkdir(parents=True, exist_ok=True)

    metal_specs = [
        ("cam_soft_center_5mm_QTY4", gimbal.cam_profile_sketch(soft_center=True)),
        ("cam_linear_nocenter_5mm_QTY4", gimbal.cam_profile_sketch(soft_center=False)),
        ("cam_arm_5mm_QTY4", gimbal.cam_arm_metal_sketch()),
    ]
    for stem, sketch in metal_specs:
        dxf_path = folder6_dir / f"{stem}.dxf"
        step_path = folder6_dir / f"{stem}.step"
        _export_dxf_lf(sketch, dxf_path)

        solid_part = bd.extrude(sketch, amount=5.0)
        n_solids = len(solid_part.solids())
        if n_solids != 1:
            raise RuntimeError(
                f"{stem}.step produced {n_solids} solids (expected 1 monolithic solid)"
            )
        bd.export_step(solid_part, str(step_path))
        print(f"[METAL] {stem}.dxf + .step -> {folder6_dir.name}/ (solids={n_solids})")

    metal_notes = "\n".join([
        "OPTIONAL METAL CNC / LASER-CUT UPGRADE GUIDE (5.0 mm Plate DXF + STEP Files)",
        "============================================================================",
        "",
        "1. 100% Optional Future Upgrade:",
        "   You do NOT need to order these metal parts to build or enjoy the cockpit.",
        "   The 3201PA-F SLS Nylon cams and arms in Folder 1 already ride",
        "   smoothly on hardened steel 625-2RS rolling ball bearings.",
        "",
        "2. How to Order (JLCCNC / SendCutSend / LaserBoost):",
        "   - JLCCNC (3D + 2D CNC Machining):",
        "       Each .dxf now has an exact matching 5.0 mm single-solid .step file.",
        "       Drag BOTH the .step and .dxf together for each part when ordering CNC",
        "       on JLCCNC (e.g., cam_soft_center_5mm_QTY4.step + .dxf).",
        "   - 2D Laser-Cut Shops (SendCutSend / LaserBoost):",
        "       Upload only the .dxf files (1:1 millimeter DXF units, 5.0 mm plate).",
        "   - Material:  304 or 316 Stainless Steel (heaviest feel) OR 6061-T6 Aluminum",
        "   - Thickness: 5.0 mm plate",
        "   - Quantity:  4 of each part per complete dual-stick cockpit set",
        "                (2 axes per gimbal x 2 joysticks = 4 per part; baked into _QTY4)",
        "   - Magnetic Safety: All metal cam/arm parts sit at least 42.88 mm away from",
        "                every MT6701 magnet, easily clearing the 15.0 mm keepout zone.",
        "",
        "3. File-by-File Fitment Notes:",
        "   - cam_soft_center_5mm_QTY4 (.step + .dxf):",
        "       Direct drop-in replacement for the printed cam_soft_center_QTY4 part.",
        "       Uses the exact same outer track profile and keyed 18.45 mm D-bore.",
        "   - cam_linear_nocenter_5mm_QTY4 (.step + .dxf):",
        "       Direct drop-in replacement for the printed cam_linear_nocenter_QTY4 part.",
        "   - cam_arm_5mm_QTY4 (.step + .dxf):",
        "       Flat 5.0 mm plate with zero raised plastic boss. At the spring anchor",
        "       hole (X = 46.0 mm), the metal version uses a 4.4 mm through-hole for a",
        "       standard M4 bolt + M4 nyloc nut (no brass heat-set insert needed in metal).",
        "       IMPORTANT: Place 1x standard M5 x 1.0 mm flat washer between the",
        "       metal cam arm and the 625-2RS follower bearing to replace the 1.0 mm",
        "       raised spacer boss on the 3D-printed cam_arm_QTY4.",
        "",
    ])
    (folder6_dir / "METAL_ORDER_NOTES.txt").write_text(metal_notes, encoding="utf-8", newline="\n")


def build_all() -> None:
    cad_root = Path(__file__).resolve().parent
    step_dir = cad_root / "step"
    stl_dir = cad_root / "stl"

    # Remove legacy cad/jlcpcb_sls/ layout cleanly
    legacy_sls_root = cad_root / "jlcpcb_sls"
    if legacy_sls_root.exists():
        shutil.rmtree(legacy_sls_root)

    # Clean cad/ORDER_AND_PRINT/ in place so zero old files/folders linger (SMB-safe: avoids delete+mkdir race)
    order_root = cad_root / "ORDER_AND_PRINT"
    folder1_dir = order_root / "1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES"
    folder2_dir = order_root / "2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES"
    folder3_dir = order_root / "3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF"
    folder3_grips_dir = folder3_dir / "Grips_ASA_or_PETG-CF_4_Files"
    folder3_b1_dir = folder3_dir / "Housings_and_Console_Batch_1_of_2"
    folder3_b2_dir = folder3_dir / "Housings_and_Console_Batch_2_of_2"
    folder4_dir = order_root / "4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS"
    folder5_dir = order_root / "5_PRINT_AT_HOME_FIRST_FIT_TESTS"
    folder6_dir = order_root / "6_OPTIONAL_METAL_LASER_CUT_5MM_DXF"

    expected_order_dirs = {
        folder1_dir,
        folder2_dir,
        folder3_dir,
        folder3_grips_dir,
        folder3_b1_dir,
        folder3_b2_dir,
        folder4_dir,
        folder5_dir,
        folder6_dir,
    }

    if order_root.exists():
        for stale_file in list(order_root.rglob("*")):
            if stale_file.is_file():
                stale_file.unlink()
        for stale_dir in sorted(
            (p for p in order_root.rglob("*") if p.is_dir()),
            key=lambda p: len(p.parts),
            reverse=True,
        ):
            if stale_dir not in expected_order_dirs:
                stale_dir.rmdir()

    for d in (
        step_dir,
        stl_dir,
        order_root,
        folder1_dir,
        folder2_dir,
        folder3_grips_dir,
        folder3_b1_dir,
        folder3_b2_dir,
        folder4_dir,
        folder5_dir,
        folder6_dir,
    ):
        d.mkdir(parents=True, exist_ok=True)

    # Remove deprecated or stale artifacts across step/ and stl/
    valid_names = {spec.name for spec in PART_CATALOG}
    for old_dir in (step_dir, stl_dir):
        for stale in old_dir.iterdir():
            if stale.is_file() and stale.stem not in valid_names:
                stale.unlink()

    # Remove any legacy .zip archives anywhere under cad/ (JLCPCB 3D Printing rejects .zip)
    for stale_zip in cad_root.rglob("*.zip"):
        stale_zip.unlink()

    rows: list[tuple[PartSpec, float, tuple[float, float, float]]] = []
    sls_core_steps: list[tuple[Path, int]] = []
    sla_knob_steps: list[tuple[Path, int]] = []
    home_grip_steps: list[tuple[Path, int]] = []
    home_enc_steps: list[tuple[Path, int]] = []
    t_start = time.time()

    for spec in PART_CATALOG:
        t0 = time.time()
        part = spec.builder()

        n_solids = len(part.solids())
        if n_solids != 1:
            raise RuntimeError(
                f"{spec.name} produced {n_solids} solids (expected 1 monolithic solid; "
                f"JLCPCB rejects multi-solid STEP files as 'Assembly detected')"
            )

        step_path = step_dir / f"{spec.name}.step"
        stl_path = stl_dir / f"{spec.name}.stl"
        bd.export_step(part, str(step_path))
        bd.export_stl(part, str(stl_path), tolerance=0.002, angular_tolerance=0.1)

        if spec.tier == "sls_core":
            sls_core_steps.append((step_path, spec.qty))
        elif spec.tier == "sla_knobs":
            sla_knob_steps.append((step_path, spec.qty))
        elif spec.tier == "home_grips":
            home_grip_steps.append((step_path, spec.qty))
        elif spec.tier == "home_enclosures":
            home_enc_steps.append((step_path, spec.qty))
        elif spec.tier == "tpu_pads":
            shutil.copy2(stl_path, folder4_dir / f"{stl_path.stem}_QTY{spec.qty}{stl_path.suffix}")
        elif spec.tier == "fdm_test":
            shutil.copy2(stl_path, folder5_dir / f"{stl_path.stem}_QTY{spec.qty}{stl_path.suffix}")
        else:
            raise RuntimeError(f"Unknown tier {spec.tier!r} on {spec.name}")

        mesh = trimesh.load(str(stl_path))
        vol_cm3 = float(mesh.volume) / 1000.0
        ext = tuple(float(v) for v in mesh.extents)
        rows.append((spec, vol_cm3, ext))

        print(
            f"[BUILD] {spec.name:26s} tier={spec.tier:15s} solids={n_solids} "
            f"wt={mesh.is_watertight} vol={vol_cm3:7.2f} cm3 "
            f"bbox={ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f} mm ({time.time() - t0:.1f}s)"
        )

    sls_core_steps.sort(key=lambda item: item[0].name)
    sla_knob_steps.sort(key=lambda item: item[0].name)
    home_grip_steps.sort(key=lambda item: item[0].name)
    home_enc_steps.sort(key=lambda item: item[0].name)

    assert len(sls_core_steps) == 10, f"Expected 10 SLS core STEPs, got {len(sls_core_steps)}"
    assert len(sla_knob_steps) == 4, f"Expected 4 SLA knob STEPs, got {len(sla_knob_steps)}"
    assert len(home_grip_steps) == 4, f"Expected 4 home grip STEPs, got {len(home_grip_steps)}"
    assert len(home_enc_steps) == 18, f"Expected 18 home enclosure STEPs, got {len(home_enc_steps)}"

    _copy_files_to_dir(sls_core_steps, folder1_dir)
    _copy_files_to_dir(sla_knob_steps, folder2_dir)
    _copy_files_to_dir(home_grip_steps, folder3_grips_dir)
    _copy_files_to_dir(home_enc_steps[:MAX_JLCPCB_FILES_PER_BATCH], folder3_b1_dir)
    _copy_files_to_dir(home_enc_steps[MAX_JLCPCB_FILES_PER_BATCH:], folder3_b2_dir)

    # Export optional 5.0 mm metal 2D .DXF + matching 3D .STEP files & plain-English notes
    export_metal_upgrade_files(folder6_dir, step_dir)

    tpu_notes = "\n".join([
        "OPTIONAL 75A-85A TPU ERGONOMIC COMFORT PADS (PRINT & INSTALL GUIDE)",
        "====================================================================",
        "",
        "1. What These 4 Pads Do:",
        "   Each Engcon grip (Left and Right) has two 1.5 mm deep recessed pockets",
        "   with matching seam-clamp pockets and 3.2 mm pull-through retention holes:",
        "   - grip_tpu_palm_pad_left / _right:   Back palm swell (Z = 32..92 mm, 4x seam tabs + 3x mushroom nipples)",
        "   - grip_tpu_finger_pad_left / _right: Front middle/ring finger wrap (Z = 54..83 mm, 2x seam tabs + 2x mushroom nipples)",
        "   Each 1.9 mm thick soft pad sits +0.4 mm proud of the rigid ASA/PETG-CF grip shell",
        "   for a plush, non-slip industrial grip with zero glue required.",
        "",
        "2. Recommended TPU Print Settings (75A-85A Soft Shore Hardness):",
        "   - Filament:   75A-85A TPU (e.g., Recreus Filaflex 70A/82A or 85A TPU; 95A also fits firmly).",
        "   - Orientation: Orient each pad with the HIDDEN INSIDE FACE DOWN (nipples/tabs toward",
        "                 the build plate) and the curved palm/finger outer face UP so the skin-contact",
        "                 surface stays ultra-smooth with zero support scars.",
        "   - Supports:   Use organic/tree supports on the underside or a dissimilar/breakaway",
        "                 support interface on multi-tool/U1 printers (e.g., PETG/PLA interface",
        "                 for clean peel-off under the curved inner pocket).",
        "   - Perimeters / Infill: 2-3 walls, 20-30% gyroid infill (keeps pads soft and compliant),",
        "                 slow print speed (20-30 mm/s), zero retraction or <= 0.6 mm direct-drive.",
        "",
        "3. Alternatives (No Soft TPU on Hand?):",
        "   - Print the same 4 files as contrasting rigid ASA or PETG accent inserts",
        "     (use 98% X/Y scale or light sanding on tabs if printing in rigid plastic).",
        "   - Or skip the pads and enable 0.15 mm fuzzy skin on the rigid grip shell",
        "     (mask out the recessed pockets, seam faces, and screw/roller bores).",
        "",
        "4. Glue-Free Snap & Clamp Installation (Do Before Bolting Grip Halves Shut):",
        "   Step 1: Seat each pad into its matching 1.5 mm deep grip pocket from the outside.",
        "   Step 2: Pull or pop the beveled 4.4 mm mushroom retention nipples cleanly through",
        "           the 3.2 mm shell holes from the outside (a blunt toothpick or tweezers",
        "           inside the hollow cavity helps seat each nose cone until it pops flush).",
        "   Step 3: Tuck the 1.0 mm thick side retention tabs into the 1.1 mm parting-seam",
        "           pockets on each grip half.",
        "   Step 4: Bolt grip_*_front and grip_*_back together with the 4x M3 clamshell",
        "           screws — the parting seam mechanically clamps every tab with zero glue.",
        "",
    ])
    (folder4_dir / "TPU_PRINT_AND_INSTALL_NOTES.txt").write_text(tpu_notes, encoding="utf-8", newline="\n")

    # Generate 0_START_HERE_ORDER_GUIDE.md
    f1_vol = sum(vol * spec.qty for spec, vol, _ in rows if spec.tier == "sls_core")
    f2_vol = sum(vol * spec.qty for spec, vol, _ in rows if spec.tier == "sla_knobs")
    f3_grips_vol = sum(vol * spec.qty for spec, vol, _ in rows if spec.tier == "home_grips")
    f3_enc_vol = sum(vol * spec.qty for spec, vol, _ in rows if spec.tier == "home_enclosures")
    f4_tpu_vol = sum(vol * spec.qty for spec, vol, _ in rows if spec.tier == "tpu_pads")
    f5_test_vol = sum(vol * spec.qty for spec, vol, _ in rows if spec.tier == "fdm_test")
    total_parts = len(rows)

    lines = [
        "# Start Here: Process & Material Ordering Guide (`heavy-sim-cockpit` v1.0)",
        "",
        "Every CAD file is sorted strictly by **print process & material** into the 6 numbered folders below so there is zero mix-up between JLCPCB SLS Nylon, optional SLA Resin, home rigid ASA/PETG-CF, home soft 75A TPU, fit tests, and metal DXFs.",
        "",
        "**Every file in `cad/ORDER_AND_PRINT/` ends with `_QTY<N>` showing the exact quantity to print/order for 1 complete cockpit set (double each number if ordering 2 sets).**",
        "",
        "## What Each Folder Is For (6 Material-Grouped Folders)",
        "",
        "1. **`1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/` (10 `.step` files):** High-load gimbal yokes, frames, removable magnet shaft stubs, keyed cam couplers, cams, cam arms, thumb roller drums, triggers, and lever arms — order in **1 single drag-and-drop JLCPCB upload** (`3201PA-F Nylon`, `Grayish Black`).",
        "2. **`2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/` (4 `.step` files):** Optional silky-smooth zero-load knobs and button caps (`thumb_button_cap_QTY6.step`, `console_lever_knob_QTY2.step`, `console_cat_dial_knob_QTY1.step`, `console_ignition_wing_knob_QTY1.step`) — order in JLCPCB **SLA Resin** (`Imagine Black` / `9000R`, selecting `Surface Finish: No` for `thumb_button_cap` since `< 1 cm3`), or print at home at `0.12 mm` layer height.",
        "3. **`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/` (22 `.step` files in 3 subfolders):** Print all 4 `158 mm` Engcon split grip shells (`Grips_ASA_or_PETG-CF_4_Files/`, 4 `.step`) and all 18 housings, covers, faceplates, plugs, holsters, and optional DevKitC-1 cradle (`Housings_and_Console_Batch_1_of_2/` 10 `.step` + `Batch_2_of_2/` 8 `.step`) at home in Matte ASA, PETG-CF, or PETG (`>= 5` perimeters). Note: `console_devkit_cradle_QTY1.step` (Folder 3) is optional for 2-rig / prototype `ESP32-S3-DevKitC-1` dashboard builds—it bolts directly onto `console_housing`'s `62.0 x 42.0 mm` M3 standoffs and secures the DevKitC-1 zip-tie mounted through its `4x 5.0 x 2.4 mm` slots (zero snap clips — fits all official & clone DevKitC-1 lengths).",
        "4. **`4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/` (4 `.stl` files + `TPU_PRINT_AND_INSTALL_NOTES.txt`):** Optional home-printed `75A–85A` TPU contoured palm-swell and finger-wrap comfort pads (`1.9 mm` thick, `+0.4 mm` proud) with glue-free mushroom nipples and seam-clamped tabs.",
        "5. **`5_PRINT_AT_HOME_FIRST_FIT_TESTS/` (2 `.stl` files):** Two fast home FDM test prints (`tolerance_test_block_QTY1.stl` and `grip_fit_test_left_QTY1.stl`) to check bearing bores and `158 mm` grip ergonomics before ordering SLS parts.",
        "6. **`6_OPTIONAL_METAL_LASER_CUT_5MM_DXF/` (3 `.dxf` + 3 matching `.step` files + `METAL_ORDER_NOTES.txt`):** 100% optional `5.0 mm` CNC or laser-cut Stainless Steel or 6061 Aluminum cam and cam-arm upgrade files (`*_5mm_QTY4.dxf` + `*_5mm_QTY4.step`) for future tuning.",
        "",
        "## Exact JLCPCB 3D Printing Settings for Folder 1 (`1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/`)",
        "",
        "- **Upload Method:** **1 single drag-and-drop upload (`10` files = JLCPCB's exact 10-file maximum per upload, zero batch splitting needed and never `.zip`)** — every `.step` file is verified as a single monolithic solid so JLCPCB never flags `\"Assembly detected\"`.",
        "- **3D Technology:** `SLS(Nylon)` -> `3201PA-F Nylon` -> `Grayish Black`",
        "- **Thread:** `No`",
        "- **Package Box:** `With JLC3DP Logo`",
        "- **Product Desc (Customs):** `Plastic Enclosure -HS Code 392690`",
        "- Set each part's quantity using its `_QTY<N>` filename suffix (doubled if ordering 2 sets) — also shown in the checklist table below.",
        "",
        "### Why These Processes Were Selected (Cost & Mechanical Trade-Offs)",
        "",
        "- **Live JLCPCB Pricing Reference (Folders 1 + 2):** Ordering **Folder 1 (`3201PA-F SLS Nylon`) + Folder 2 (`Imagine Black SLA`)** together runs **`~C$126.46/set`** (`thumb_button_cap` is `< 1 cm3`, so select **`Surface Finish: No`** on JLCPCB SLA checkout for that part).",
        "- **Home FDM `PA-CF` / `PETG-CF` / `ASA` Alternative for Folders 1 & 2 (Saves `~C$220` on 2 Sets):** All 10 Folder 1 mechanical parts and 4 Folder 2 knobs can alternatively be printed at home in **`PA-CF`, `PETG-CF`, or `ASA`** (saving `~C$220` across 2 sets). Print `cam_soft_center`, `cam_linear_nocenter`, and `cam_arm` **flat on the build plate** with **`100%` infill and `5` perimeters** for maximum layer-shear strength.",
        "- **Why `3201PA-F SLS Nylon` instead of `MJF` or `BJ Metal` / `WJP Resin`:** `MJF` costs roughly `+48%` more for near-identical mechanical strength on these small gimbal parts, while `BJ Metal` and `WJP Resin` add heavy cost with zero functional benefit here.",
        "- **Why `SLA Resin` (`Imagine Black` / `9000R`) is strictly limited to Folder 2:** SLA resin looks and feels silky-smooth on low-load operator knobs and button caps (`thumb_button_cap_QTY6.step`, `console_lever_knob_QTY2.step`, `console_cat_dial_knob_QTY1.step`, `console_ignition_wing_knob_QTY1.step`), but is brittle under spring creep or brass heat-set inserts — never print gimbals, cams, or brass-insert housings in SLA resin.",
        "- **Why printing the 4 grip shells at home (`Grips_ASA_or_PETG-CF_4_Files/`) makes sense:** Moving the 4 `158 mm` grip shells from SLS Nylon to home **Matte ASA or PETG-CF** saves roughly `~C$85/set` vs. SLS, and pairs directly with Folder 4 **`75A TPU` comfort pads** (especially clean on multi-tool / U1 printers using a breakaway PETG/PLA support interface under the curved inner pad pocket).",
        "",
        "> **Day-1 Wired-Only Tip:** Running both joysticks wired over USB-C at first? Skip printing `battery_holster_21700_QTY2.step`, `battery_holster_lid_QTY2.step`, `battery_mount_4040_clip_QTY2.step`, and `usb_dongle_case_*_QTY1.step`. Snap `gimbal_wireless_port_plug_QTY2.step` (`Qty 2`, 1 per joystick) into the rear `9.0 x 7.0 mm` pass-through slot of each joystick base to seal the case cleanly until you add batteries later — then pop the plug out with a fingernail or small flat screwdriver and pass the pre-crimped `JST-PH` battery cable straight through without de-pinning. (And if building a 2-rig / prototype DevKitC-1 dashboard, also print optional `console_devkit_cradle_QTY1.step` from Folder 3.)",
        "",
        f"## Complete {total_parts}-Part Checklist & Quantities (Per 1 Cockpit Set)",
        "",
        "| Part | Folder / Process | Qty | Recommended Material | Unit Vol (cm3) | Total Vol (cm3) | Bounding Box (L x W x H mm) |",
        "| :--- | :--- | :---: | :--- | :---: | :---: | :--- |",
    ]
    tier_label = {
        "sls_core": "Folder 1 (JLCPCB SLS Core)",
        "sla_knobs": "Folder 2 (Opt. SLA / Home Knobs)",
        "home_grips": "Folder 3 (Home Grips ASA/PETG-CF)",
        "home_enclosures": "Folder 3 (Home Enclosures PETG/ASA)",
        "tpu_pads": "Folder 4 (Home 75A TPU Pads)",
        "fdm_test": "Folder 5 (Home Fit Tests)",
    }
    for spec, vol, ext in rows:
        tot = vol * spec.qty
        lines.append(
            f"| `{spec.name}` | {tier_label[spec.tier]} | {spec.qty} | {spec.material} | "
            f"{vol:.2f} | {tot:.2f} | {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} |"
        )

    lines.extend([
        "",
        "## Volume Breakdown by Material Folder (Per 1 Cockpit Set)",
        "",
        f"- **Folder 1 SLS Core (`1_JLCPCB_SLS_NYLON_3201PA-F_REQUIRED_10_FILES/`):** `{f1_vol:.2f} cm3`",
        f"- **Folder 2 Smooth Knobs (`2_JLCPCB_SLA_RESIN_OR_HOME_SMOOTH_KNOBS_4_FILES/`):** `{f2_vol:.2f} cm3`",
        f"- **Folder 3 Home Grips (`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/Grips_ASA_or_PETG-CF_4_Files/`):** `{f3_grips_vol:.2f} cm3`",
        f"- **Folder 3 Home Enclosures (`3_PRINT_AT_HOME_RIGID_ASA_OR_PETG-CF/Housings_and_Console_Batch_1..2/`):** `{f3_enc_vol:.2f} cm3`",
        f"- **Folder 3 Rigid Total (Grips + Enclosures):** `{f3_grips_vol + f3_enc_vol:.2f} cm3`",
        f"- **Folder 4 75A TPU Pads (`4_PRINT_AT_HOME_SOFT_75A_TPU_COMFORT_PADS/`):** `{f4_tpu_vol:.2f} cm3`",
        f"- **Folder 5 Fit Tests (`5_PRINT_AT_HOME_FIRST_FIT_TESTS/`):** `{f5_test_vol:.2f} cm3`",
        "",
    ])

    order_md = order_root / "0_START_HERE_ORDER_GUIDE.md"
    order_md.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"\n[DONE] Built {total_parts} single-solid parts + 3 metal DXF/STEP pairs in {time.time() - t_start:.1f}s")
    print(
        f"       Folder 1 SLS Core={f1_vol:.2f} cm3 | Folder 2 Knobs={f2_vol:.2f} cm3 | "
        f"Folder 3 Grips={f3_grips_vol:.2f} cm3 | Folder 3 Enclosures={f3_enc_vol:.2f} cm3 | "
        f"Folder 4 TPU={f4_tpu_vol:.2f} cm3 | Folder 5 Tests={f5_test_vol:.2f} cm3"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build heavy-sim-cockpit CAD outputs.")
    parser.add_argument(
        "--metal-only",
        action="store_true",
        help="Export only Folder 6 optional 5.0 mm metal DXF + STEP files and notes.",
    )
    args = parser.parse_args()
    if args.metal_only:
        cad_root = Path(__file__).resolve().parent
        export_metal_upgrade_files(
            cad_root / "ORDER_AND_PRINT" / "6_OPTIONAL_METAL_LASER_CUT_5MM_DXF",
            cad_root / "step",
        )
    else:
        build_all()


if __name__ == "__main__":
    main()
