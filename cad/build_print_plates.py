"""Build verified multi-plate .3mf print projects for Bambu Lab H3C and Snapmaker U1.

Reads STL meshes from ``cad/stl/*.stl`` using platform-agnostic relative paths,
orients every part mathematically for flat bed contact / lowest CoG / minimal
overhang (or 45 deg diagonal layer shear on ``gimbal_inner_yoke``), packs every
plate with >= 8.0 mm clearance and >= 10.0 mm bed margin (3.0 mm X margin for
the 324 mm console housing), asserts zero overlaps and Z_min == 0.0, and writes:

  - ``cad/PRINT_PLATES/H3C_HeavySim_Cockpit_1Set.3mf``
  - ``cad/PRINT_PLATES/U1_HeavySim_TPU_and_Grips_1Set.3mf``
"""

from __future__ import annotations

import json
import pathlib
import uuid
import zipfile
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

import numpy as np
import trimesh

CAD_DIR = pathlib.Path(__file__).resolve().parent
STL_DIR = CAD_DIR / "stl"
OUT_DIR = CAD_DIR / "PRINT_PLATES"

MIN_PART_GAP_MM = 8.0
PACK_GAP_MM = 12.0
DEFAULT_BED_MARGIN_MM = 10.0


@dataclass(frozen=True)
class PartSpec:
    """Print specification for one STL part type on a plate."""

    stl_name: str
    qty: int = 1
    rx_deg: float = 0.0
    ry_deg: float = 0.0
    rz_deg: float = 0.0
    extruder: int = 1
    overrides: dict[str, str] = field(default_factory=dict)
    allow_z_rot90: bool = True
    fixed_center: tuple[float, float] | None = None
    min_bed_margin_mm: float = DEFAULT_BED_MARGIN_MM


@dataclass(frozen=True)
class PlateSpec:
    """One build plate containing one or more PartSpec entries."""

    name: str
    parts: tuple[PartSpec, ...]


@dataclass(frozen=True)
class PrinterSpec:
    """Machine bed dimensions, grid layout, and preset config."""

    key: str
    filename: str
    title: str
    application: str
    bed_origin: tuple[float, float]
    bed_size: tuple[float, float]
    max_z: float
    plate_spacing: tuple[float, float]
    grid_cols: int
    filament_count: int
    include_filament_sequence: bool
    project_settings: dict[str, object]


@dataclass
class PreparedMesh:
    """Centered mesh oriented for printing with Z centered around 0."""

    key: tuple[str, float, float, float]
    mesh: trimesh.Trimesh
    extents: np.ndarray
    z_half: float
    face_count: int


@dataclass
class PlacedItem:
    """A single placed instance on a build plate."""

    part: PartSpec
    instance_idx: int
    mesh_key: tuple[str, float, float, float]
    rz_pack_deg: float
    cx: float
    cy: float
    cz: float
    ext_x: float
    ext_y: float
    ext_z: float
    z_min_world: float


H3C_PROJECT_SETTINGS: dict[str, object] = {
    "accel_to_decel_enable": "0",
    "accel_to_decel_factor": "50%",
    "activate_air_filtration": ["1", "1", "0"],
    "additional_cooling_fan_speed": ["0", "0", "10"],
    "additional_fan_full_speed_layer": ["0", "0", "0"],
    "alternate_extra_wall": "0",
    "ams_filament_load_time_ams": "0",
    "ams_filament_load_time_ams_lite": "0",
    "ams_filament_load_time_n3f_s": "0",
    "ams_filament_unload_time_ams": "0",
    "ams_filament_unload_time_ams_lite": "0",
    "ams_filament_unload_time_n3f_s": "0",
    "ams_nozzle_idx": ["0"],
    "apply_scarf_seam_on_circles": "1",
    "aux_fan_independent_control": "1",
    "aux_fan_standard_side": "right",
    "auxiliary_fan": "1",
    "avoid_crossing_wall_includes_support": "0",
    "bed_custom_model": "",
    "bed_custom_texture": "",
    "bed_exclude_area": [],
    "bed_heat_soak_area": [],
    "bed_temperature_formula": "by_highest_temp",
    "before_layer_change_gcode": "",
    "best_object_pos": "0.5x0.5",
    "bottom_color_penetration_layers": "3",
    "bottom_shell_layers": "5",
    "bottom_shell_thickness": "0",
    "bottom_surface_density": "100",
    "bottom_surface_pattern": "monotonic",
    "bridge_angle": "0",
    "bridge_flow": "1",
    "bridge_no_support": "0",
    "bridge_speed": ["50", "50", "50"],
    "brim_object_gap": "0.1",
    "brim_type": "outer_only",
    "brim_width": "5",
    "chamber_temperatures": ["60", "60", "0"],
    "change_filament_gcode": "M620 S[next_extruder]A\nM204 S9000\nG1 Z{max_layer_z + 3.0} F1200\n\nG1 X70 F21000\nG1 Y245\nG1 Y265 F3000\nM400\nM106 P1 S0\nM106 P2 S0\n{if old_filament_temp > 142 && next_extruder < 255}\nM104 S[old_filament_temp]\n{endif}\nG1 X90 F3000\nG1 Y255 F4000\nG1 X100 F5000\nG1 X120 F15000\n\nG1 X20 Y50 F21000\nG1 Y-3\n{if toolchange_count == 2}\n; get travel path for change filament\nM620.1 X[travel_point_1_x] Y[travel_point_1_y] F21000 P0\nM620.1 X[travel_point_2_x] Y[travel_point_2_y] F21000 P1\nM620.1 X[travel_point_3_x] Y[travel_point_3_y] F21000 P2\n{endif}\nM620.1 E F[old_filament_e_feedrate] T{nozzle_temperature_range_high[previous_extruder]}\nT[next_extruder]\nM620.1 E F[new_filament_e_feedrate] T{nozzle_temperature_range_high[next_extruder]}\n\n{if next_extruder < 255}\nM400\n\nG92 E0\n{if flush_length_1 > 1}\n; FLUSH_START\n; always use highest temperature to flush\nM400\nM109 S[nozzle_temperature_range_high]\n{if flush_length_1 > 23.7}\nG1 E23.7 F{old_filament_e_feedrate} ; do not need pulsatile flushing for start part\nG1 E{(flush_length_1 - 23.7) * 0.02} F50\nG1 E{(flush_length_1 - 23.7) * 0.23} F{old_filament_e_feedrate}\nG1 E{(flush_length_1 - 23.7) * 0.02} F50\nG1 E{(flush_length_1 - 23.7) * 0.23} F{new_filament_e_feedrate}\nG1 E{(flush_length_1 - 23.7) * 0.02} F50\nG1 E{(flush_length_1 - 23.7) * 0.23} F{new_filament_e_feedrate}\nG1 E{(flush_length_1 - 23.7) * 0.02} F50\nG1 E{(flush_length_1 - 23.7) * 0.23} F{new_filament_e_feedrate}\n{else}\nG1 E{flush_length_1} F{old_filament_e_feedrate}\n{endif}\n; FLUSH_END\nG1 E-[old_retract_length_toolchange] F1800\nG1 E[old_retract_length_toolchange] F300\n{endif}\n\n{if flush_length_2 > 1}\n; FLUSH_START\nG1 E{flush_length_2 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_2 * 0.02} F50\nG1 E{flush_length_2 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_2 * 0.02} F50\nG1 E{flush_length_2 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_2 * 0.02} F50\nG1 E{flush_length_2 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_2 * 0.02} F50\nG1 E{flush_length_2 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_2 * 0.02} F50\n; FLUSH_END\nG1 E-[new_retract_length_toolchange] F1800\nG1 E[new_retract_length_toolchange] F300\n{endif}\n\n{if flush_length_3 > 1}\n; FLUSH_START\nG1 E{flush_length_3 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_3 * 0.02} F50\nG1 E{flush_length_3 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_3 * 0.02} F50\nG1 E{flush_length_3 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_3 * 0.02} F50\nG1 E{flush_length_3 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_3 * 0.02} F50\nG1 E{flush_length_3 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_3 * 0.02} F50\n; FLUSH_END\nG1 E-[new_retract_length_toolchange] F1800\nG1 E[new_retract_length_toolchange] F300\n{endif}\n\n{if flush_length_4 > 1}\n; FLUSH_START\nG1 E{flush_length_4 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_4 * 0.02} F50\nG1 E{flush_length_4 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_4 * 0.02} F50\nG1 E{flush_length_4 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_4 * 0.02} F50\nG1 E{flush_length_4 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_4 * 0.02} F50\nG1 E{flush_length_4 * 0.18} F{new_filament_e_feedrate}\nG1 E{flush_length_4 * 0.02} F50\n; FLUSH_END\n{endif}\n; FLUSH_START\nM400\nM109 S[new_filament_temp]\nG1 E2 F{new_filament_e_feedrate} ;Compensate for filament spillage during waiting temperature\n; FLUSH_END\nM400\nG92 E0\nG1 E-[new_retract_length_toolchange] F1800\nM106 P1 S255\nM400 S3\nG1 X80 F15000\nG1 X60 F15000\nG1 X80 F15000\nG1 X60 F15000; shake to put down garbage\n\nG1 X70 F5000\nG1 X90 F3000\nG1 Y255 F4000\nG1 X100 F5000\nG1 Y265 F5000\nG1 X70 F10000\nG1 X100 F5000\nG1 X70 F10000\nG1 X100 F5000\nG1 X165 F15000; wipe and shake\nG1 Y256 ; move Y to aside, prevent collision\nM400\nG1 Z{max_layer_z + 3.0} F3000\n{if layer_z <= (initial_layer_print_height + 0.001)}\nM204 S[initial_layer_acceleration]\n{else}\nM204 S[default_acceleration]\n{endif}\n{else}\nG1 X[x_after_toolchange] Y[y_after_toolchange] Z[z_after_toolchange] F12000\n{endif}\nM621 S[next_extruder]A",
    "circle_compensation_manual_offset": "0",
    "circle_compensation_speed": ["200", "200", "200"],
    "close_additional_fan_first_x_layers": ["3", "3", "3"],
    "close_fan_the_first_x_layers": ["3", "3", "3"],
    "close_optional_fan_first_x_layers": ["1", "1", "1"],
    "complete_print_exhaust_fan_speed": ["70", "70", "70"],
    "conformal_hub_radius": "0",
    "conformal_infill": "0",
    "conformal_link_flip_layers": "0",
    "conformal_link_keep_layers": "1",
    "conformal_pole": "layer",
    "conformal_ray_count": "0",
    "conformal_stagger": "none",
    "cool_plate_temp": ["0", "0", "0"],
    "cool_plate_temp_initial_layer": ["0", "0", "0"],
    "cooling_filter_enabled": "0",
    "cooling_perimeter_transition_distance": ["10", "10", "10"],
    "cooling_slowdown_logic": ["uniform_cooling", "uniform_cooling", "uniform_cooling"],
    "counter_coef_1": ["0", "0", "0"],
    "counter_coef_2": ["0.008", "0.008", "0.008"],
    "counter_coef_3": ["-0.041", "-0.041", "-0.041"],
    "counter_limit_max": ["0.033", "0.033", "0.033"],
    "counter_limit_min": ["-0.035", "-0.035", "-0.035"],
    "counterbore_hole_bridging": "none",
    "curr_bed_type": "Textured PEI Plate",
    "default_acceleration": ["20000", "20000", "20000"],
    "default_ams_type": "-1",
    "default_filament_colour": ["", "", ""],
    "default_filament_profile": ["Bambu PLA Basic @BBL H3C"],
    "default_jerk": "0",
    "default_nozzle_volume_type": ["Standard", "Standard", "Standard"],
    "default_print_profile": "0.20mm Standard @BBL H3C",
    "default_wipe_tower_pos": "1x0",
    "deretraction_speed": ["30", "30", "30"],
    "detect_floating_vertical_shell": "1",
    "detect_narrow_internal_solid_infill": "1",
    "detect_overhang_wall": "1",
    "detect_thin_wall": "0",
    "diameter_limit": ["50", "50", "50"],
    "different_settings_to_system": ["wall_loops;top_shell_layers;bottom_shell_layers;sparse_infill_pattern;sparse_infill_density;brim_type;brim_width;reduce_crossing_wall", "", "", ""],
    "draft_shield": "disabled",
    "during_print_exhaust_fan_speed": ["70", "70", "70"],
    "elefant_foot_compensation": "0.15",
    "embedding_wall_into_infill": "0",
    "enable_arc_fitting": "0",
    "enable_circle_compensation": "0",
    "enable_filament_dynamic_map": "0",
    "enable_height_slowdown": ["0", "0", "0"],
    "enable_long_retraction_when_cut": "2",
    "enable_mixed_color_sublayer": "1",
    "enable_order_independent_overlap_carving": "0",
    "enable_overhang_bridge_fan": ["1", "1", "1"],
    "enable_overhang_speed": ["1", "1", "1"],
    "enable_pre_heating": "1",
    "enable_pressure_advance": ["0", "0", "0"],
    "enable_prime_tower": "1",
    "enable_support": "0",
    "enable_support_ironing": "0",
    "enable_tower_interface_features": "1",
    "enable_wrapping_detection": "0",
    "enforce_support_layers": "0",
    "eng_plate_temp": ["100", "90", "70"],
    "eng_plate_temp_initial_layer": ["100", "90", "70"],
    "ensure_vertical_shell_thickness": "enabled",
    "exclude_object": "1",
    "extruder_ams_count": ["1#0|4#0", "1#0|4#0"],
    "extruder_clearance_dist_to_rod": "56",
    "extruder_clearance_height_to_lid": "172",
    "extruder_clearance_height_to_rod": "26",
    "extruder_clearance_max_radius": "95",
    "extruder_colour": ["#018001"],
    "extruder_max_nozzle_count": ["9"],
    "extruder_nozzle_count": ["9"],
    "extruder_nozzle_diameter": ["0.4", "0.4", "0.4"],
    "extruder_nozzle_slot": ["0", "1", "2"],
    "extruder_nozzle_stats": ["Standard#8"],
    "extruder_nozzle_stats_new": ["Standard#7|TPU285#1"],
    "extruder_nozzle_volume_type": ["Standard", "Standard", "Standard"],
    "extruder_offset": ["0x0"],
    "extruder_printable_area": [],
    "extruder_printable_height": [],
    "extruder_type": ["Direct Drive"],
    "extruder_variant_list": ["Direct Drive Standard,Direct Drive High Flow,Direct Drive TPU285"],
    "fan_cooling_layer_time": ["35", "30", "30"],
    "fan_direction": "left",
    "fan_max_speed": ["25", "60", "40"],
    "fan_min_speed": ["10", "10", "5"],
    "farthest_point_timelapse": "1",
    "filament_adaptive_volumetric_speed": ["0", "0", "0", "0", "0", "0"],
    "filament_adhesiveness_category": ["200", "200", "300"],
    "filament_bridge_speed": ["25", "25", "25", "25", "25", "25"],
    "filament_change_length": ["0", "0", "0"],
    "filament_change_length_nc": ["0", "0", "0"],
    "filament_colour": ["#2B2D2FFF", "#E0A82EFF", "#4E5D6CFF"],
    "filament_colour_type": ["1", "1", "1"],
    "filament_cooling_before_tower": ["0", "0", "0", "0", "0", "0"],
    "filament_cost": ["33.99", "15.99", "31.99"],
    "filament_density": ["1.02", "1.04", "1.25"],
    "filament_deretraction_speed": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_dev_ams_drying_ams_limitations": ["1", "2", "3", "1", "0", "2", "3", "1", "0", "2", "3", "1"],
    "filament_dev_ams_drying_heat_distortion_temperature": ["45", "45", "70", "45", "45", "45", "60", "45", "45", "45", "60", "45"],
    "filament_dev_ams_drying_temperature": ["65", "75", "45", "45", "75", "65", "65", "45", "45", "45", "45", "45", "55", "55", "45", "45", "45", "45", "45", "45", "55", "55", "45", "45"],
    "filament_dev_ams_drying_time": ["12", "18", "12", "18", "18", "18", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12", "12"],
    "filament_dev_chamber_drying_bed_temperature": ["90.0", "90.0", "80"],
    "filament_dev_chamber_drying_time": ["12.0", "12.0", "12.0"],
    "filament_dev_drying_cooling_temperature": ["95", "75", "55"],
    "filament_dev_drying_softening_temperature": ["50", "50", "70", "50", "50", "50", "65", "50", "50", "50", "65", "50"],
    "filament_diameter": ["1.75", "1.75", "1.75"],
    "filament_diameter_map": ["0.4", "0.4", "0.4"],
    "filament_enable_overhang_speed": ["1", "1", "1", "1", "1", "1"],
    "filament_end_gcode": ["; filament end gcode \n", "; filament end gcode \n", "; filament end gcode \n"],
    "filament_extruder_compatibility": ["0", "0", "0"],
    "filament_extruder_variant": ["Direct Drive Standard", "Direct Drive High Flow", "Direct Drive Standard", "Direct Drive High Flow", "Direct Drive Standard", "Direct Drive High Flow"],
    "filament_flow_ratio": ["0.9", "0.9", "0.95", "0.95", "0.95", "0.95"],
    "filament_flush_temp": ["0", "0", "0", "0", "0", "0"],
    "filament_flush_temp_fast": ["0", "0", "0", "0", "0", "0"],
    "filament_flush_volumetric_speed": ["0", "0", "0", "0", "0", "0"],
    "filament_idle_travel_cooling_enabled": ["0", "0", "0"],
    "filament_ids": ["GFB51", "GFB00", "GFG50"],
    "filament_is_mixed": ["0"],
    "filament_is_support": ["0", "0", "0"],
    "filament_long_retractions_when_cut": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_map": ["1", "1", "1"],
    "filament_map_mode": "Auto For Flush",
    "filament_max_volumetric_speed": ["18", "18", "20", "35", "6", "6"],
    "filament_metal_stickiness": ["None", "None", "High"],
    "filament_minimal_purge_on_wipe_tower": ["15", "15", "15"],
    "filament_mixed_components": [""],
    "filament_mixed_gradient": ["0"],
    "filament_mixed_gradient_curve": [""],
    "filament_mixed_gradient_per_part": ["0"],
    "filament_mixed_gradient_range": [""],
    "filament_mixed_sublayer_ratios": [""],
    "filament_multi_colour": ["#FFFFFF", "#FFFFFF", "#FFFFFF"],
    "filament_notes": "",
    "filament_nozzle_map": ["0", "0", "0"],
    "filament_overhang_1_4_speed": ["0", "0", "0", "0", "0", "0"],
    "filament_overhang_2_4_speed": ["50", "50", "50", "50", "50", "50"],
    "filament_overhang_3_4_speed": ["30", "30", "30", "30", "30", "30"],
    "filament_overhang_4_4_speed": ["10", "10", "10", "10", "10", "10"],
    "filament_overhang_totally_speed": ["10", "10", "10", "10", "10", "10"],
    "filament_pre_cooling_temperature": ["0", "0", "0", "0", "0", "0"],
    "filament_pre_cooling_temperature_nc": ["0", "0", "0", "0", "0", "0"],
    "filament_pre_heating_enabled": ["1", "1", "1"],
    "filament_preheat_temperature_delta": ["10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10", "10"],
    "filament_prime_tower_speed_factor_curve": ["0.5,1", "0.5,1", "0.5,1"],
    "filament_prime_volume": ["17", "17", "17"],
    "filament_prime_volume_nc": ["60", "60", "60"],
    "filament_printable": ["3", "3", "3"],
    "filament_ramming_travel_time": ["0", "0", "0", "0", "0", "0"],
    "filament_ramming_travel_time_nc": ["0", "0", "0", "0", "0", "0"],
    "filament_ramming_volumetric_speed": ["-1", "-1", "-1", "-1", "-1", "-1"],
    "filament_ramming_volumetric_speed_nc": ["-1", "-1", "-1", "-1", "-1", "-1"],
    "filament_retract_before_wipe": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_retract_length_nc": ["14", "14", "14", "14", "14", "14"],
    "filament_retract_length_toolchange": ["nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_retract_restart_extra": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_retract_restart_extra_toolchange": ["nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_retract_when_changing_layer": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_retraction_distances_when_cut": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_retraction_length": ["nil", "nil", "0.4", "0.4", "nil", "nil"],
    "filament_retraction_minimum_travel": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_retraction_speed": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_scarf_gap": ["0%", "0%", "0%"],
    "filament_scarf_height": ["10%", "10%", "10%"],
    "filament_scarf_length": ["10", "10", "10"],
    "filament_scarf_seam_type": ["none", "none", "none"],
    "filament_self_index": ["1", "1", "2", "2", "3", "3"],
    "filament_settings_id": ["Bambu ASA-CF @BBL H3C", "Bambu ABS @BBL H3C", "Bambu PETG-CF @BBL H3C"],
    "filament_shrink": ["100%", "100%", "100%"],
    "filament_soluble": ["0", "0", "0"],
    "filament_start_gcode": ["; filament start gcode\n", "; filament start gcode\n", "; filament start gcode\n"],
    "filament_tower_interface_pre_extrusion_dist": ["10", "10", "10"],
    "filament_tower_interface_pre_extrusion_length": ["0", "0", "0"],
    "filament_tower_interface_print_temp": ["-1", "-1", "-1"],
    "filament_tower_interface_purge_volume": ["20", "20", "20"],
    "filament_tower_ironing_area": ["4", "4", "4"],
    "filament_type": ["ASA-CF", "ABS", "PETG-CF"],
    "filament_velocity_adaptation_factor": ["1", "1", "1"],
    "filament_vendor": ["Bambu Lab", "Bambu Lab", "Bambu Lab"],
    "filament_volume_map": ["0", "0", "0"],
    "filament_wipe": ["nil", "nil", "1", "1", "nil", "nil"],
    "filament_wipe_distance": ["nil", "nil", "1", "1", "nil", "nil"],
    "filament_z_hop": ["nil", "nil", "nil", "nil", "nil", "nil"],
    "filament_z_hop_types": ["nil", "nil", "Spiral Lift", "Spiral Lift", "nil", "nil"],
    "filename_format": "{input_filename_base}_{filament_type[0]}_{print_time}.gcode",
    "fill_multiline": "1",
    "filter_out_gap_fill": "0",
    "fins_extrude_safe_temp": ["110", "87", "74"],
    "first_layer_print_sequence": ["0"],
    "first_x_layer_fan_speed": ["0", "0", "0"],
    "first_x_layer_optional_fan_speed": ["0", "0", "0"],
    "first_x_layer_part_fan_speed": ["0", "0", "0"],
    "flush_into_infill": "0",
    "flush_into_objects": "0",
    "flush_into_support": "1",
    "flush_multiplier": ["1"],
    "flush_multiplier_fast": ["1.2"],
    "flush_volumes_matrix": ["0", "350", "350", "350", "0", "350", "350", "350", "0"],
    "flush_volumes_vector": ["140", "140", "140", "140", "140", "140"],
    "from": "project",
    "full_fan_speed_layer": ["0", "0", "0"],
    "fuzzy_skin": "none",
    "fuzzy_skin_first_layer": "0",
    "fuzzy_skin_mode": "displacement",
    "fuzzy_skin_noise_type": "classic",
    "fuzzy_skin_octaves": "4",
    "fuzzy_skin_persistence": "0.5",
    "fuzzy_skin_point_distance": "0.8",
    "fuzzy_skin_scale": "1.0",
    "fuzzy_skin_thickness": "0.3",
    "gap_infill_speed": ["250", "150", "150"],
    "gcode_add_line_number": "0",
    "gcode_flavor": "marlin",
    "grab_length": ["0"],
    "group_algo_with_time": "0",
    "handle_hotend_as_extruder": "1",
    "has_filament_switcher": "0",
    "has_scarf_joint_seam": "0",
    "head_wrap_detect_zone": [],
    "hole_coef_1": ["0", "0", "0"],
    "hole_coef_2": ["-0.008", "-0.008", "-0.008"],
    "hole_coef_3": ["0.23415", "0.23415", "0.23415"],
    "hole_limit_max": ["0.22", "0.22", "0.22"],
    "hole_limit_min": ["0.088", "0.088", "0.088"],
    "host_type": "octoprint",
    "hot_plate_temp": ["100", "90", "70"],
    "hot_plate_temp_initial_layer": ["100", "90", "70"],
    "hotend_cooling_rate": ["2", "2", "2"],
    "hotend_cooling_rate_on_rack": ["0.8", "0.8", "0.8"],
    "hotend_heating_rate": ["7.5", "7.5", "7.5"],
    "impact_strength_z": ["9.4", "7.4", "10.7"],
    "independent_support_layer_height": "1",
    "infill_combination": "0",
    "infill_direction": "45",
    "infill_instead_top_bottom_surfaces": "0",
    "infill_jerk": "9",
    "infill_lock_depth": "1.0",
    "infill_rotate_step": "0",
    "infill_shift_step": "0.4",
    "infill_wall_overlap": "15%",
    "initial_layer_acceleration": ["500", "500", "500"],
    "initial_layer_flow_ratio": "1",
    "initial_layer_infill_line_width": "0.6",
    "initial_layer_infill_speed": ["105", "105", "105"],
    "initial_layer_jerk": "9",
    "initial_layer_line_width": "0.5",
    "initial_layer_print_height": "0.2",
    "initial_layer_speed": ["50", "50", "50"],
    "initial_layer_travel_acceleration": ["6000", "6000", "6000"],
    "inner_wall_acceleration": ["12000", "12000", "12000"],
    "inner_wall_jerk": "9",
    "inner_wall_line_width": "0.45",
    "inner_wall_speed": ["300", "600", "300"],
    "interface_shells": "0",
    "interlocking_beam": "0",
    "interlocking_beam_layer_count": "2",
    "interlocking_beam_width": "0.8",
    "interlocking_boundary_avoidance": "2",
    "interlocking_depth": "2",
    "interlocking_orientation": "22.5",
    "internal_bridge_support_thickness": "0.8",
    "internal_solid_infill_line_width": "0.42",
    "internal_solid_infill_pattern": "zig-zag",
    "internal_solid_infill_speed": ["250", "600", "250"],
    "ironing_direction": "45",
    "ironing_fan_speed": ["-1", "-1", "-1"],
    "ironing_flow": "24%",
    "ironing_inset": "0.21",
    "ironing_pattern": "zig-zag",
    "ironing_spacing": "0.19",
    "ironing_speed": "40",
    "ironing_type": "no ironing",
    "is_infill_first": "0",
    "layer_change_gcode": "; layer num/total_layer_count: {layer_num+1}/[total_layer_count]\n; update layer progress\nM73 L{layer_num+1}\nM991 S0 P{layer_num} ;notify layer change",
    "layer_height": "0.2",
    "line_width": "0.42",
    "locked_skeleton_infill_pattern": "zigzag",
    "locked_skin_infill_pattern": "crosszag",
    "long_retractions_when_cut": ["0", "0", "0"],
    "long_retractions_when_ec": ["0", "0", "0", "0", "0", "0"],
    "machine_bed_mass_Y": "0",
    "machine_end_gcode": ";===== date: 20230428 =====================\nM400 ; wait for buffer to clear\nG92 E0 ; zero the extruder\nG1 E-0.8 F1800 ; retract\nG1 Z{max_layer_z + 0.5} F900 ; lower z a little\nG1 X65 Y245 F12000 ; move to safe pos \nG1 Y265 F3000\n\nG1 X65 Y245 F12000\nG1 Y265 F3000\nM140 S0 ; turn off bed\nM106 S0 ; turn off fan\nM106 P2 S0 ; turn off remote part cooling fan\nM106 P3 S0 ; turn off chamber cooling fan\n\nG1 X100 F12000 ; wipe\n; pull back filament to AMS\nM620 S255\nG1 X20 Y50 F12000\nG1 Y-3\nT255\nG1 X65 F12000\nG1 Y265\nG1 X100 F12000 ; wipe\nM621 S255\nM104 S0 ; turn off hotend\n\nM622.1 S1 ; for prev firmware, default turned on\nM1002 judge_flag timelapse_record_flag\nM622 J1\n    M400 ; wait all motion done\n    M991 S0 P-1 ;end smooth timelapse at safe pos\n    M400 S3 ;wait for last picture to be taken\nM623; end of \"timelapse_record_flag\"\n\nM400 ; wait all motion done\nM17 S\nM17 Z0.4 ; lower z motor current to reduce impact if there is something in the bottom\n{if (max_layer_z + 100.0) < 250}\n    G1 Z{max_layer_z + 100.0} F600\n    G1 Z{max_layer_z +98.0}\n{else}\n    G1 Z250 F600\n    G1 Z248\n{endif}\nM400 P100\nM17 R ; restore z current\n\nG90\nG1 X128 Y250 F3600\n\nM220 S100  ; Reset feedrate magnitude\nM201.2 K1.0 ; Reset acc magnitude\nM73.2   R1.0 ;Reset left time magnitude\nM1002 set_gcode_claim_speed_level : 0\n\nM17 X0.8 Y0.8 Z0.5 ; lower motor current to 45% power\n",
    "machine_hotend_change_time": "0",
    "machine_load_filament_time": "15",
    "machine_max_acceleration_e": ["5000", "5000", "5000", "5000", "5000", "5000"],
    "machine_max_acceleration_extruding": ["25000", "25000", "25000", "25000", "25000", "25000"],
    "machine_max_acceleration_retracting": ["5000", "5000", "5000", "5000", "5000", "5000"],
    "machine_max_acceleration_travel": ["9000", "9000", "9000", "9000", "9000", "9000"],
    "machine_max_acceleration_x": ["25000", "25000", "25000", "25000", "25000", "25000"],
    "machine_max_acceleration_y": ["25000", "25000", "25000", "25000", "25000", "25000"],
    "machine_max_acceleration_z": ["1000", "1000", "1000", "1000", "1000", "1000"],
    "machine_max_force_Y": "0",
    "machine_max_jerk_e": ["2.5", "2.5", "2.5", "2.5", "2.5", "2.5"],
    "machine_max_jerk_x": ["9", "9", "9", "9", "9", "9"],
    "machine_max_jerk_y": ["9", "9", "9", "9", "9", "9"],
    "machine_max_jerk_z": ["1", "1", "1", "1", "1", "1"],
    "machine_max_printed_mass": "0",
    "machine_max_speed_e": ["30", "30", "30", "30", "30", "30"],
    "machine_max_speed_x": ["1400", "1400", "1400", "1400", "1400", "1400"],
    "machine_max_speed_y": ["1400", "1400", "1400", "1400", "1400", "1400"],
    "machine_max_speed_z": ["35", "35", "35", "35", "35", "35"],
    "machine_min_extruding_rate": ["0"],
    "machine_min_travel_rate": ["0"],
    "machine_pause_gcode": "M400 U1",
    "machine_prepare_compensation_time": "260",
    "machine_start_gcode": "G0 Z20 F9000\nG92 E0; G1 E-10 F1200\nG28\nM970 Q1 A10 B10 C130 K0\nM970 Q1 A10 B131 C250 K1\nM974 Q1 S1 P0\nM970 Q0 A10 B10 C130 H20 K0\nM970 Q0 A10 B131 C250 K1\nM974 Q0 S1 P0\nM220 S100 ;Reset Feedrate\nM221 S100 ;Reset Flowrate\nG29 ;Home\nG90;\nG92 E0 ;Reset Extruder \nG1 Z2.0 F3000 ;Move Z Axis up \nG1 X10.1 Y20 Z0.28 F5000.0 ;Move to start position\nM109 S205;\nG1 X10.1 Y200.0 Z0.28 F1500.0 E15 ;Draw the first line\nG1 X10.4 Y200.0 Z0.28 F5000.0 ;Move to side a little\nG1 X10.4 Y20 Z0.28 F1500.0 E30 ;Draw the second line\nG92 E0 ;Reset Extruder \nG1 X110 Y110 Z2.0 F3000 ;Move Z Axis up",
    "machine_switch_extruder_time": "4",
    "machine_unload_filament_time": "28",
    "master_extruder_id": "1",
    "max_bridge_length": "0",
    "max_layer_height": ["0.28"],
    "max_travel_detour_distance": "0",
    "min_bead_width": "85%",
    "min_feature_size": "25%",
    "min_layer_height": ["0.08"],
    "min_temperature_when_ec": ["0", "0", "0"],
    "minimum_sparse_infill_area": "15",
    "mmu_segmented_region_interlocking_depth": "0",
    "mmu_segmented_region_max_width": "0",
    "modifier_ignore_infill": "0",
    "monotonic_travel_into_wall": "45.0",
    "multi_nozzle_diameter_mode": "0",
    "name": "project_settings",
    "no_slow_down_for_cooling_on_outwalls": ["0", "0", "0"],
    "nozzle_diameter": ["0.4"],
    "nozzle_flush_dataset": ["1", "2", "2"],
    "nozzle_height": "4",
    "nozzle_temperature": ["275", "275", "270", "280", "255", "255"],
    "nozzle_temperature_initial_layer": ["275", "275", "260", "270", "255", "255"],
    "nozzle_temperature_range_high": ["280", "280", "270"],
    "nozzle_temperature_range_low": ["250", "240", "240"],
    "nozzle_volume": ["125.9", "125.9", "125.9"],
    "nozzle_volume_type": ["Hybrid"],
    "only_one_wall_first_layer": "0",
    "ooze_prevention": "0",
    "optional_cooling_fan_speed": ["0", "0", "10"],
    "optional_fan_full_speed_layer": ["0", "0", "0"],
    "other_layers_print_sequence": ["0"],
    "other_layers_print_sequence_nums": "0",
    "outer_wall_acceleration": ["7000", "7000", "7000"],
    "outer_wall_jerk": "9",
    "outer_wall_line_width": "0.42",
    "outer_wall_speed": ["200", "500", "200"],
    "overhang_1_4_speed": ["0", "0", "0"],
    "overhang_2_4_speed": ["50", "50", "50"],
    "overhang_3_4_speed": ["30", "30", "30"],
    "overhang_4_4_speed": ["10", "10", "10"],
    "overhang_fan_speed": ["80", "100", "50"],
    "overhang_fan_threshold": ["25%", "25%", "10%"],
    "overhang_threshold_participating_cooling": ["95%", "95%", "95%"],
    "overhang_totally_speed": ["10", "10", "10"],
    "override_filament_scarf_seam_setting": "0",
    "override_process_overhang_speed": ["0", "0", "0", "0", "1", "1"],
    "periodic_modifier": "0",
    "periodic_modifier_apply_layers": "1",
    "periodic_modifier_skip_layers": "1",
    "physical_extruder_map": ["0"],
    "post_process": [],
    "pre_start_fan_time": ["0"],
    "precise_outer_wall": "0",
    "precise_z_height": "0",
    "pressure_advance": ["0.02", "0.02", "0.02"],
    "prime_tower_acceleration": "20000",
    "prime_tower_brim_width": "3",
    "prime_tower_enable_framework": "0",
    "prime_tower_extra_rib_length": "0",
    "prime_tower_feedrate_factor": "1",
    "prime_tower_fillet_wall": "1",
    "prime_tower_flat_ironing": "0",
    "prime_tower_infill_gap": "150%",
    "prime_tower_ironing_speed": "10",
    "prime_tower_lift_height": "-1",
    "prime_tower_lift_speed": "90",
    "prime_tower_line_ironing": "0",
    "prime_tower_line_width": "0.8",
    "prime_tower_max_speed": "90",
    "prime_tower_ramming_line_width": "0",
    "prime_tower_rib_wall": "1",
    "prime_tower_rib_width": "8",
    "prime_tower_side_scrape": "1",
    "prime_tower_side_scrape_along_length": "2",
    "prime_tower_side_scrape_face": "front_back",
    "prime_tower_side_scrape_height": "1.5",
    "prime_tower_side_scrape_length": "2",
    "prime_tower_side_scrape_point_spacing": "1",
    "prime_tower_side_scrape_speed": "1400",
    "prime_tower_side_scrape_wall_gap": "0.2",
    "prime_tower_skip_points": "1",
    "prime_tower_tail_slowdown_volume": "3",
    "prime_tower_tail_speed_factor": "50%",
    "prime_tower_width": "60",
    "prime_tower_wipe_distance": "0",
    "prime_tower_wipe_speed": "0",
    "prime_volume_mode": "Default",
    "print_compatible_printers": ["Bambu Lab H3C 0.4 nozzle"],
    "print_extruder_id": ["1", "1", "1"],
    "print_extruder_variant": ["Direct Drive Standard", "Direct Drive High Flow", "Direct Drive TPU285"],
    "print_flow_ratio": "1",
    "print_in_clockwise": "0",
    "print_sequence": "by layer",
    "print_settings_id": "0.20mm Standard @BBL H3C",
    "printable_area": ["0x0", "330x0", "330x320", "0x320"],
    "printable_height": "325",
    "printer_extruder_id": ["1", "1", "1"],
    "printer_extruder_variant": ["Direct Drive Standard", "Direct Drive High Flow", "Direct Drive TPU285"],
    "printer_model": "Bambu Lab H3C",
    "printer_notes": "",
    "printer_nozzle_diameter_mode": "",
    "printer_settings_id": "Bambu Lab H3C 0.4 nozzle",
    "printer_structure": "corexy",
    "printer_technology": "FFF",
    "printer_variant": "0.4",
    "printhost_authorization_type": "key",
    "printhost_ssl_ignore_revoke": "0",
    "printing_by_object_gcode": "",
    "process_notes": "",
    "raft_contact_distance": "0.1",
    "raft_expansion": "1.5",
    "raft_first_layer_density": "90%",
    "raft_first_layer_expansion": "-1",
    "raft_layers": "0",
    "reduce_crossing_wall": "1",
    "reduce_fan_stop_start_freq": ["1", "1", "1"],
    "reduce_infill_retraction_mode": "Auto",
    "required_nozzle_HRC": ["3", "3", "40"],
    "resolution": "0.012",
    "retract_before_wipe": ["0%", "0%", "0%"],
    "retract_length_toolchange": ["2", "2", "2"],
    "retract_lift_above": ["0", "0", "0"],
    "retract_lift_below": ["339", "339", "339"],
    "retract_restart_extra": ["0", "0", "0"],
    "retract_restart_extra_toolchange": ["0", "0", "0"],
    "retract_when_changing_layer": ["1", "1", "1"],
    "retraction_distances_when_cut": ["18", "18", "18"],
    "retraction_distances_when_ec": ["0", "0", "0", "0", "0", "0"],
    "retraction_length": ["0.8", "0.8", "0.8"],
    "retraction_minimum_travel": ["1", "1", "1"],
    "retraction_speed": ["30", "30", "30"],
    "role_base_wipe_speed": "1",
    "scan_first_layer": "0",
    "scarf_angle_threshold": "155",
    "seam_gap": "15%",
    "seam_placement_away_from_overhangs": "0",
    "seam_position": "aligned",
    "seam_slope_conditional": "1",
    "seam_slope_entire_loop": "0",
    "seam_slope_gap": "0",
    "seam_slope_inner_walls": "1",
    "seam_slope_min_length": "10",
    "seam_slope_start_height": "10%",
    "seam_slope_steps": "10",
    "seam_slope_type": "none",
    "silent_mode": "0",
    "single_extruder_multi_material": "1",
    "skeleton_infill_density": "15%",
    "skeleton_infill_line_width": "0.45",
    "skin_infill_density": "15%",
    "skin_infill_depth": "2.0",
    "skin_infill_line_width": "0.45",
    "skirt_distance": "2",
    "skirt_height": "1",
    "skirt_loops": "0",
    "skirt_per_object": "1",
    "slice_closing_radius": "0.049",
    "slicing_mode": "regular",
    "slow_down_for_layer_cooling": ["1", "1", "1"],
    "slow_down_layer_time": ["12", "12", "6"],
    "slow_down_min_speed": ["20", "20", "20", "20", "10", "10"],
    "slowdown_end_acc": ["100000", "100000", "100000"],
    "slowdown_end_height": ["400", "400", "400"],
    "slowdown_end_speed": ["1000", "1000", "1000"],
    "slowdown_start_acc": ["100000", "100000", "100000"],
    "slowdown_start_height": ["0", "0", "0"],
    "slowdown_start_speed": ["1000", "1000", "1000"],
    "small_perimeter_speed": ["50%", "50%", "50%"],
    "small_perimeter_threshold": ["0", "0", "0"],
    "smooth_coefficient": "4",
    "smooth_speed_discontinuity_area": "1",
    "solid_infill_filament": "0",
    "sparse_infill_acceleration": ["100%", "100%", "100%"],
    "sparse_infill_anchor": "400%",
    "sparse_infill_anchor_max": "20",
    "sparse_infill_density": "30%",
    "sparse_infill_filament": "0",
    "sparse_infill_lattice_angle_1": "-45",
    "sparse_infill_lattice_angle_2": "45",
    "sparse_infill_line_width": "0.45",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_speed": ["350", "600", "350"],
    "spiral_mode": "0",
    "spiral_mode_max_xy_smoothing": "200%",
    "spiral_mode_smooth": "0",
    "standby_temperature_delta": "-5",
    "start_end_points": ["30x-3", "54x245"],
    "sub_top_surface_pattern": "monotonic",
    "supertack_plate_temp": ["0", "0", "70"],
    "supertack_plate_temp_initial_layer": ["0", "0", "70"],
    "support_air_filtration": "0",
    "support_angle": "0",
    "support_base_pattern": "default",
    "support_base_pattern_spacing": "2.5",
    "support_bottom_interface_spacing": "0.5",
    "support_bottom_z_distance": "0.2",
    "support_chamber_temp_control": "1",
    "support_cooling_filter": "0",
    "support_critical_regions_only": "0",
    "support_expansion": "0",
    "support_fast_purge_mode": "0",
    "support_filament": "0",
    "support_interface_bottom_layers": "2",
    "support_interface_filament": "0",
    "support_interface_loop_pattern": "0",
    "support_interface_not_for_body": "1",
    "support_interface_pattern": "auto",
    "support_interface_spacing": "0.5",
    "support_interface_speed": ["80", "80", "80"],
    "support_interface_top_layers": "2",
    "support_ironing_direction": "0",
    "support_ironing_flow": "10%",
    "support_ironing_inset": "0.0",
    "support_ironing_pattern": "zig-zag",
    "support_ironing_spacing": "0.15",
    "support_ironing_speed": "30",
    "support_line_width": "0.42",
    "support_object_first_layer_gap": "0.2",
    "support_object_skip_flush": "0",
    "support_object_xy_distance": "0.35",
    "support_on_build_plate_only": "1",
    "support_remove_small_overhang": "1",
    "support_speed": ["150", "150", "150"],
    "support_style": "default",
    "support_threshold_angle": "30",
    "support_top_z_distance": "0.2",
    "support_type": "tree(auto)",
    "symmetric_infill_y_axis": "0",
    "sync_auxiliary_fan_to_second_fan": "0",
    "temperature_vitrification": ["95", "75", "55"],
    "template_custom_gcode": "",
    "textured_plate_temp": ["100", "90", "70"],
    "textured_plate_temp_initial_layer": ["100", "90", "70"],
    "thick_bridges": "0",
    "thumbnail_size": ["50x50"],
    "time_lapse_gcode": ";========Date 20250206========\nM622.1 S1 ; for prev firmware, default turned on\nM1002 judge_flag timelapse_record_flag\nM622 J1\n{if timelapse_type == 0} ; timelapse without wipe tower\nM971 S11 C10 O0\n{elsif timelapse_type == 1} ; timelapse with wipe tower\nG92 E0\nG1 X65 Y245 F20000 ; move to safe pos\nG17\nG2 Z{layer_z} I0.86 J0.86 P1 F20000\nG1 Y265 F3000\nM400 P300\nM971 S11 C10 O0\nG92 E0\nG1 X100 F5000\nG1 Y255 F20000\n{endif}\nM623\n",
    "timelapse_type": "0",
    "top_area_threshold": "200%",
    "top_color_penetration_layers": "5",
    "top_one_wall_type": "all top",
    "top_shell_layers": "5",
    "top_shell_thickness": "1.0",
    "top_solid_infill_flow_ratio": ["1", "1", "1"],
    "top_surface_acceleration": ["2000", "2000", "2000"],
    "top_surface_density": "100",
    "top_surface_jerk": "9",
    "top_surface_line_width": "0.42",
    "top_surface_pattern": "monotonicline",
    "top_surface_speed": ["200", "200", "200"],
    "top_z_overrides_xy_distance": "0",
    "travel_acceleration": ["25000", "25000", "25000"],
    "travel_jerk": "9",
    "travel_short_distance_acceleration": ["250", "250", "250"],
    "travel_speed": ["1400", "1400", "1400"],
    "travel_speed_z": ["0", "0", "0"],
    "tree_support_branch_angle": "45",
    "tree_support_branch_diameter": "2",
    "tree_support_branch_diameter_angle": "5",
    "tree_support_branch_distance": "5",
    "tree_support_tip_diameter": "0.8",
    "tree_support_wall_count": "-1",
    "upward_compatible_machine": [],
    "use_firmware_retraction": "0",
    "use_relative_e_distances": "1",
    "version": "02.09.01.70",
    "vertical_shell_speed": ["80%", "80%", "80%"],
    "volumetric_speed_coefficients": ["0 0 0 0 0 0", "0 0 0 0 0 0", "0 0 0 0 0 0", "0 0 0 0 0 0", "0 0 0 0 0 0", "0 0 0 0 0 0"],
    "wall_distribution_count": "1",
    "wall_filament": "0",
    "wall_generator": "classic",
    "wall_loops": "5",
    "wall_sequence": "inner wall/outer wall",
    "wall_transition_angle": "10",
    "wall_transition_filter_deviation": "25%",
    "wall_transition_length": "100%",
    "wipe": ["1", "1", "1"],
    "wipe_distance": ["2", "2", "2"],
    "wipe_speed": "80%",
    "wipe_tower_no_sparse_layers": "0",
    "wipe_tower_rotation_angle": "0",
    "wipe_tower_x": ["282.784"],
    "wipe_tower_y": ["14.9999"],
    "wrapping_detection_gcode": "",
    "wrapping_detection_layers": "20",
    "wrapping_exclude_area": [],
    "xy_contour_compensation": "0",
    "xy_hole_compensation": "0",
    "z_direction_outwall_speed_continuous": "0",
    "z_hop": ["0.4", "0.4", "0.4"],
    "z_hop_types": ["Auto Lift", "Auto Lift", "Auto Lift"],
}

U1_PROJECT_SETTINGS: dict[str, object] = {
    "accel_to_decel_enable": "1",
    "accel_to_decel_factor": "50%",
    "activate_air_filtration": ["0", "0", "0", "0"],
    "activate_chamber_temp_control": ["0", "0", "0", "0"],
    "adaptive_bed_mesh_margin": "0",
    "adaptive_pressure_advance": ["0", "0", "0", "0"],
    "adaptive_pressure_advance_bridges": ["0", "0", "0", "0"],
    "adaptive_pressure_advance_model": ["0,0,0\n0,0,0", "0,0,0\n0,0,0", "0,0,0\n0,0,0", "0,0,0\n0,0,0"],
    "adaptive_pressure_advance_overhangs": ["0", "0", "0", "0"],
    "additional_cooling_fan_speed": ["70", "70", "0", "70"],
    "align_infill_direction_to_model": "0",
    "alternate_extra_wall": "0",
    "auxiliary_fan": "1",
    "bbl_calib_mark_logo": "1",
    "bbl_use_printhost": "0",
    "bed_custom_model": "",
    "bed_custom_texture": "",
    "bed_exclude_area": ["0x0"],
    "bed_mesh_max": "99999,99999",
    "bed_mesh_min": "-99999,-99999",
    "bed_mesh_probe_distance": "50,50",
    "before_layer_change_gcode": ";BEFORE_LAYER_CHANGE\n;[layer_z]\nG92 E0\nTIMELAPSE_TAKE_FRAME\nDEFECT_DETECTION_DETECT",
    "best_object_pos": "0.5,0.5",
    "bottom_shell_layers": "3",
    "bottom_shell_thickness": "0",
    "bottom_solid_infill_flow_ratio": "1",
    "bottom_surface_density": "100%",
    "bottom_surface_pattern": "monotonic",
    "bridge_acceleration": "50%",
    "bridge_angle": "0",
    "bridge_density": "100%",
    "bridge_flow": "1",
    "bridge_no_support": "0",
    "bridge_speed": "50",
    "brim_ears_detection_length": "1",
    "brim_ears_max_angle": "125",
    "brim_object_gap": "0.1",
    "brim_type": "auto_brim",
    "brim_width": "5",
    "calib_flowrate_topinfill_special_order": "0",
    "chamber_temperature": ["0", "0", "0", "0"],
    "change_extrusion_role_gcode": "",
    "change_filament_gcode": ";===== date: 20261003 =====================\\n; Change Tool[previous_extruder] -> Tool[next_extruder] (layer [layer_num])\\n; max_layer_z [max_layer_z]\\n; max_print_height [max_print_height]\\n; print_sequence [print_sequence]\\n\\n{\\nlocal move_z = 1.5;\\nlocal max_speed_toolchange = 350.0;\\nlocal wait_for_extruder_temp = true;\\nposition[2] = position[2] + 2.0;\\nlocal speed_toolchange = max_speed_toolchange;\\n\\nif travel_speed < max_speed_toolchange then\\n      speed_toolchange = travel_speed;\\nendif\\n\\nif print_sequence == \\\"by object\\\" then\\n\\n    move_z = max_print_height;\\n    if max_layer_z < ((max_print_height - z_offset) - 2) then\\n        move_z = z_offset + min(((max_layer_z - z_offset) + 2), max_print_height);\\n    endif\\n\\n\\\"G90\\nG1 Z\\\" + move_z + \\\" F600\\n\\\";\\n\\nelse\\n\\n\\\"G91\\nG1 Z\\\" + move_z + \\\" F600\\nG90\\n\\\";\\n\\nendif\\n\\\"G1 F\\\" + (speed_toolchange * 60) + \\\"\\n\\\";\\nif wait_for_extruder_temp and not((layer_num < 0) and (next_extruder == initial_tool)) then\\n      \\\"\\n\\\";\\n      \\\"; \\\" + layer_num + \\\"\\n\\\";\\n      if layer_num == 0 then\\n            \\\"M109 S\\\" + first_layer_temperature[next_extruder] + \\\" T\\\" + next_extruder + \\\"\\n\\\";\\n      else\\n            \\\"M109 S\\\" + temperature[next_extruder] + \\\" T\\\" + next_extruder + \\\"\\n\\\";\\n      endif\\nendif\\n\\\"M400\\\" + \\\"\\n\\\";\\n\\\"T\\\" + next_extruder + \\\"\\n\\\";\\nif filament_type[next_extruder] == \\\"PVA\\\" then\\n\\\"SET_VELOCITY_LIMIT ACCEL=3000\\n\\\";\\nelse\\nendif\\nif previous_extruder != next_extruder and initial_extruder != next_extruder then\\n\\\"SM_PRINT_PREEXTRUDE_FILAMENT INDEX=\\\" + next_extruder + \\\"\\n\\\";\\nendif\\n\\\"G90\\n\\\";\\n}",
    "close_fan_the_first_x_layers": ["1", "1", "3", "1"],
    "complete_print_exhaust_fan_speed": ["70", "70", "70", "70"],
    "cool_plate_temp": ["60", "60", "0", "60"],
    "cool_plate_temp_initial_layer": ["60", "60", "0", "60"],
    "cooling_tube_length": "5",
    "cooling_tube_retraction": "91.5",
    "counterbore_hole_bridging": "none",
    "curr_bed_type": "Textured PEI Plate",
    "default_acceleration": "10000",
    "default_bed_type": "Textured PEI Plate",
    "default_filament_colour": ["", "", "", ""],
    "default_filament_profile": ["Snapmaker PLA"],
    "default_jerk": "0",
    "default_junction_deviation": "0",
    "default_print_profile": "0.20 Standard @Snapmaker U1 (0.4 nozzle)",
    "delta_temperature": "0",
    "deretraction_speed": ["30", "30", "30", "30"],
    "detect_narrow_internal_solid_infill": "1",
    "detect_overhang_wall": "1",
    "detect_thin_wall": "0",
    "different_settings_to_system": ["wall_loops;sparse_infill_pattern;sparse_infill_density;enable_support;support_type;support_interface_filament;support_top_z_distance;support_interface_spacing", "", "", "", ""],
    "disable_m73": "0",
    "dont_filter_internal_bridges": "disabled",
    "dont_slow_down_outer_wall": ["0", "0", "0", "0"],
    "draft_shield": "disabled",
    "during_print_exhaust_fan_speed": ["70", "70", "70", "70"],
    "elefant_foot_compensation": "0.15",
    "elefant_foot_compensation_layers": "1",
    "emit_machine_limits_to_gcode": "1",
    "enable_arc_fitting": "0",
    "enable_change_pressure_when_wiping": "1",
    "enable_extra_bridge_layer": "disabled",
    "enable_filament_ramming": "0",
    "enable_long_retraction_when_cut": "0",
    "enable_overhang_bridge_fan": ["1", "1", "1", "1"],
    "enable_overhang_speed": "1",
    "enable_pressure_advance": ["0", "0", "0", "0"],
    "enable_prime_tower": "1",
    "enable_support": "1",
    "enforce_support_layers": "0",
    "eng_plate_temp": ["60", "60", "0", "60"],
    "eng_plate_temp_initial_layer": ["60", "60", "0", "60"],
    "ensure_vertical_shell_thickness": "ensure_all",
    "exclude_object": "1",
    "extra_loading_move": "-2",
    "extra_perimeters_on_overhangs": "0",
    "extra_solid_infills": "",
    "extruder_clearance_height_to_lid": "140",
    "extruder_clearance_height_to_rod": "27.5",
    "extruder_clearance_radius": "72.5",
    "extruder_colour": ["#FCE94F", "#FCE94F", "#FCE94F", "#FCE94F"],
    "extruder_offset": ["0x0", "0x0", "0x0", "0x0"],
    "extrusion_rate_smoothing_external_perimeter_only": "0",
    "fan_cooling_layer_time": ["100", "100", "30", "100"],
    "fan_kickstart": "0",
    "fan_max_speed": ["50", "100", "40", "100"],
    "fan_min_speed": ["10", "100", "5", "100"],
    "fan_speedup_overhangs": "1",
    "fan_speedup_time": "0",
    "filament_colour": ["#1F9D8BFF", "#F2F2F2FF", "#2B2D2FFF", "#F2F2F2FF"],
    "filament_cooling_final_speed": ["3.5", "3.5", "3.4", "3.5"],
    "filament_cooling_initial_speed": ["10", "10", "2.2", "10"],
    "filament_cooling_moves": ["2", "2", "4", "2"],
    "filament_cost": ["195", "150", "180", "150"],
    "filament_density": ["1.22", "1.24", "1.25", "1.24"],
    "filament_deretraction_speed": ["nil", "nil", "nil", "nil"],
    "filament_diameter": ["1.75", "1.75", "1.75", "1.75"],
    "filament_end_gcode": ["; filament end gcode \n", "; filament end gcode \n", "", "; filament end gcode \n"],
    "filament_flow_ratio": ["0.966", "0.966", "0.95", "0.966"],
    "filament_ids": ["141703112701", "141703112701", "10425112260", "141703112701"],
    "filament_is_support": ["0", "0", "0", "0"],
    "filament_loading_speed": ["10", "10", "28", "10"],
    "filament_loading_speed_start": ["50", "50", "3", "50"],
    "filament_long_retractions_when_cut": ["nil", "nil", "nil", "nil"],
    "filament_max_volumetric_speed": ["6", "20", "12", "20"],
    "filament_minimal_purge_on_wipe_tower": ["15", "15", "15", "15"],
    "filament_multitool_ramming": ["1", "1", "1", "1"],
    "filament_multitool_ramming_flow": ["30", "30", "10", "30"],
    "filament_multitool_ramming_volume": ["0.1", "5", "5", "5"],
    "filament_notes": ["", "", "", ""],
    "filament_ramming_parameters": ["120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6", "120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6", "120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6", "120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6"],
    "filament_retract_before_wipe": ["nil", "nil", "nil", "nil"],
    "filament_retract_length_toolchange": ["4", "5", "10", "5"],
    "filament_retract_lift_above": ["nil", "nil", "nil", "nil"],
    "filament_retract_lift_below": ["nil", "nil", "nil", "nil"],
    "filament_retract_lift_enforce": ["nil", "nil", "nil", "nil"],
    "filament_retract_restart_extra": ["nil", "nil", "nil", "nil"],
    "filament_retract_restart_extra_toolchange": ["nil", "nil", "nil", "nil"],
    "filament_retract_when_changing_layer": ["nil", "nil", "nil", "nil"],
    "filament_retraction_distances_when_cut": ["nil", "nil", "nil", "nil"],
    "filament_retraction_length": ["0.6", "1.2", "1.2", "1.2"],
    "filament_retraction_minimum_travel": ["nil", "nil", "nil", "nil"],
    "filament_retraction_speed": ["nil", "nil", "nil", "nil"],
    "filament_settings_id": ["Generic TPU @U1 base", "Snapmaker PLA SnapSpeed @U1", "Generic PETG-CF @U1 base", "Snapmaker PLA SnapSpeed @U1"],
    "filament_shrink": ["100%", "100%", "100%", "100%"],
    "filament_shrinkage_compensation_z": ["100%", "100%", "100%", "100%"],
    "filament_soluble": ["0", "0", "0", "0"],
    "filament_stamping_distance": ["0", "45", "0", "45"],
    "filament_stamping_loading_speed": ["0", "29", "0", "29"],
    "filament_start_gcode": ["; filament start gcode\n", "; filament start gcode\n", "", "; filament start gcode\n"],
    "filament_toolchange_delay": ["0", "0", "0", "0"],
    "filament_type": ["TPU", "PLA", "PETG-CF", "PLA"],
    "filament_unloading_speed": ["100", "100", "90", "100"],
    "filament_unloading_speed_start": ["100", "100", "100", "100"],
    "filament_vendor": ["Generic", "Snapmaker", "Generic", "Snapmaker"],
    "filament_wipe": ["nil", "nil", "nil", "nil"],
    "filament_wipe_distance": ["nil", "nil", "nil", "nil"],
    "filament_z_hop": ["0.4", "0.4", "nil", "0.4"],
    "filament_z_hop_types": ["Slope Lift", "Slope Lift", "nil", "Slope Lift"],
    "filename_format": "{input_filename_base}_{filament_type[initial_tool]}_{print_time}.gcode",
    "fill_multiline": "1",
    "filter_out_gap_fill": "0",
    "first_layer_print_sequence": ["0"],
    "flush_into_infill": "0",
    "flush_into_objects": "0",
    "flush_into_support": "1",
    "flush_multiplier": "0.3",
    "flush_volumes_matrix": ["0", "492", "729", "233", "377", "0", "684", "239", "405", "400", "0", "223", "551", "601", "703", "0"],
    "flush_volumes_vector": ["140", "140", "140", "140", "140", "140", "140", "140"],
    "from": "project",
    "full_fan_speed_layer": ["0", "0", "0", "0"],
    "fuzzy_skin": "none",
    "fuzzy_skin_first_layer": "0",
    "fuzzy_skin_mode": "displacement",
    "fuzzy_skin_noise_type": "classic",
    "fuzzy_skin_octaves": "4",
    "fuzzy_skin_persistence": "0.5",
    "fuzzy_skin_point_distance": "0.3",
    "fuzzy_skin_scale": "1",
    "fuzzy_skin_thickness": "0.2",
    "gap_fill_target": "topbottom",
    "gap_infill_speed": "250",
    "gcode_add_line_number": "0",
    "gcode_comments": "0",
    "gcode_flavor": "klipper",
    "gcode_label_objects": "1",
    "has_scarf_joint_seam": "0",
    "head_wrap_detect_zone": [],
    "high_current_on_filament_swap": "0",
    "hole_to_polyhole": "0",
    "hole_to_polyhole_threshold": "0.01",
    "hole_to_polyhole_twisted": "1",
    "host_type": "octoprint",
    "hot_plate_temp": ["40", "65", "80", "65"],
    "hot_plate_temp_initial_layer": ["40", "65", "80", "65"],
    "idle_temperature": ["0", "0", "0", "0"],
    "independent_support_layer_height": "1",
    "infill_anchor": "400%",
    "infill_anchor_max": "20",
    "infill_combination": "0",
    "infill_combination_max_layer_height": "100%",
    "infill_direction": "45",
    "infill_jerk": "9",
    "infill_lock_depth": "1",
    "infill_overhang_angle": "60",
    "infill_shift_step": "0.4",
    "infill_wall_overlap": "15%",
    "initial_layer_acceleration": "500",
    "initial_layer_infill_speed": "105",
    "initial_layer_jerk": "9",
    "initial_layer_line_width": "0.5",
    "initial_layer_min_bead_width": "85%",
    "initial_layer_print_height": "0.25",
    "initial_layer_speed": "50",
    "initial_layer_travel_speed": "100%",
    "inner_wall_acceleration": "10000",
    "inner_wall_jerk": "9",
    "inner_wall_line_width": "0.45",
    "inner_wall_speed": ["300", "600"],
    "interface_shells": "0",
    "interlocking_beam": "0",
    "interlocking_beam_layer_count": "2",
    "interlocking_beam_width": "0.8",
    "interlocking_boundary_avoidance": "2",
    "interlocking_depth": "2",
    "interlocking_orientation": "22.5",
    "internal_bridge_angle": "0",
    "internal_bridge_density": "100%",
    "internal_bridge_fan_speed": ["-1", "-1", "-1", "-1"],
    "internal_bridge_flow": "1",
    "internal_bridge_speed": "150%",
    "internal_solid_infill_acceleration": "100%",
    "internal_solid_infill_line_width": "0.42",
    "internal_solid_infill_pattern": "rectilinear",
    "internal_solid_infill_speed": ["250", "600"],
    "ironing_angle": "-1",
    "ironing_fan_speed": ["-1", "-1", "-1", "-1"],
    "ironing_flow": "10%",
    "ironing_inset": "0",
    "ironing_pattern": "rectilinear",
    "ironing_spacing": "0.15",
    "ironing_speed": "30",
    "ironing_type": "no ironing",
    "is_infill_first": "0",
    "lateral_lattice_angle_1": "-45",
    "lateral_lattice_angle_2": "45",
    "layer_change_gcode": ";AFTER_LAYER_CHANGE\n;[layer_z]\nSET_PRINT_STATS_INFO TOTAL_LAYER={total_layer_count} CURRENT_LAYER={layer_num+1}",
    "layer_height": "0.2",
    "line_width": "0.42",
    "long_retractions_when_cut": ["0", "0", "0", "0"],
    "machine_end_gcode": ";===== date: 20261003 =====================\\n; layer [layer_num]\\n; max_layer_z [max_layer_z]\\n; print_sequence [print_sequence]\\n\\n{if print_sequence == \\\"by object\\\"}\\n{\\nlocal move_z = 0.0;\\nmove_z = max_print_height;\\n\\nif max_layer_z < ((max_print_height - z_offset) - 2) then\\n    move_z = z_offset + min(((max_layer_z - z_offset) + 2), max_print_height);\\nendif\\n}\\n\\nG91\\nG1 X2 Y2 Z1 F24000\\nG90\\nG1 Z{move_z} F600\\n{endif}\\n\\nPRINT_END\\nTIMELAPSE_STOP",
    "machine_load_filament_time": "0",
    "machine_max_acceleration_e": ["5000", "5000"],
    "machine_max_acceleration_extruding": ["20000", "20000"],
    "machine_max_acceleration_retracting": ["5000", "5000"],
    "machine_max_acceleration_travel": ["20000", "20000"],
    "machine_max_acceleration_x": ["20000", "20000"],
    "machine_max_acceleration_y": ["20000", "20000"],
    "machine_max_acceleration_z": ["500", "200"],
    "machine_max_jerk_e": ["2.5", "2.5"],
    "machine_max_jerk_x": ["9", "9"],
    "machine_max_jerk_y": ["9", "9"],
    "machine_max_jerk_z": ["3", "0.4"],
    "machine_max_junction_deviation": ["0", "0"],
    "machine_max_speed_e": ["30", "25"],
    "machine_max_speed_x": ["500", "200"],
    "machine_max_speed_y": ["500", "200"],
    "machine_max_speed_z": ["20", "12"],
    "machine_min_extruding_rate": ["0", "0"],
    "machine_min_travel_rate": ["0", "0"],
    "machine_pause_gcode": "M600",
    "machine_start_gcode": ";===== date: 20260128 =====================\\n\\nPRINT_START\\nDEFECT_DETECTION_START\\nSET_PRINT_STATS_INFO TOTAL_LAYER={total_layer_count} CURRENT_LAYER=0\\nTIMELAPSE_START\\nM140 S{bed_temperature_initial_layer_single}\\nM104 T{initial_extruder} S140\\nM204 S10000\\n{if chamber_cooling_mode==0}\\n; \u4fdd\u6e29\\nSET_PURIFIER_MODE MODE=3 DESIRE_TEMP=45 FAN_SPEED=0.6 DELAY_OFF=600\\n{elsif chamber_cooling_mode==2}\\n; \u5f3a\u51b7\\nSET_PURIFIER_MODE MODE=1 DESIRE_TEMP=42 ALARM_TEMP=48 FAN_SPEED=0.6 DELAY_OFF=0\\n{else}\\n; \u5f31\u51b7\\nSET_PURIFIER_MODE MODE=1 DESIRE_TEMP=45 ALARM_TEMP=51 FAN_SPEED=0.6 DELAY_OFF=0\\n\\n{endif}                                                                                                                                                       \\nG28 X Y\\nDEFECT_DETECT_NOODLE_FIRST\\n;===== \u5e8a\u9762\u5f02\u7269\u68c0\u6d4b ========\\nT{initial_extruder}\\nG90\\nDEFECT_DETECTION_DETECT_BED\\n;===== \u53d6\u653e\u5934\u68c0\u6d4b =================\\nSM_PRINT_CHECK_SWITCH_EXTRUDER\\n\\n;===== \u81ea\u52a8\u8fdb\u6599 & \u6324\u51fa\u6d41\u91cf & \u9884\u6324\u51fa ======================\\nSM_PRINT_EXTRUDER_PREHEAT EXTRUDER=1 TEMP=140\\nSM_PRINT_AUTO_FEED EXTRUDER=0\\nSM_PRINT_FLOW_CALIBRATE EXTRUDER=0\\nSM_PRINT_EXTRUDER_PREHEAT EXTRUDER=2 TEMP=140\\nSM_PRINT_AUTO_FEED EXTRUDER=1\\nSM_PRINT_FLOW_CALIBRATE EXTRUDER=1\\nSM_PRINT_EXTRUDER_PREHEAT EXTRUDER=3 TEMP=140\\nSM_PRINT_AUTO_FEED EXTRUDER=2\\nSM_PRINT_FLOW_CALIBRATE EXTRUDER=2\\nSM_PRINT_AUTO_FEED EXTRUDER=3\\nSM_PRINT_FLOW_CALIBRATE EXTRUDER=3\\nM104 S0 T0 A0\\nM104 S0 T1 A0\\nM104 S0 T2 A0\\nM104 S0 T3 A0\\n\\n;==== \u9884\u6324\u51fa\u8017\u6750 =====\\nM104 T{initial_extruder} S{nozzle_temperature[initial_extruder]}\\nT{initial_extruder}\\nM109 T{initial_extruder} S{nozzle_temperature[initial_extruder]}\\nSM_PRINT_PREEXTRUDE_FILAMENT INDEX={initial_extruder}\\nM104 T{initial_extruder} S{nozzle_temperature[initial_extruder] - 90}\\n\\n;===== \u7c97\u56de\u96f6 =================\\nT{initial_extruder}\\nM106 S255\\nM106 P2 S0\\nMOVE_TO_DISCARD_FILAMENT_POSITION\\nM109 T{initial_extruder} S{nozzle_temperature[initial_extruder] - 90}\\nROUGHLY_CLEAN_NOZZLE_WITH_DISCARD\\nMOVE_TO_XY_IDLE_POSITION_EXTRUDER\\nM107\\nG28 Z I140 J140\\n\\n;===== \u68c0\u6d4b\u94a2\u677f =================\\nM107\\nDETECT_BED_PLATE\\n\\n;===== \u6df1\u5ea6\u6e05\u6d01\u55b7\u5634 =================\\nM106 S255\\nG90\\nG0 Z5 F10000\\nMOVE_TO_DISCARD_FILAMENT_POSITION\\nM109 S{nozzle_temperature[initial_extruder] - 50}\\nROUGHLY_CLEAN_NOZZLE\\nMOVE_TO_XY_IDLE_POSITION_EXTRUDER\\nFINELY_CLEAN_NOZZLE_STAGE_1\\nM104 S{nozzle_temperature[initial_extruder] - 90}\\nG0 Z5 F10000\\nMOVE_TO_DISCARD_FILAMENT_POSITION\\nROUGHLY_CLEAN_NOZZLE\\nMOVE_TO_XY_IDLE_POSITION_EXTRUDER\\nFINELY_CLEAN_NOZZLE_STAGE_2\\n\\n;===== \u7cbe\u56de\u96f6 =================\\nM106 S255\\nM109 S{nozzle_temperature[initial_extruder] - 90}\\nM190 S{bed_temperature_initial_layer_single}\\nM107 P2\\nG90\\nG0 Z5 F10000\\nWAIT_CHAMBER_TEMP TIMEOUT=180\\nM107\\n{if curr_bed_type==\\\"High Temp Plate\\\"}                                                                                                                                                                                                               \\nG28 Z Z_OFFSET -0.07                                                                                                                                                                                                                                    \\n{elsif curr_bed_type==\\\"Graphic Effect Plate\\\"}                                                                                                                                                                                                          \\nG28 Z Z_OFFSET -0.07                                                                                                                                                                                                                                     \\n{else}                                                                                                                                                                                                               \\nG28 Z                                                                                                                                                                                                                                                                                                                                                                                                                                                                          \\n{endif} \\n\\n\\n;===== \u70ed\u5e8a\u8c03\u5e73 =================\\nM107\\n{if curr_bed_type==\\\"Smooth PEI Plate\\\"}                                                                                                                                                                                                               \\nBED_MESH_CALIBRATE PROBE_COUNT=11,11 Z_OFFSET=-0.07                                                                                                                                                                                                                                  \\n{elsif curr_bed_type==\\\"Graphic Effect Plate\\\"}                                                                                                                                                                                                          \\nBED_MESH_CALIBRATE PROBE_COUNT=11,11 Z_OFFSET=-0.07                                                                                                                                                                                                                                    \\n{else}                                                                                                                                                                                                               \\nBED_MESH_CALIBRATE PROBE_COUNT=11,11                                                                                                                                                                                                                                                                                                                                                                                                                                                                         \\n{endif} \\n\\n\\n;===== \u753b\u8d77\u59cb\u7ebf =================\\nG90\\nG1 Z1.5\\nG0 X85 Y1 Z2 F18000\\nM109 S{nozzle_temperature_initial_layer[initial_extruder]}\\nG1 Z0.2\\nM83\\nG1 X185 E15 F360\\nG1 Z1.5\\n\\nG90\\nM106 S0",
    "machine_tool_change_time": "5",
    "machine_unload_filament_time": "0",
    "make_overhang_printable": "0",
    "make_overhang_printable_angle": "55",
    "make_overhang_printable_hole_size": "0",
    "manual_filament_change": "0",
    "max_bridge_length": "10",
    "max_layer_height": ["0.32", "0.32", "0.32", "0.32"],
    "max_resonance_avoidance_speed": "120",
    "max_travel_detour_distance": "0",
    "max_volumetric_extrusion_rate_slope": "0",
    "max_volumetric_extrusion_rate_slope_segment_length": "3",
    "min_bead_width": "85%",
    "min_feature_size": "25%",
    "min_layer_height": ["0.08", "0.08", "0.08", "0.08"],
    "min_length_factor": "0.5",
    "min_resonance_avoidance_speed": "70",
    "min_skirt_length": "0",
    "min_width_top_surface": "200%",
    "minimum_sparse_infill_area": "15",
    "mmu_segmented_region_interlocking_depth": "0",
    "mmu_segmented_region_max_width": "0",
    "name": "project_settings",
    "notes": "",
    "nozzle_diameter": ["0.4", "0.4", "0.4", "0.4"],
    "nozzle_height": "2.5",
    "nozzle_hrc": "0",
    "nozzle_temperature": ["235", "220", "255", "220"],
    "nozzle_temperature_initial_layer": ["235", "220", "255", "220"],
    "nozzle_temperature_range_high": ["250", "240", "270", "240"],
    "nozzle_temperature_range_low": ["200", "190", "240", "190"],
    "nozzle_type": "hardened_steel",
    "nozzle_volume": "143",
    "only_one_wall_first_layer": "0",
    "only_one_wall_top": "1",
    "ooze_prevention": "1",
    "other_layers_print_sequence": ["0"],
    "other_layers_print_sequence_nums": "0",
    "outer_wall_acceleration": "5000",
    "outer_wall_jerk": "9",
    "outer_wall_line_width": "0.42",
    "outer_wall_speed": ["200", "500"],
    "overhang_1_4_speed": "0",
    "overhang_2_4_speed": "50",
    "overhang_3_4_speed": "30",
    "overhang_4_4_speed": "10",
    "overhang_fan_speed": ["100", "100", "100", "100"],
    "overhang_fan_threshold": ["95%", "50%", "10%", "50%"],
    "overhang_reverse": "0",
    "overhang_reverse_internal_only": "0",
    "overhang_reverse_threshold": "50%",
    "parking_pos_retraction": "92",
    "pellet_flow_coefficient": ["0.4157", "0.4157", "0.4157", "0.4157"],
    "pellet_modded_printer": "0",
    "post_process": [],
    "precise_outer_wall": "0",
    "precise_z_height": "0",
    "preferred_orientation": "0",
    "preheat_steps": "1",
    "preheat_time": "30",
    "pressure_advance": ["0.15", "0.02", "0.02", "0.02"],
    "prime_tower_brim_width": "5",
    "prime_tower_width": "30",
    "prime_volume": "45",
    "print_compatible_printers": ["Snapmaker U1 (0.4 nozzle)"],
    "print_flow_ratio": "1",
    "print_host": "",
    "print_order": "default",
    "print_sequence": "by layer",
    "print_settings_id": "0.20mm Standard @Snapmaker U1 (0.4 nozzle)",
    "printable_area": ["0.5x1", "270.5x1", "270.5x271", "0.5x271"],
    "printable_height": "270.05",
    "printer_model": "Snapmaker U1",
    "printer_notes": "",
    "printer_settings_id": "Snapmaker U1 (0.4 nozzle)",
    "printer_structure": "undefine",
    "printer_technology": "FFF",
    "printer_variant": "0.4",
    "printhost_authorization_type": "key",
    "printhost_ssl_ignore_revoke": "0",
    "printing_by_object_gcode": "",
    "purge_in_prime_tower": "0",
    "raft_contact_distance": "0.1",
    "raft_expansion": "1.5",
    "raft_first_layer_density": "90%",
    "raft_first_layer_expansion": "2",
    "raft_layers": "0",
    "ramming_line_width_ratio": "2",
    "ramming_pressure_advance_value": "0.02",
    "reduce_crossing_wall": "0",
    "reduce_fan_stop_start_freq": ["1", "1", "1", "1"],
    "reduce_infill_retraction": "1",
    "required_nozzle_HRC": ["3", "0", "40", "0"],
    "resolution": "0.012",
    "resonance_avoidance": "0",
    "retract_before_wipe": ["0%", "0%", "0%", "0%"],
    "retract_length_toolchange": ["10", "10", "10", "10"],
    "retract_lift_above": ["0", "0", "0", "0"],
    "retract_lift_below": ["269", "269", "269", "269"],
    "retract_lift_enforce": ["All Surfaces", "All Surfaces", "All Surfaces", "All Surfaces"],
    "retract_restart_extra": ["0", "0", "0", "0"],
    "retract_restart_extra_toolchange": ["0", "0", "0", "0"],
    "retract_when_changing_layer": ["1", "1", "1", "1"],
    "retraction_distances_when_cut": ["18", "18", "18", "18"],
    "retraction_length": ["1.5", "1.5", "1.5", "1.5"],
    "retraction_minimum_travel": ["1", "1", "1", "1"],
    "retraction_speed": ["30", "30", "30", "30"],
    "role_based_wipe_speed": "1",
    "scan_first_layer": "0",
    "scarf_angle_threshold": "155",
    "scarf_joint_flow_ratio": "1",
    "scarf_joint_speed": "100%",
    "scarf_overhang_threshold": "40%",
    "seam_gap": "15%",
    "seam_position": "aligned",
    "seam_slope_conditional": "0",
    "seam_slope_entire_loop": "0",
    "seam_slope_inner_walls": "0",
    "seam_slope_min_length": "20",
    "seam_slope_start_height": "0",
    "seam_slope_steps": "10",
    "seam_slope_type": "none",
    "silent_mode": "0",
    "single_extruder_multi_material": "0",
    "single_extruder_multi_material_priming": "0",
    "single_loop_draft_shield": "0",
    "skeleton_infill_density": "25%",
    "skeleton_infill_line_width": "100%",
    "skin_infill_density": "25%",
    "skin_infill_depth": "2",
    "skin_infill_line_width": "100%",
    "skirt_distance": "2",
    "skirt_height": "1",
    "skirt_loops": "0",
    "skirt_speed": "50",
    "skirt_start_angle": "-135",
    "skirt_type": "combined",
    "slice_closing_radius": "0.049",
    "slicing_mode": "regular",
    "slow_down_for_layer_cooling": ["1", "1", "1", "1"],
    "slow_down_layer_time": ["8", "4", "6", "4"],
    "slow_down_layers": "0",
    "slow_down_min_speed": ["10", "20", "10", "20"],
    "slowdown_for_curled_perimeters": "0",
    "small_area_infill_flow_compensation": "0",
    "small_area_infill_flow_compensation_model": [],
    "small_perimeter_speed": "50%",
    "small_perimeter_threshold": "0",
    "solid_infill_direction": "45",
    "solid_infill_filament": "1",
    "solid_infill_rotate_template": "",
    "sparse_infill_acceleration": "100%",
    "sparse_infill_density": "25%",
    "sparse_infill_filament": "1",
    "sparse_infill_line_width": "0.45",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_rotate_template": "",
    "sparse_infill_speed": ["270", "600"],
    "spiral_finishing_flow_ratio": "0",
    "spiral_mode": "0",
    "spiral_mode_max_xy_smoothing": "200%",
    "spiral_mode_smooth": "0",
    "spiral_starting_flow_ratio": "0",
    "staggered_inner_seams": "0",
    "standby_temperature_delta": "-150",
    "start_end_points": ["30x-3", "54x245"],
    "supertack_plate_temp": ["0", "40", "0", "40"],
    "supertack_plate_temp_initial_layer": ["0", "40", "0", "40"],
    "support_air_filtration": "1",
    "support_angle": "0",
    "support_base_pattern": "default",
    "support_base_pattern_spacing": "2.5",
    "support_bottom_interface_spacing": "0.5",
    "support_bottom_z_distance": "0.2",
    "support_chamber_temp_control": "1",
    "support_critical_regions_only": "0",
    "support_expansion": "0",
    "support_filament": "0",
    "support_interface_bottom_layers": "2",
    "support_interface_filament": "2",
    "support_interface_loop_pattern": "0",
    "support_interface_not_for_body": "1",
    "support_interface_pattern": "auto",
    "support_interface_spacing": "0",
    "support_interface_speed": "80",
    "support_interface_top_layers": "2",
    "support_ironing": "0",
    "support_ironing_flow": "10%",
    "support_ironing_pattern": "rectilinear",
    "support_ironing_spacing": "0.1",
    "support_line_width": "0.42",
    "support_material_interface_fan_speed": ["-1", "-1", "-1", "-1"],
    "support_multi_bed_types": "0",
    "support_object_first_layer_gap": "0.2",
    "support_object_xy_distance": "0.35",
    "support_on_build_plate_only": "0",
    "support_remove_small_overhang": "1",
    "support_speed": "150",
    "support_style": "default",
    "support_threshold_angle": "30",
    "support_threshold_overlap": "50%",
    "support_top_z_distance": "0",
    "support_type": "tree(auto)",
    "symmetric_infill_y_axis": "0",
    "temperature_vitrification": ["30", "45", "70", "45"],
    "template_custom_gcode": "",
    "textured_cool_plate_temp": ["40", "40", "40", "40"],
    "textured_cool_plate_temp_initial_layer": ["40", "40", "40", "40"],
    "textured_plate_temp": ["40", "65", "80", "65"],
    "textured_plate_temp_initial_layer": ["40", "65", "80", "65"],
    "thick_bridges": "0",
    "thick_internal_bridges": "1",
    "thumbnails": "48x48/PNG, 300x300/PNG",
    "thumbnails_format": "PNG",
    "time_cost": "0",
    "time_lapse_gcode": "",
    "timelapse_type": "0",
    "tool_change_temprature_wait": "0",
    "top_bottom_infill_wall_overlap": "25%",
    "top_shell_layers": "5",
    "top_shell_thickness": "1.0",
    "top_solid_infill_flow_ratio": "1",
    "top_surface_acceleration": "2000",
    "top_surface_density": "100%",
    "top_surface_jerk": "9",
    "top_surface_line_width": "0.42",
    "top_surface_pattern": "monotonicline",
    "top_surface_speed": "200",
    "travel_acceleration": "10000",
    "travel_jerk": "12",
    "travel_slope": ["3", "3", "3", "3"],
    "travel_speed": "500",
    "travel_speed_z": "0",
    "tree_support_adaptive_layer_height": "1",
    "tree_support_angle_slow": "25",
    "tree_support_auto_brim": "1",
    "tree_support_branch_angle": "45",
    "tree_support_branch_angle_organic": "45",
    "tree_support_branch_diameter": "2",
    "tree_support_branch_diameter_angle": "5",
    "tree_support_branch_diameter_organic": "2",
    "tree_support_branch_distance": "5",
    "tree_support_branch_distance_organic": "1",
    "tree_support_brim_width": "3",
    "tree_support_tip_diameter": "0.8",
    "tree_support_top_rate": "30%",
    "tree_support_wall_count": "0",
    "upward_compatible_machine": [],
    "use_firmware_retraction": "0",
    "use_relative_e_distances": "1",
    "version": "2.2.0.4",
    "wall_direction": "auto",
    "wall_distribution_count": "1",
    "wall_filament": "1",
    "wall_generator": "classic",
    "wall_loops": "4",
    "wall_sequence": "inner wall/outer wall",
    "wall_transition_angle": "10",
    "wall_transition_filter_deviation": "25%",
    "wall_transition_length": "100%",
    "wipe": ["1", "1", "1", "1"],
    "wipe_before_external_loop": "0",
    "wipe_distance": ["2", "2", "2", "2"],
    "wipe_on_loops": "0",
    "wipe_speed": "50",
    "wipe_tower_bridging": "10",
    "wipe_tower_cone_angle": "15",
    "wipe_tower_extra_flow": "100%",
    "wipe_tower_extra_rib_length": "8",
    "wipe_tower_extra_spacing": "120%",
    "wipe_tower_filament": "0",
    "wipe_tower_fillet_wall": "1",
    "wipe_tower_max_purge_speed": "90",
    "wipe_tower_no_sparse_layers": "0",
    "wipe_tower_rib_width": "8",
    "wipe_tower_rotation_angle": "0",
    "wipe_tower_wall_type": "rib",
    "wipe_tower_x": ["13"],
    "wipe_tower_y": ["211"],
    "wiping_volumes_extruders": ["70", "70", "70", "70", "70", "70", "70", "70", "70", "70"],
    "xy_contour_compensation": "0",
    "xy_hole_compensation": "0",
    "z_hop": ["0.4", "0.4", "0.4", "0.4"],
    "z_hop_types": ["Auto Lift", "Auto Lift", "Auto Lift", "Auto Lift"],
    "z_hop_when_prime": ["0", "0", "0", "0"],
    "z_offset": "0",
}


def _euler_matrix(rx_deg: float, ry_deg: float, rz_deg: float) -> np.ndarray:
    """Build a 4x4 homogeneous rotation matrix for XYZ extrinsic rotations."""
    mat = np.eye(4)
    if rx_deg:
        mat = trimesh.transformations.rotation_matrix(np.radians(rx_deg), [1, 0, 0]) @ mat
    if ry_deg:
        mat = trimesh.transformations.rotation_matrix(np.radians(ry_deg), [0, 1, 0]) @ mat
    if rz_deg:
        mat = trimesh.transformations.rotation_matrix(np.radians(rz_deg), [0, 0, 1]) @ mat
    return mat


def load_oriented_mesh(
    stl_name: str,
    rx_deg: float,
    ry_deg: float,
    rz_deg: float,
    cache: dict[tuple[str, float, float, float], PreparedMesh],
) -> PreparedMesh:
    """Load an STL mesh, orient it, and center its bounding box at the origin."""
    key = (stl_name, float(rx_deg), float(ry_deg), float(rz_deg))
    if key in cache:
        return cache[key]

    stl_path = STL_DIR / f"{stl_name}.stl"
    if not stl_path.exists():
        raise FileNotFoundError(f"Missing STL file: {stl_path}")

    mesh = trimesh.load(str(stl_path), force="mesh")
    if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces) == 0:
        raise ValueError(f"Invalid mesh in {stl_path}")

    rot = _euler_matrix(rx_deg, ry_deg, rz_deg)
    mesh = mesh.copy()
    mesh.apply_transform(rot)

    bounds = mesh.bounds
    center = 0.5 * (bounds[0] + bounds[1])
    mesh.apply_translation(-center)

    extents = mesh.extents.copy()
    z_half = float(extents[2] * 0.5)
    prepared = PreparedMesh(
        key=key,
        mesh=mesh,
        extents=extents,
        z_half=z_half,
        face_count=int(len(mesh.faces)),
    )
    cache[key] = prepared
    return prepared


def _try_maxrects_pack(
    items: list[tuple[PartSpec, int, PreparedMesh, bool]],
    usable_w: float,
    usable_d: float,
    gap: float,
) -> list[tuple[PartSpec, int, PreparedMesh, bool, float, float]] | None:
    """2D Bottom-Left free-rectangle packer inside (usable_w x usable_d) with exact gap."""
    # Free rectangles represent valid placement zones; each placed item expands by +gap
    # on its +X and +Y sides (so total box is (w+gap, d+gap) inside (usable_w+gap, usable_d+gap)).
    free_rects: list[tuple[float, float, float, float]] = [
        (0.0, 0.0, usable_w + gap, usable_d + gap)
    ]
    placed: list[tuple[PartSpec, int, PreparedMesh, bool, float, float]] = []

    def _prune_rects(rects: list[tuple[float, float, float, float]]) -> list[tuple[float, float, float, float]]:
        kept: list[tuple[float, float, float, float]] = []
        for i, a in enumerate(rects):
            if a[2] <= 1e-6 or a[3] <= 1e-6:
                continue
            contained = False
            for j, b in enumerate(rects):
                if i != j and (
                    a[0] >= b[0] - 1e-6
                    and a[1] >= b[1] - 1e-6
                    and a[0] + a[2] <= b[0] + b[2] + 1e-6
                    and a[1] + a[3] <= b[1] + b[3] + 1e-6
                ):
                    contained = True
                    break
            if not contained:
                kept.append(a)
        return kept

    for part, inst_idx, prep, allow_rot in items:
        orientations = [False, True] if allow_rot else [False]
        best_choice: tuple[float, float, float, float, bool, float, float] | None = None
        for rot90 in orientations:
            w = float(prep.extents[1] if rot90 else prep.extents[0])
            d = float(prep.extents[0] if rot90 else prep.extents[1])
            bw = w + gap
            bd = d + gap
            for rx, ry, rw, rd in free_rects:
                if bw <= rw + 1e-6 and bd <= rd + 1e-6:
                    score = (ry, rx, rw * rd - bw * bd)
                    if best_choice is None or score < (best_choice[0], best_choice[1], best_choice[2]):
                        best_choice = (ry, rx, rw * rd - bw * bd, rx, rot90, w, d)
        if best_choice is None:
            return None

        py, px, _, _, rot90, w, d = best_choice
        bw = w + gap
        bd = d + gap
        placed.append((part, inst_idx, prep, rot90, px + 0.5 * w, py + 0.5 * d))

        new_rects: list[tuple[float, float, float, float]] = []
        for rx, ry, rw, rd in free_rects:
            # No overlap with placed [px, px+bw] x [py, py+bd]
            if px >= rx + rw - 1e-6 or px + bw <= rx + 1e-6 or py >= ry + rd - 1e-6 or py + bd <= ry + 1e-6:
                new_rects.append((rx, ry, rw, rd))
                continue
            if px > rx + 1e-6:
                new_rects.append((rx, ry, px - rx, rd))
            if px + bw < rx + rw - 1e-6:
                new_rects.append((px + bw, ry, (rx + rw) - (px + bw), rd))
            if py > ry + 1e-6:
                new_rects.append((rx, ry, rw, py - ry))
            if py + bd < ry + rd - 1e-6:
                new_rects.append((rx, py + bd, rw, (ry + rd) - (py + bd)))
        free_rects = _prune_rects(new_rects)

    return placed


def pack_plate(
    plate: PlateSpec,
    printer: PrinterSpec,
    mesh_cache: dict[tuple[str, float, float, float], PreparedMesh],
) -> list[PlacedItem]:
    """Orient and pack all part instances on a plate, asserting zero overlaps and bounds."""
    bed_x0, bed_y0 = printer.bed_origin
    bed_w, bed_d = printer.bed_size

    fixed_items: list[PlacedItem] = []
    free_specs: list[tuple[PartSpec, int, PreparedMesh]] = []

    for part in plate.parts:
        prep = load_oriented_mesh(part.stl_name, part.rx_deg, part.ry_deg, part.rz_deg, mesh_cache)
        for inst_idx in range(part.qty):
            if part.fixed_center is not None:
                cx, cy = part.fixed_center
                z_min = float(prep.mesh.bounds[0][2] + prep.z_half)
                fixed_items.append(
                    PlacedItem(
                        part=part,
                        instance_idx=inst_idx,
                        mesh_key=prep.key,
                        rz_pack_deg=0.0,
                        cx=cx,
                        cy=cy,
                        cz=prep.z_half,
                        ext_x=float(prep.extents[0]),
                        ext_y=float(prep.extents[1]),
                        ext_z=float(prep.extents[2]),
                        z_min_world=z_min,
                    )
                )
            else:
                free_specs.append((part, inst_idx, prep))

    placed_all: list[PlacedItem] = list(fixed_items)

    if free_specs:
        if fixed_items:
            raise ValueError(f"Plate {plate.name}: mixing fixed and free items is unsupported")

        margin = max(p.min_bed_margin_mm for p, _, _ in free_specs)
        usable_w = bed_w - 2.0 * margin
        usable_d = bed_d - 2.0 * margin

        # Sort largest footprint / longest edge first, then try MaxRects with/without Z-90 rotation
        free_specs.sort(
            key=lambda it: (
                -max(float(it[2].extents[0]), float(it[2].extents[1])),
                -float(it[2].extents[0] * it[2].extents[1]),
                it[0].stl_name,
                it[1],
            )
        )

        best_layout: list[tuple[PartSpec, int, PreparedMesh, bool, float, float]] | None = None
        best_area = float("inf")
        for gap in (16.0, 14.0, PACK_GAP_MM, 10.0, 8.5):
            for allow_any_rot in (False, True):
                cand = [(p, i, m, allow_any_rot and p.allow_z_rot90) for p, i, m in free_specs]
                res = _try_maxrects_pack(cand, usable_w, usable_d, gap)
                if res is None:
                    continue
                max_x = max(cx + 0.5 * (m.extents[1] if r else m.extents[0]) for _, _, m, r, cx, _ in res)
                max_y = max(cy + 0.5 * (m.extents[0] if r else m.extents[1]) for _, _, m, r, _, cy in res)
                score = max_x * max_y
                if score < best_area:
                    best_area = score
                    best_layout = res
            if best_layout is not None:
                break

        if best_layout is None:
            raise RuntimeError(f"Plate {plate.name}: parts do not fit inside {bed_w}x{bed_d} bed")

        # Center the packed group inside the build plate
        group_max_x = max(cx + 0.5 * (m.extents[1] if r else m.extents[0]) for _, _, m, r, cx, _ in best_layout)
        group_max_y = max(cy + 0.5 * (m.extents[0] if r else m.extents[1]) for _, _, m, r, _, cy in best_layout)
        shift_x = bed_x0 + 0.5 * (bed_w - group_max_x)
        shift_y = bed_y0 + 0.5 * (bed_d - group_max_y)

        for part, inst_idx, prep, rot90, cx, cy in best_layout:
            rz_pack = 90.0 if rot90 else 0.0
            ext_x = float(prep.extents[1] if rot90 else prep.extents[0])
            ext_y = float(prep.extents[0] if rot90 else prep.extents[1])
            ext_z = float(prep.extents[2])
            z_min = float(prep.mesh.bounds[0][2] + prep.z_half)
            placed_all.append(
                PlacedItem(
                    part=part,
                    instance_idx=inst_idx,
                    mesh_key=(part.stl_name, part.rx_deg, part.ry_deg, part.rz_deg),
                    rz_pack_deg=rz_pack,
                    cx=cx + shift_x,
                    cy=cy + shift_y,
                    cz=prep.z_half,
                    ext_x=ext_x,
                    ext_y=ext_y,
                    ext_z=ext_z,
                    z_min_world=z_min,
                )
            )

    # Strict verification assertions
    for item in placed_all:
        assert abs(item.z_min_world) < 1e-5, f"{plate.name}/{item.part.stl_name}: z_min={item.z_min_world}"
        assert item.ext_z <= printer.max_z + 1e-5, f"{plate.name}/{item.part.stl_name}: z_max={item.ext_z} > {printer.max_z}"
        xmin = item.cx - 0.5 * item.ext_x
        xmax = item.cx + 0.5 * item.ext_x
        ymin = item.cy - 0.5 * item.ext_y
        ymax = item.cy + 0.5 * item.ext_y
        m = item.part.min_bed_margin_mm
        assert xmin >= bed_x0 + m - 1e-5, f"{plate.name}/{item.part.stl_name}: xmin={xmin:.2f} < {bed_x0 + m}"
        assert xmax <= bed_x0 + bed_w - m + 1e-5, f"{plate.name}/{item.part.stl_name}: xmax={xmax:.2f} > {bed_x0 + bed_w - m}"
        assert ymin >= bed_y0 + m - 1e-5, f"{plate.name}/{item.part.stl_name}: ymin={ymin:.2f} < {bed_y0 + m}"
        assert ymax <= bed_y0 + bed_d - m + 1e-5, f"{plate.name}/{item.part.stl_name}: ymax={ymax:.2f} > {bed_y0 + bed_d - m}"

    for i in range(len(placed_all)):
        a = placed_all[i]
        ax0, ax1 = a.cx - 0.5 * a.ext_x, a.cx + 0.5 * a.ext_x
        ay0, ay1 = a.cy - 0.5 * a.ext_y, a.cy + 0.5 * a.ext_y
        for j in range(i + 1, len(placed_all)):
            b = placed_all[j]
            bx0, bx1 = b.cx - 0.5 * b.ext_x, b.cx + 0.5 * b.ext_x
            by0, by1 = b.cy - 0.5 * b.ext_y, b.cy + 0.5 * b.ext_y
            gap_x = max(0.0, bx0 - ax1, ax0 - bx1)
            gap_y = max(0.0, by0 - ay1, ay0 - by1)
            sep = max(gap_x, gap_y)
            assert sep >= MIN_PART_GAP_MM - 1e-5, (
                f"{plate.name}: {a.part.stl_name}#{a.instance_idx} and "
                f"{b.part.stl_name}#{b.instance_idx} separation {sep:.2f} < {MIN_PART_GAP_MM}"
            )

    return placed_all


def _mesh_to_model_xml(mesh_obj_id: int, mesh_uuid: str, mesh: trimesh.Trimesh) -> str:
    """Serialize a Trimesh object to a Bambu/Orca 3D/Objects/object_*.model XML string."""
    verts = "\n".join(
        f'     <vertex x="{v[0]:.6f}" y="{v[1]:.6f}" z="{v[2]:.6f}"/>'
        for v in mesh.vertices
    )
    tris = "\n".join(
        f'     <triangle v1="{int(f[0])}" v2="{int(f[1])}" v3="{int(f[2])}"/>'
        for f in mesh.faces
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        " <resources>\n"
        f'  <object id="{mesh_obj_id}" p:UUID="{mesh_uuid}" type="model">\n'
        "   <mesh>\n"
        "    <vertices>\n"
        f"{verts}\n"
        "    </vertices>\n"
        "    <triangles>\n"
        f"{tris}\n"
        "    </triangles>\n"
        "   </mesh>\n"
        "  </object>\n"
        " </resources>\n"
        "</model>\n"
    )


def _deterministic_uuid(seed: str) -> str:
    """Return a deterministic UUIDv5 string for reproducible 3MF builds."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"heavy-sim-cockpit/{seed}"))


def _transform_str(rz_deg: float, tx: float, ty: float, tz: float) -> str:
    """Format a 3MF 3x4 row-major affine transform string (rotation Z + translation)."""
    if abs(rz_deg) < 1e-6:
        return f"1 0 0 0 1 0 0 0 1 {tx:.6f} {ty:.6f} {tz:.6f}"
    rad = np.radians(rz_deg)
    c = float(np.cos(rad))
    s = float(np.sin(rad))
    return f"{c:.6f} {s:.6f} 0 {-s:.6f} {c:.6f} 0 0 0 1 {tx:.6f} {ty:.6f} {tz:.6f}"


def build_3mf(printer: PrinterSpec, plates: tuple[PlateSpec, ...]) -> list[tuple[str, list[PlacedItem]]]:
    """Pack all plates and write a clean multi-plate .3mf archive."""
    mesh_cache: dict[tuple[str, float, float, float], PreparedMesh] = {}
    packed_plates: list[tuple[str, list[PlacedItem]]] = []

    for plate in plates:
        placed = pack_plate(plate, printer, mesh_cache)
        packed_plates.append((plate.name, placed))

    # Map unique (stl_name, rx, ry, rz, rz_pack_deg) meshes to object model files
    # Note: we apply rz_pack_deg directly into the build transform so each (stl, rx, ry, rz)
    # shares one object_*.model file!
    model_files: dict[tuple[str, float, float, float], tuple[int, str, PreparedMesh]] = {}
    next_mesh_id = 1
    for key, prep in mesh_cache.items():
        model_files[key] = (next_mesh_id, f"/3D/Objects/object_{next_mesh_id}.model", prep)
        next_mesh_id += 1

    # Assign unique top-level object IDs in 3D/3dmodel.model and part IDs in model_settings.config
    next_obj_id = next_mesh_id + 10
    next_part_id = 1
    identify_counter = 100

    resource_xml_lines: list[str] = []
    build_xml_lines: list[str] = []
    ms_objects_xml: list[str] = []
    ms_plates_xml: list[str] = []
    ms_assemble_xml: list[str] = []
    filament_seq: dict[str, object] = {}

    spx, spy = printer.plate_spacing

    for p_idx, (plate_name, items) in enumerate(packed_plates):
        col = p_idx % printer.grid_cols
        row = p_idx // printer.grid_cols
        plate_ox = col * spx
        plate_oy = -row * spy

        plate_instances_xml: list[str] = []

        for item in items:
            obj_id = next_obj_id
            next_obj_id += 1
            part_id = next_part_id
            next_part_id += 1
            identify_counter += 1

            mesh_id, mesh_rel_path, prep = model_files[item.mesh_key]
            comp_uuid = _deterministic_uuid(f"{printer.key}/comp/{obj_id}")
            obj_uuid = _deterministic_uuid(f"{printer.key}/obj/{obj_id}")
            item_uuid = _deterministic_uuid(f"{printer.key}/item/{obj_id}")

            resource_xml_lines.append(
                f'  <object id="{obj_id}" p:UUID="{obj_uuid}" type="model">\n'
                "   <components>\n"
                f'    <component p:path="{mesh_rel_path}" objectid="{mesh_id}" '
                f'p:UUID="{comp_uuid}" transform="1 0 0 0 1 0 0 0 1 0 0 0" />\n'
                "   </components>\n"
                "  </object>"
            )

            wx = plate_ox + item.cx
            wy = plate_oy + item.cy
            wz = item.cz
            b_tf = _transform_str(item.rz_pack_deg, wx, wy, wz)
            build_xml_lines.append(
                f'  <item objectid="{obj_id}" p:UUID="{item_uuid}" '
                f'transform="{b_tf}" printable="1" />'
            )

            display_name = (
                f"{item.part.stl_name}_{item.instance_idx + 1}"
                if item.part.qty > 1
                else item.part.stl_name
            )
            override_lines = [
                f'    <metadata key="{escape(k)}" value="{escape(str(v))}"/>'
                for k, v in sorted(item.part.overrides.items())
            ]
            override_block = ("\n" + "\n".join(override_lines)) if override_lines else ""

            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n'
                f'    <metadata key="name" value="{escape(display_name)}"/>\n'
                f'    <metadata key="extruder" value="{item.part.extruder}"/>'
                f"{override_block}\n"
                f'    <metadata face_count="{prep.face_count}"/>\n'
                f'    <part id="{part_id}" subtype="normal_part">\n'
                f'      <metadata key="name" value="{escape(display_name)}"/>\n'
                '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                '      <metadata key="source_object_id" value="0"/>\n'
                '      <metadata key="source_volume_id" value="0"/>\n'
                '      <metadata key="source_offset_x" value="0"/>\n'
                '      <metadata key="source_offset_y" value="0"/>\n'
                '      <metadata key="source_offset_z" value="0"/>\n'
                f'      <mesh_stat face_count="{prep.face_count}" edges_fixed="0" '
                'degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                "    </part>\n"
                "  </object>"
            )

            plate_instances_xml.append(
                "    <model_instance>\n"
                f'      <metadata key="object_id" value="{obj_id}"/>\n'
                '      <metadata key="instance_id" value="0"/>\n'
                f'      <metadata key="identify_id" value="{identify_counter}"/>\n'
                "    </model_instance>"
            )

            a_tf = _transform_str(item.rz_pack_deg, 0.0, 0.0, wz)
            ms_assemble_xml.append(
                f'   <assemble_item object_id="{obj_id}" instance_id="0" '
                f'transform="{a_tf}" offset="0 0 0" />'
            )

        filament_maps = " ".join(["1"] * printer.filament_count)
        ms_plates_xml.append(
            "  <plate>\n"
            f'    <metadata key="plater_id" value="{p_idx + 1}"/>\n'
            f'    <metadata key="plater_name" value="{escape(plate_name)}"/>\n'
            '    <metadata key="locked" value="false"/>\n'
            '    <metadata key="filament_map_mode" value="Auto For Match"/>\n'
            f'    <metadata key="filament_maps" value="{filament_maps}"/>\n'
            + "\n".join(plate_instances_xml)
            + "\n  </plate>"
        )
        filament_seq[f"plate_{p_idx + 1}"] = {
            "nozzle_sequence": [],
            "optimal_assignment": [],
            "sequence": [],
        }

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n'
        "</Types>\n"
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" />\n'
        "</Relationships>\n"
    )

    model_rels_lines = [
        f' <Relationship Target="{rel_path}" Id="rel-{idx + 1}" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        for idx, (_, rel_path, _) in enumerate(sorted(model_files.values(), key=lambda x: x[0]))
    ]
    model_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(model_rels_lines)
        + "\n</Relationships>\n"
    )

    build_uuid = _deterministic_uuid(f"{printer.key}/build")
    main_model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'unit="millimeter" xml:lang="en-US" requiredextensions="p" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">\n'
        f' <metadata name="Application">{escape(printer.application)}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="Title">{escape(printer.title)}</metadata>\n'
        " <resources>\n"
        + "\n".join(resource_xml_lines)
        + "\n </resources>\n"
        f' <build p:UUID="{build_uuid}">\n'
        + "\n".join(build_xml_lines)
        + "\n </build>\n"
        "</model>\n"
    )

    model_settings_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<config>\n"
        + "\n".join(ms_objects_xml)
        + "\n"
        + "\n".join(ms_plates_xml)
        + "\n  <assemble>\n"
        + "\n".join(ms_assemble_xml)
        + "\n  </assemble>\n"
        "</config>\n"
    )

    slice_info_xml = (
        "<?xml version='1.0' encoding='utf-8'?>\n"
        "<config>\n"
        "  <header>\n"
        '    <header_item key="X-BBL-Client-Type" value="slicer" />\n'
        '    <header_item key="X-BBL-Client-Version" value="02.00.03.54" />\n'
        "  </header>\n"
        "</config>\n"
    )

    cut_info_xml = '<?xml version="1.0" encoding="utf-8"?>\n<objects/>\n'

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / printer.filename

    def _writestr_lf(zf: zipfile.ZipFile, arcname: str, text: str) -> None:
        info = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(info, text.replace("\r\n", "\n").encode("utf-8"))

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        _writestr_lf(zf, "[Content_Types].xml", content_types_xml)
        _writestr_lf(zf, "_rels/.rels", root_rels_xml)
        _writestr_lf(zf, "3D/_rels/3dmodel.model.rels", model_rels_xml)
        for mesh_id, rel_path, prep in sorted(model_files.values(), key=lambda x: x[0]):
            mesh_uuid = _deterministic_uuid(f"{printer.key}/mesh/{mesh_id}")
            _writestr_lf(zf, rel_path.lstrip("/"), _mesh_to_model_xml(mesh_id, mesh_uuid, prep.mesh))
        _writestr_lf(zf, "3D/3dmodel.model", main_model_xml)
        _writestr_lf(zf, "Metadata/model_settings.config", model_settings_xml)
        _writestr_lf(
            zf,
            "Metadata/project_settings.config",
            json.dumps(printer.project_settings, indent=4, sort_keys=True) + "\n",
        )
        _writestr_lf(zf, "Metadata/slice_info.config", slice_info_xml)
        _writestr_lf(zf, "Metadata/cut_information.xml", cut_info_xml)
        if printer.include_filament_sequence:
            _writestr_lf(
                zf,
                "Metadata/filament_sequence.json",
                json.dumps(filament_seq, separators=(",", ":")) + "\n",
            )

    return packed_plates


H3C_PLATES: tuple[PlateSpec, ...] = (
    PlateSpec(
        name="01_First_Fit_Tests_ASA-CF",
        parts=(
            PartSpec("tolerance_test_block", qty=1, extruder=1),
            PartSpec(
                "grip_fit_test_left",
                qty=1,
                extruder=1,
                overrides={
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "brim_type": "outer_only",
                    "brim_width": "5",
                },
            ),
        ),
    ),
    PlateSpec(
        name="02_Console_Housing_ASA-CF",
        parts=(
            PartSpec(
                "console_housing",
                qty=1,
                extruder=1,
                allow_z_rot90=False,
                fixed_center=(165.0, 160.0),
                min_bed_margin_mm=3.0,
                overrides={
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "brim_type": "outer_only",
                    "brim_width": "6",
                    "sparse_infill_density": "25%",
                    "wall_loops": "5",
                },
            ),
        ),
    ),
    PlateSpec(
        name="03_Console_Lid_and_Cradle_ASA-CF",
        parts=(
            PartSpec(
                "console_lid_housing",
                qty=1,
                rx_deg=180.0,
                extruder=1,
                overrides={"enable_support": "1", "support_type": "tree(auto)"},
            ),
            PartSpec("console_lid_back_cover", qty=1, extruder=1),
            PartSpec("console_7in_clamp_bar", qty=2, extruder=1),
            PartSpec("console_devkit_cradle", qty=1, extruder=1),
        ),
    ),
    PlateSpec(
        name="04_Console_Clamp_Rear_Knobs_ASA-CF",
        parts=(
            PartSpec("console_desk_edge_lip", qty=1, rx_deg=90.0, extruder=1),
            PartSpec("console_rear_io_plate", qty=1, rx_deg=-90.0, extruder=1),
            PartSpec("console_lever_knob", qty=2, ry_deg=90.0, extruder=1),
            PartSpec("console_cat_dial_knob", qty=1, extruder=1),
            PartSpec("console_ignition_wing_knob", qty=1, rx_deg=180.0, extruder=1),
            PartSpec("thumb_button_cap", qty=6, extruder=1),
        ),
    ),
    PlateSpec(
        name="05_Console_Faceplates_ASA-CF",
        parts=(
            PartSpec("console_faceplate_center", qty=1, extruder=1),
            PartSpec(
                "console_faceplate_left",
                qty=1,
                extruder=1,
                overrides={"enable_support": "1", "support_type": "tree(auto)"},
            ),
            PartSpec("console_faceplate_right", qty=1, extruder=1),
        ),
    ),
    PlateSpec(
        name="06_Gimbal_Bases_and_Covers_ASA-CF",
        parts=(
            PartSpec("gimbal_base_housing", qty=2, extruder=1),
            PartSpec(
                "gimbal_top_dust_cover",
                qty=2,
                rx_deg=180.0,
                extruder=1,
                overrides={"enable_support": "1", "support_type": "tree(auto)"},
            ),
            PartSpec("gimbal_wireless_port_plug", qty=2, extruder=1),
        ),
    ),
    PlateSpec(
        name="07_Cams_Arms_Frames_100pct_ASA-CF",
        parts=(
            PartSpec(
                "gimbal_outer_frame",
                qty=2,
                rx_deg=180.0,
                extruder=1,
                overrides={
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "sparse_infill_density": "100%",
                    "wall_loops": "6",
                },
            ),
            PartSpec(
                "cam_soft_center",
                qty=4,
                extruder=1,
                overrides={"sparse_infill_density": "100%", "wall_loops": "6"},
            ),
            PartSpec(
                "cam_linear_nocenter",
                qty=4,
                extruder=1,
                overrides={"sparse_infill_density": "100%", "wall_loops": "6"},
            ),
            PartSpec(
                "cam_arm",
                qty=4,
                extruder=1,
                overrides={"sparse_infill_density": "100%", "wall_loops": "6"},
            ),
            PartSpec(
                "index_trigger",
                qty=2,
                ry_deg=90.0,
                extruder=1,
                overrides={"sparse_infill_density": "100%", "wall_loops": "6"},
            ),
            PartSpec(
                "console_lever_arm",
                qty=2,
                ry_deg=90.0,
                extruder=1,
                overrides={"sparse_infill_density": "100%", "wall_loops": "6"},
            ),
        ),
    ),
    PlateSpec(
        name="08_Left_Grip_Shells_Opt_H3C_ASA-CF",
        parts=(
            PartSpec(
                "grip_left_front",
                qty=1,
                rx_deg=90.0,
                extruder=1,
                overrides={"enable_support": "1", "support_type": "tree(auto)"},
            ),
            PartSpec(
                "grip_left_back",
                qty=1,
                rx_deg=-90.0,
                extruder=1,
                overrides={"enable_support": "1", "support_type": "tree(auto)"},
            ),
        ),
    ),
    PlateSpec(
        name="09_Right_Grip_Shells_Opt_H3C_ASA-CF",
        parts=(
            PartSpec(
                "grip_right_front",
                qty=1,
                rx_deg=90.0,
                extruder=1,
                overrides={"enable_support": "1", "support_type": "tree(auto)"},
            ),
            PartSpec(
                "grip_right_back",
                qty=1,
                rx_deg=-90.0,
                extruder=1,
                overrides={"enable_support": "1", "support_type": "tree(auto)"},
            ),
        ),
    ),
    PlateSpec(
        name="10_ZeroSLS_Test_45deg_ABS_SKIP_IF_SLS",
        parts=(
            PartSpec(
                "gimbal_inner_yoke",
                qty=2,
                rx_deg=45.0,
                extruder=2,
                overrides={
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "sparse_infill_density": "100%",
                    "wall_loops": "6",
                },
            ),
            PartSpec(
                "cam_hub_coupler",
                qty=4,
                extruder=2,
                overrides={
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "sparse_infill_density": "100%",
                    "wall_loops": "6",
                },
            ),
            PartSpec(
                "thumb_roller_wheel",
                qty=4,
                extruder=2,
                overrides={
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "sparse_infill_density": "100%",
                    "wall_loops": "6",
                },
            ),
            PartSpec(
                "gimbal_magnet_shaft_stub",
                qty=4,
                extruder=2,
                overrides={
                    "enable_support": "1",
                    "support_type": "tree(auto)",
                    "sparse_infill_density": "100%",
                    "wall_loops": "6",
                },
            ),
        ),
    ),
    PlateSpec(
        name="11_Wireless_Battery_Dongle_Opt_ASA-CF",
        parts=(
            PartSpec("battery_holster_21700", qty=2, extruder=1),
            PartSpec("battery_holster_lid", qty=2, rx_deg=180.0, extruder=1),
            PartSpec("battery_mount_4040_clip", qty=2, extruder=1),
            PartSpec("usb_dongle_case_bottom", qty=1, extruder=1),
            PartSpec("usb_dongle_case_top", qty=1, rx_deg=180.0, extruder=1),
        ),
    ),
)

U1_TPU_PLA_OVERRIDES: dict[str, str] = {
    "enable_support": "1",
    "support_type": "tree(auto)",
    "support_interface_filament": "2",
    "support_top_z_distance": "0",
    "support_interface_spacing": "0",
    "support_interface_top_layers": "2",
    "wall_loops": "3",
    "sparse_infill_density": "15%",
}

U1_GRIP_PLA_OVERRIDES: dict[str, str] = {
    "enable_support": "1",
    "support_type": "tree(auto)",
    "support_interface_filament": "2",
    "support_top_z_distance": "0",
    "support_interface_spacing": "0",
    "support_interface_top_layers": "2",
    "wall_loops": "5",
    "sparse_infill_density": "25%",
}

U1_PLATES: tuple[PlateSpec, ...] = (
    PlateSpec(
        name="01_TPU_Comfort_Pads_T1_TPU_T2_PLA_Support",
        parts=(
            PartSpec(
                "grip_tpu_palm_pad_left",
                qty=1,
                rx_deg=-90.0,
                extruder=1,
                overrides=U1_TPU_PLA_OVERRIDES,
            ),
            PartSpec(
                "grip_tpu_palm_pad_right",
                qty=1,
                rx_deg=-90.0,
                extruder=1,
                overrides=U1_TPU_PLA_OVERRIDES,
            ),
            PartSpec(
                "grip_tpu_finger_pad_left",
                qty=1,
                rx_deg=90.0,
                extruder=1,
                overrides=U1_TPU_PLA_OVERRIDES,
            ),
            PartSpec(
                "grip_tpu_finger_pad_right",
                qty=1,
                rx_deg=90.0,
                extruder=1,
                overrides=U1_TPU_PLA_OVERRIDES,
            ),
        ),
    ),
    PlateSpec(
        name="02_Left_Grip_Shells_T3_PETGCF_T2_PLA_Support",
        parts=(
            PartSpec(
                "grip_left_front",
                qty=1,
                rx_deg=90.0,
                extruder=3,
                overrides=U1_GRIP_PLA_OVERRIDES,
            ),
            PartSpec(
                "grip_left_back",
                qty=1,
                rx_deg=-90.0,
                extruder=3,
                overrides=U1_GRIP_PLA_OVERRIDES,
            ),
        ),
    ),
    PlateSpec(
        name="03_Right_Grip_Shells_T3_PETGCF_T2_PLA_Support",
        parts=(
            PartSpec(
                "grip_right_front",
                qty=1,
                rx_deg=90.0,
                extruder=3,
                overrides=U1_GRIP_PLA_OVERRIDES,
            ),
            PartSpec(
                "grip_right_back",
                qty=1,
                rx_deg=-90.0,
                extruder=3,
                overrides=U1_GRIP_PLA_OVERRIDES,
            ),
        ),
    ),
)


def main() -> None:
    """Generate both multi-plate 3MF archives and print a verified summary."""
    printers = (
        (
            PrinterSpec(
                key="h3c",
                filename="H3C_HeavySim_Cockpit_1Set.3mf",
                title="Heavy-Sim Cockpit 1-Set (Bambu Lab H3C)",
                application="BambuStudio-02.00.03.54",
                bed_origin=(0.0, 0.0),
                bed_size=(330.0, 320.0),
                max_z=325.0,
                plate_spacing=(396.0, 384.0),
                grid_cols=4,
                filament_count=3,
                include_filament_sequence=True,
                project_settings=H3C_PROJECT_SETTINGS,
            ),
            H3C_PLATES,
        ),
        (
            PrinterSpec(
                key="u1",
                filename="U1_HeavySim_TPU_and_Grips_1Set.3mf",
                title="Heavy-Sim Cockpit TPU Pads & Grip Shells (Snapmaker U1)",
                application="OrcaSlicer-02.3.0",
                bed_origin=(0.5, 1.0),
                bed_size=(270.0, 270.0),
                max_z=270.05,
                plate_spacing=(324.0, 324.0),
                grid_cols=2,
                filament_count=4,
                include_filament_sequence=False,
                project_settings=U1_PROJECT_SETTINGS,
            ),
            U1_PLATES,
        ),
    )

    covered_stls: set[str] = set()
    for printer, plates in printers:
        packed = build_3mf(printer, plates)
        out_file = OUT_DIR / printer.filename
        total_instances = sum(len(items) for _, items in packed)
        print(f"Wrote {out_file} ({out_file.stat().st_size:,} bytes) — {len(packed)} plates, {total_instances} instances")
        for idx, (pname, items) in enumerate(packed, start=1):
            print(f"  Plate {idx:02d}: {pname} ({len(items)} instances)")
            for item in items:
                covered_stls.add(item.part.stl_name)
                print(
                    f"    - {item.part.stl_name}#{item.instance_idx + 1} "
                    f"rot=({item.part.rx_deg:g},{item.part.ry_deg:g},{item.part.rz_deg + item.rz_pack_deg:g}) "
                    f"pos=({item.cx:.2f},{item.cy:.2f}) "
                    f"ext=({item.ext_x:.2f}x{item.ext_y:.2f}x{item.ext_z:.2f}) "
                    f"z_min={item.z_min_world:.4f} ext={item.part.extruder}"
                )

    all_stls = {p.stem for p in STL_DIR.glob("*.stl")}
    missing = sorted(all_stls - covered_stls)
    print(f"STL coverage: {len(covered_stls)}/{len(all_stls)} (missing={missing})")
    if missing:
        raise RuntimeError(f"Missing STL files from plates: {missing}")


if __name__ == "__main__":
    main()
