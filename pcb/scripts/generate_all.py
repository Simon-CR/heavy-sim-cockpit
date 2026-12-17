"""Reproducible KiCad 10 generator + ERC/DRC validator + JLCPCB exporter for heavy-sim-cockpit."""

from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

from kicad_env import find_kicad_cli, find_kicad_share
from kicad_sexpr import Atom, FootprintLoader, SymbolLibraryCache, det_uuid
from pcb_router import KeepoutRect, PCBBuilder
from sch_builder import (
    ComponentSpec,
    SchematicBuilder,
    make_mt6701_symbol,
    make_sn74lv1t34_symbol,
    make_sw_spdt_shield_symbol,
)


# KiCad-to-JLCPCB LCSC tape-and-reel zero-orientation rotation & centroid offsets.
# Final Top CPL rotation = (kicad_pos_rot + offset_deg) % 360.0
# Optional dx_local_mm / dy_local_mm (default 0.0) shift KiCad footprint origin -> JLCPCB component centroid.
# Keyed by LCSC Part # with expected KiCad footprint validation and 3D-preview flag.
JLCPCB_ROTATION_OFFSETS: dict[str, dict[str, object]] = {
    # ICs & Active Semiconductors
    "C2856764": {
        "offset_deg": 270.0,
        "footprint": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        "verify_3d": True,
        "note": "MT6701CT-STD SOIC-8: KiCad Pin1 top-left -> JLCPCB/EIA-481 SOIC +270 deg",
    },
    "C7605": {
        "offset_deg": 270.0,
        "footprint": "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
        "verify_3d": True,
        "note": "PCF8574T SOIC-16W: KiCad Pin1 top-left -> JLCPCB/EIA-481 SOIC +270 deg",
    },
    "C424093": {
        "offset_deg": 270.0,
        "footprint": "Package_TO_SOT_SMD:SOT-23-5",
        "verify_3d": True,
        "note": "MCP73831T SOT-23-5: KiCad Pin1 top-left -> JLCPCB SOT-23-5 +270 deg",
    },
    "C51118": {
        "offset_deg": 270.0,
        "footprint": "Package_TO_SOT_SMD:SOT-23-5",
        "verify_3d": True,
        "note": "AP2112K-3.3 SOT-23-5: KiCad Pin1 top-left -> JLCPCB SOT-23-5 +270 deg",
    },
    "C100024": {
        "offset_deg": 270.0,
        "footprint": "Package_TO_SOT_SMD:SOT-23-5",
        "verify_3d": True,
        "note": "SN74LV1T34DBVR SOT-23-5: KiCad Pin1 top-left -> JLCPCB SOT-23-5 +270 deg",
    },
    "C2827654": {
        "offset_deg": 270.0,
        "footprint": "Package_TO_SOT_SMD:SOT-23-6",
        "verify_3d": True,
        "note": "Tech Public USBLC6-2SC6 SOT-23-6: KiCad Pin1 top-left -> JLCPCB SOT-23-6 +270 deg",
    },
    "C15127": {
        "offset_deg": 180.0,
        "footprint": "Package_TO_SOT_SMD:SOT-23",
        "verify_3d": True,
        "note": "AO3401A SOT-23-3: KiCad Pin3 right -> JLCPCB SOT-23-3 Pin3 left (+180 deg)",
    },
    "C2913201": {
        "offset_deg": 0.0,
        "dx_local_mm": 0.0,
        "dy_local_mm": 3.62,
        "footprint": "RF_Module:ESP32-S3-WROOM-1",
        "verify_3d": True,
        "note": "ESP32-S3-WROOM-1-N8R8: 0 deg baseline + +3.62mm local Y centroid fix (Mid Y=-8.6300mm, rot=180.00)",
    },
    # Diodes & LEDs
    "C8678": {
        "offset_deg": 0.0,
        "footprint": "Diode_SMD:D_SMA",
        "verify_3d": True,
        "note": "SS34 D_SMA: 0 deg matches JLCPCB SMA polarity (cathode band | LEFT V_SYS pad 1, anode + RIGHT VBUS pad 2)",
    },
    "C2286": {
        "offset_deg": 180.0,
        "footprint": "LED_SMD:LED_0603_1608Metric",
        "verify_3d": True,
        "note": "RED LED 0603: KiCad Cathode Pin1 left -> JLCPCB 0603 LED Cathode right (+180 deg)",
    },
    "C2290": {
        "offset_deg": 180.0,
        "footprint": "LED_SMD:LED_0603_1608Metric",
        "verify_3d": True,
        "note": "WHT LED 0603 (KENTO Basic): KiCad Cathode Pin1 left -> JLCPCB 0603 LED Cathode right (+180 deg)",
    },
    "C5380881": {
        "offset_deg": 0.0,
        "footprint": "LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
        "verify_3d": True,
        "note": "SK6812-B (OPSCO Optoelectronics, SMD5050-4P, zero MSL-5 baking fee): 0 deg visually verified dead-center in JLCPCB 2D preview with VDD on top-left Pad 1 & chamfered VSS/GND on bottom-right Pad 3",
    },
    # Connectors & Switches
    "C165948": {
        "offset_deg": 180.0,
        "footprint": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        "verify_3d": True,
        "note": "HRO TYPE-C-31-M-12: KiCad mouth +Y vs JLCPCB -Y (+180 deg); Economic SMT compliant",
    },
    "C225233": {
        "offset_deg": 0.0,
        "footprint": "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
        "verify_3d": True,
        "note": "CJT A2001WR-S-2P (JST-PH 2P 2.0mm horizontal SMD, exact S2B-PH-SM4-TB footprint): 0 deg outward mouth & pins verified in JLCPCB preview",
    },
    "C189893": {
        "offset_deg": 0.0,
        "footprint": "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
        "verify_3d": True,
        "note": "JST-GH 2P SM02B-GHS-TB: 0 deg outward mouth & Pin 1 match verified in JLCPCB 3D preview",
    },
    "C189896": {
        "offset_deg": 0.0,
        "footprint": "Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
        "verify_3d": True,
        "note": "JST-GH 5P SM05B-GHS-TB: 0 deg outward mouth & Pin 1 match verified in JLCPCB 3D preview",
    },
    "C18077724": {
        "offset_deg": 0.0,
        "footprint": "Connector_JST:JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal",
        "verify_3d": True,
        "note": "Bossie BX-GH1.25-8PWT (1.25mm 8P horizontal locking SMD): 0 deg outward mouth & Pin 1 match",
    },
    "C431540": {
        "offset_deg": 0.0,
        "footprint": "Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02",
        "verify_3d": True,
        "note": "MSK12C02 SPDT slide switch: 0 deg faces slider actuator UP outward (rot=180.00)",
    },
    "C388883": {
        "offset_deg": 0.0,
        "footprint": "Button_Switch_SMD:SW_SPST_EVQP7C",
        "verify_3d": True,
        "note": "EVQP7C01P right-angle tact: 0 deg faces plunger UP outward (rot=180.00)",
    },
    "C318887": {
        "offset_deg": 0.0,
        "footprint": "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
        "verify_3d": True,
        "note": "TS-1187A 1P1T tact: symmetric 4-pad switch; verify pin-pair bridge orientation in 3D preview",
    },
    # Non-polarized 0603 passives (symmetric 0 deg)
    "C14663": {"offset_deg": 0.0, "footprint": "Capacitor_SMD:C_0603_1608Metric", "verify_3d": False, "note": "100nF 0603 symmetric"},
    "C15849": {"offset_deg": 0.0, "footprint": "Capacitor_SMD:C_0603_1608Metric", "verify_3d": False, "note": "1uF 0603 symmetric"},
    "C19702": {"offset_deg": 0.0, "footprint": "Capacitor_SMD:C_0603_1608Metric", "verify_3d": False, "note": "10uF 0603 symmetric"},
    "C21190": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "1.0k 0603 symmetric"},
    "C22975": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "2.0k 0603 symmetric"},
    "C23138": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "330R 0603 symmetric"},
    "C23140": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "33R 0603 symmetric"},
    "C23162": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "4.7k 0603 symmetric"},
    "C23186": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "5.1k 0603 symmetric"},
    "C25803": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "100k 0603 symmetric"},
    "C25804": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "10k 0603 symmetric"},
    "C31850": {"offset_deg": 0.0, "footprint": "Resistor_SMD:R_0603_1608Metric", "verify_3d": False, "note": "22k 0603 symmetric"},
    # Hand-solder THT header (DNP / excluded from JLCPCB SMT BOM & CPL)
    "C124375": {
        "offset_deg": 0.0,
        "footprint": "Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical",
        "verify_3d": False,
        "hand_solder": True,
        "note": "J_CONSOLE 2x10 THT header: excluded from JLCPCB SMT BOM/CPL (hand-solder for Economic PCBA)",
    },
}


def make_smd_testpoint_footprint(diameter_mm: float = 1.2) -> list[Any]:
    """Build a custom circular SMD test point footprint (F.Cu + F.Mask, no paste, excluded from BOM/POS)."""
    fp_name = f"TestPoint_Pad_D{diameter_mm:.1f}mm"
    silk_r = round(diameter_mm / 2.0 + 0.25, 3)
    crtyd_r = round(diameter_mm / 2.0 + 0.50, 3)
    return [
        Atom("footprint"),
        fp_name,
        [Atom("version"), 20260206],
        [Atom("generator"), "pcbnew"],
        [Atom("generator_version"), "10.0"],
        [Atom("layer"), "F.Cu"],
        [Atom("descr"), f"SMD pad as test Point, diameter {diameter_mm:.1f}mm"],
        [Atom("tags"), "test point SMD pad"],
        [
            Atom("property"), "Reference", "REF**",
            [Atom("at"), 0, round(-(silk_r + 0.75), 3), 0],
            [Atom("layer"), "F.SilkS"],
            [Atom("uuid"), det_uuid(f"tp_fp:{fp_name}:ref")],
            [Atom("effects"), [Atom("font"), [Atom("size"), 0.8, 0.8], [Atom("thickness"), 0.15]]],
        ],
        [
            Atom("property"), "Value", fp_name,
            [Atom("at"), 0, round(silk_r + 0.85, 3), 0],
            [Atom("layer"), "F.Fab"],
            [Atom("uuid"), det_uuid(f"tp_fp:{fp_name}:val")],
            [Atom("effects"), [Atom("font"), [Atom("size"), 0.8, 0.8], [Atom("thickness"), 0.15]]],
        ],
        [
            Atom("property"), "Datasheet", "",
            [Atom("at"), 0, 0, 0],
            [Atom("layer"), "F.Fab"],
            [Atom("hide"), Atom("yes")],
            [Atom("uuid"), det_uuid(f"tp_fp:{fp_name}:ds")],
            [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27], [Atom("thickness"), 0.15]]],
        ],
        [
            Atom("property"), "Description", "",
            [Atom("at"), 0, 0, 0],
            [Atom("layer"), "F.Fab"],
            [Atom("hide"), Atom("yes")],
            [Atom("uuid"), det_uuid(f"tp_fp:{fp_name}:desc")],
            [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27], [Atom("thickness"), 0.15]]],
        ],
        [Atom("attr"), Atom("exclude_from_pos_files"), Atom("exclude_from_bom")],
        [Atom("duplicate_pad_numbers_are_jumpers"), Atom("no")],
        [
            Atom("fp_circle"),
            [Atom("center"), 0, 0],
            [Atom("end"), 0, silk_r],
            [Atom("stroke"), [Atom("width"), 0.12], [Atom("type"), Atom("solid")]],
            [Atom("fill"), Atom("no")],
            [Atom("layer"), "F.SilkS"],
            [Atom("uuid"), det_uuid(f"tp_fp:{fp_name}:silk")],
        ],
        [
            Atom("fp_circle"),
            [Atom("center"), 0, 0],
            [Atom("end"), crtyd_r, 0],
            [Atom("stroke"), [Atom("width"), 0.05], [Atom("type"), Atom("solid")]],
            [Atom("fill"), Atom("no")],
            [Atom("layer"), "F.CrtYd"],
            [Atom("uuid"), det_uuid(f"tp_fp:{fp_name}:crtyd")],
        ],
        [
            Atom("pad"), "1", Atom("smd"), Atom("circle"),
            [Atom("at"), 0, 0],
            [Atom("size"), diameter_mm, diameter_mm],
            [Atom("layers"), "F.Cu", "F.Mask"],
            [Atom("uuid"), det_uuid(f"tp_fp:{fp_name}:pad1")],
        ],
        [Atom("embedded_fonts"), Atom("no")],
    ]


def _repo_pcb_dir() -> Path:
    return Path(__file__).resolve().parent.parent


def _run_cmd(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)


def _nc_pin_names(sym_cache: SymbolLibraryCache, c: ComponentSpec) -> dict[str, str]:
    pins = sym_cache.get_pins(c.lib_id)
    return {pnum: pdef.name for pnum, pdef in pins.items() if c.pin_nets.get(pnum) is None}


def build_mt6701_sensor_pod(
    out_dir: Path,
    sym_cache: SymbolLibraryCache,
    fp_loader: FootprintLoader,
) -> tuple[list[ComponentSpec], PCBBuilder]:
    sch = SchematicBuilder("mt6701_sensor_pod", sym_cache)
    sch.add_note(
        25.4,
        25.4,
        "MT6701 Sensor Pod (18x18mm) - Hardware Note:\n"
        "Per MagnTek MT6701CT-STD datasheet, Pin 2 (MODE) = HIGH enables SSI/SPI absolute mode\n"
        "(MODE = GND forces ABZ incremental quadrature mode and disables SSI).",
    )
    sch.add_pwr_flag("GND", 38.1, 139.7)
    sch.add_pwr_flag("+3V3", 50.8, 139.7)

    comps = [
        ComponentSpec(
            ref="U1",
            lib_id="Sensor_Magnetic:MT6701CT-STD",
            value="MT6701CT-STD",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            sch_x=114.3,
            sch_y=76.2,
            pin_nets={
                "1": "+3V3",
                "2": "MT_MODE",
                "3": None,
                "4": "GND",
                "5": None,
                "6": "SPI_MISO",
                "7": "SPI_SCK",
                "8": "CSN",
            },
            pcb_x=0.0,
            pcb_y=0.0,
            pcb_angle=0.0,
            lcsc_part="C2856764",
        ),
        ComponentSpec(
            ref="J1",
            lib_id="Connector_Generic_MountingPin:Conn_01x05_MountingPin",
            value="JST-GH 5P",
            footprint="Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
            sch_x=190.5,
            sch_y=76.2,
            pin_nets={
                "1": "+3V3",
                "2": "GND",
                "3": "SPI_SCK",
                "4": "SPI_MISO",
                "5": "CSN",
                "MP": "GND",
            },
            pcb_x=0.0,
            pcb_y=-6.0,
            pcb_angle=180.0,
            lcsc_part="C189896",
        ),
        ComponentSpec(
            ref="C1",
            lib_id="Device:C",
            value="100nF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=76.2,
            sch_y=127.0,
            pin_nets={"1": "+3V3", "2": "GND"},
            pcb_x=-4.2,
            pcb_y=6.2,
            pcb_angle=0.0,
            lcsc_part="C14663",
        ),
        ComponentSpec(
            ref="C2",
            lib_id="Device:C",
            value="1uF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=101.6,
            sch_y=127.0,
            pin_nets={"1": "+3V3", "2": "GND"},
            pcb_x=0.0,
            pcb_y=6.2,
            pcb_angle=0.0,
            lcsc_part="C15849",
        ),
        ComponentSpec(
            ref="R1",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=127.0,
            sch_y=127.0,
            pin_nets={"1": "+3V3", "2": "MT_MODE"},
            pcb_x=4.2,
            pcb_y=6.2,
            pcb_angle=0.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="H1",
            lib_id="Mechanical:MountingHole",
            value="M2.5",
            footprint="MountingHole:MountingHole_2.7mm_M2.5_ISO14580",
            sch_x=165.1,
            sch_y=127.0,
            pin_nets={},
            pcb_x=-6.5,
            pcb_y=0.0,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="H2",
            lib_id="Mechanical:MountingHole",
            value="M2.5",
            footprint="MountingHole:MountingHole_2.7mm_M2.5_ISO14580",
            sch_x=190.5,
            sch_y=127.0,
            pin_nets={},
            pcb_x=6.5,
            pcb_y=0.0,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
    ]

    for c in comps:
        sch.add_component(c)
    sch.write_files(out_dir)

    pcb = PCBBuilder(
        board_name="mt6701_sensor_pod",
        width_mm=18.0,
        height_mm=18.0,
        fp_loader=fp_loader,
        sch_root_uuid=sch.root_uuid,
        grid_step=0.25,
        clearance=0.16,
    )
    for c in comps:
        pcb.add_footprint(
            fp_id=c.footprint,
            ref=c.ref,
            value=c.value,
            x=c.pcb_x,
            y=c.pcb_y,
            angle=c.pcb_angle,
            pin_nets=c.pin_nets,
            sch_sym_uuid=c.sch_uuid,
            lcsc_part=c.lcsc_part,
            hide_ref=c.hide_ref,
            exclude_from_pos=c.exclude_from_pos,
            exclude_from_bom=not c.in_bom,
            nc_pin_names=_nc_pin_names(sym_cache, c),
        )

    pcb.add_silk_circle(0.0, 0.0, 6.0, "F.SilkS", 0.15)
    pcb.add_silk_circle(0.0, 0.0, 6.0, "B.SilkS", 0.15)
    pcb.add_silk_text("1:+3V3", 7.5, -5.8, 0.8, "F.SilkS", angle=90.0)
    pcb.add_silk_text("NON-MAG R=6mm", 0.0, -3.5, 0.7, "B.SilkS")
    pcb.add_silk_text("MT6701 POD v1.0", 0.0, 4.2, 0.7, "B.SilkS")

    # Pre-place GND vias near GND pads, then route signals & power
    pcb.pre_place_gnd_vias()
    failures: list[str] = []
    for net, w in [
        ("MT_MODE", 0.22),
        ("CSN", 0.22),
        ("SPI_SCK", 0.22),
        ("SPI_MISO", 0.22),
        ("+3V3", 0.35),
    ]:
        failures.extend(pcb.route_net_mst(net, width=w))

    pcb.add_gnd_vias_near_smd_pads()
    pcb.add_gnd_stitching_vias(6)
    if failures:
        raise RuntimeError(f"mt6701_sensor_pod routing failures: {failures}")

    pcb.add_gnd_zones(margin=0.35)
    pcb.write_pcb(out_dir / "mt6701_sensor_pod.kicad_pcb")
    return comps, pcb


def build_grip_control_pcb(
    out_dir: Path,
    sym_cache: SymbolLibraryCache,
    fp_loader: FootprintLoader,
) -> tuple[list[ComponentSpec], PCBBuilder]:
    sch = SchematicBuilder("grip_control_pcb", sym_cache)
    sch.add_note(
        25.4,
        20.32,
        "Grip Control PCB (36x26mm) - PCF8574T I2C 0x20 + Roller SPI Pass-Through",
    )
    sch.add_pwr_flag("GND", 38.1, 228.6)
    sch.add_pwr_flag("+3V3", 50.8, 228.6)

    comps = [
        ComponentSpec(
            ref="U1",
            lib_id="Interface_Expansion:PCF8574T",
            value="PCF8574T",
            footprint="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
            sch_x=114.3,
            sch_y=88.9,
            pin_nets={
                "1": "GND",
                "2": "GND",
                "3": "GND",
                "4": "SW1",
                "5": "SW2",
                "6": "SW3",
                "7": "SW4",
                "8": "GND",
                "9": "SW5",
                "10": None,
                "11": None,
                "12": None,
                "13": None,
                "14": "I2C_SCL",
                "15": "I2C_SDA",
                "16": "+3V3",
            },
            pcb_x=0.0,
            pcb_y=-0.5,
            pcb_angle=90.0,
            lcsc_part="C7605",
        ),
        ComponentSpec(
            ref="J_SHAFT",
            lib_id="Connector_Generic_MountingPin:Conn_01x08_MountingPin",
            value="JST-GH 8P",
            footprint="Connector_JST:JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal",
            sch_x=203.2,
            sch_y=63.5,
            pin_nets={
                "1": "+3V3",
                "2": "GND",
                "3": "SPI_SCK",
                "4": "SPI_MISO",
                "5": "CS_R1",
                "6": "CS_R2",
                "7": "I2C_SDA",
                "8": "I2C_SCL",
                "MP": "GND",
            },
            pcb_x=3.5,
            pcb_y=9.9,
            pcb_angle=0.0,
            lcsc_part="C18077724",
        ),
        ComponentSpec(
            ref="J_R1",
            lib_id="Connector_Generic_MountingPin:Conn_01x05_MountingPin",
            value="JST-GH 5P",
            footprint="Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
            sch_x=266.7,
            sch_y=63.5,
            pin_nets={
                "1": "+3V3",
                "2": "GND",
                "3": "SPI_SCK",
                "4": "SPI_MISO",
                "5": "CS_R1",
                "MP": "GND",
            },
            pcb_x=-5.5,
            pcb_y=-9.9,
            pcb_angle=180.0,
            lcsc_part="C189896",
        ),
        ComponentSpec(
            ref="J_R2",
            lib_id="Connector_Generic_MountingPin:Conn_01x05_MountingPin",
            value="JST-GH 5P",
            footprint="Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
            sch_x=266.7,
            sch_y=114.3,
            pin_nets={
                "1": "+3V3",
                "2": "GND",
                "3": "SPI_SCK",
                "4": "SPI_MISO",
                "5": "CS_R2",
                "MP": "GND",
            },
            pcb_x=5.5,
            pcb_y=-9.9,
            pcb_angle=180.0,
            lcsc_part="C189896",
        ),
        # 5 switch headers (SW1..SW5)
        ComponentSpec(
            ref="J_SW1",
            lib_id="Connector_Generic_MountingPin:Conn_01x02_MountingPin",
            value="JST-GH 2P",
            footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            sch_x=203.2,
            sch_y=127.0,
            pin_nets={"1": "SW1", "2": "GND", "MP": "GND"},
            pcb_x=-14.9,
            pcb_y=-2.2,
            pcb_angle=270.0,
            lcsc_part="C189893",
        ),
        ComponentSpec(
            ref="J_SW2",
            lib_id="Connector_Generic_MountingPin:Conn_01x02_MountingPin",
            value="JST-GH 2P",
            footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            sch_x=203.2,
            sch_y=152.4,
            pin_nets={"1": "SW2", "2": "GND", "MP": "GND"},
            pcb_x=-14.9,
            pcb_y=5.3,
            pcb_angle=270.0,
            lcsc_part="C189893",
        ),
        ComponentSpec(
            ref="J_SW3",
            lib_id="Connector_Generic_MountingPin:Conn_01x02_MountingPin",
            value="JST-GH 2P",
            footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            sch_x=203.2,
            sch_y=177.8,
            pin_nets={"1": "SW3", "2": "GND", "MP": "GND"},
            pcb_x=14.9,
            pcb_y=-5.3,
            pcb_angle=90.0,
            lcsc_part="C189893",
        ),
        ComponentSpec(
            ref="J_SW4",
            lib_id="Connector_Generic_MountingPin:Conn_01x02_MountingPin",
            value="JST-GH 2P",
            footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            sch_x=203.2,
            sch_y=203.2,
            pin_nets={"1": "SW4", "2": "GND", "MP": "GND"},
            pcb_x=14.9,
            pcb_y=2.2,
            pcb_angle=90.0,
            lcsc_part="C189893",
        ),
        ComponentSpec(
            ref="J_SW5",
            lib_id="Connector_Generic_MountingPin:Conn_01x02_MountingPin",
            value="JST-GH 2P",
            footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            sch_x=203.2,
            sch_y=228.6,
            pin_nets={"1": "SW5", "2": "GND", "MP": "GND"},
            pcb_x=-7.8,
            pcb_y=9.9,
            pcb_angle=0.0,
            lcsc_part="C189893",
        ),
        # Passives
        ComponentSpec(
            ref="C1",
            lib_id="Device:C",
            value="100nF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=63.5,
            sch_y=152.4,
            pin_nets={"1": "+3V3", "2": "GND"},
            pcb_x=-9.0,
            pcb_y=-2.4,
            pcb_angle=180.0,
            lcsc_part="C14663",
        ),
        ComponentSpec(
            ref="R_SDA",
            lib_id="Device:R",
            value="4.7k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=88.9,
            sch_y=152.4,
            pin_nets={"1": "+3V3", "2": "I2C_SDA"},
            pcb_x=-9.0,
            pcb_y=0.2,
            pcb_angle=180.0,
            lcsc_part="C23162",
        ),
        ComponentSpec(
            ref="R_SCL",
            lib_id="Device:R",
            value="4.7k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=114.3,
            sch_y=152.4,
            pin_nets={"1": "+3V3", "2": "I2C_SCL"},
            pcb_x=-7.3,
            pcb_y=-5.2,
            pcb_angle=180.0,
            lcsc_part="C23162",
        ),
        ComponentSpec(
            ref="R1",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=63.5,
            sch_y=190.5,
            pin_nets={"1": "+3V3", "2": "SW1"},
            pcb_x=-9.8,
            pcb_y=4.2,
            pcb_angle=0.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="R2",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=88.9,
            sch_y=190.5,
            pin_nets={"1": "+3V3", "2": "SW2"},
            pcb_x=-6.3,
            pcb_y=4.6,
            pcb_angle=90.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="R3",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=114.3,
            sch_y=190.5,
            pin_nets={"1": "+3V3", "2": "SW3"},
            pcb_x=12.8,
            pcb_y=-10.6,
            pcb_angle=0.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="R4",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=139.7,
            sch_y=190.5,
            pin_nets={"1": "+3V3", "2": "SW4"},
            pcb_x=16.0,
            pcb_y=-10.6,
            pcb_angle=0.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="R5",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=165.1,
            sch_y=190.5,
            pin_nets={"1": "+3V3", "2": "SW5"},
            pcb_x=-14.5,
            pcb_y=10.6,
            pcb_angle=180.0,
            lcsc_part="C25804",
        ),
        # 4x 1.2mm SMD Haptic Expansion Solder Pads (F.Cu, excluded from BOM & CPL -> $0 PCBA cost)
        ComponentSpec(
            ref="TP_H_3V3",
            lib_id="Connector:TestPoint",
            value="3V3",
            footprint="TestPoint:TestPoint_Pad_D1.2mm",
            sch_x=76.2,
            sch_y=228.6,
            pin_nets={"1": "+3V3"},
            pcb_x=6.75,
            pcb_y=3.81,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="TP_H_GND",
            lib_id="Connector:TestPoint",
            value="GND",
            footprint="TestPoint:TestPoint_Pad_D1.2mm",
            sch_x=101.6,
            sch_y=228.6,
            pin_nets={"1": "GND"},
            pcb_x=6.75,
            pcb_y=1.27,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="TP_H_SDA",
            lib_id="Connector:TestPoint",
            value="SDA",
            footprint="TestPoint:TestPoint_Pad_D1.2mm",
            sch_x=127.0,
            sch_y=228.6,
            pin_nets={"1": "I2C_SDA"},
            pcb_x=6.75,
            pcb_y=-1.27,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="TP_H_SCL",
            lib_id="Connector:TestPoint",
            value="SCL",
            footprint="TestPoint:TestPoint_Pad_D1.2mm",
            sch_x=152.4,
            sch_y=228.6,
            pin_nets={"1": "I2C_SCL"},
            pcb_x=6.75,
            pcb_y=-3.81,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="H1",
            lib_id="Mechanical:MountingHole_Pad",
            value="M2.5",
            footprint="MountingHole:MountingHole_2.7mm_M2.5_ISO14580_Pad",
            sch_x=266.7,
            sch_y=165.1,
            pin_nets={"1": "GND"},
            pcb_x=-14.0,
            pcb_y=-9.0,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="H2",
            lib_id="Mechanical:MountingHole_Pad",
            value="M2.5",
            footprint="MountingHole:MountingHole_2.7mm_M2.5_ISO14580_Pad",
            sch_x=266.7,
            sch_y=190.5,
            pin_nets={"1": "GND"},
            pcb_x=14.0,
            pcb_y=9.0,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
    ]

    for c in comps:
        sch.add_component(c)
    sch.write_files(out_dir)

    pcb = PCBBuilder(
        board_name="grip_control_pcb",
        width_mm=36.0,
        height_mm=26.0,
        fp_loader=fp_loader,
        sch_root_uuid=sch.root_uuid,
        grid_step=0.25,
        clearance=0.16,
    )
    for c in comps:
        pcb.add_footprint(
            fp_id=c.footprint,
            ref=c.ref,
            value=c.value,
            x=c.pcb_x,
            y=c.pcb_y,
            angle=c.pcb_angle,
            pin_nets=c.pin_nets,
            sch_sym_uuid=c.sch_uuid,
            lcsc_part=c.lcsc_part,
            hide_ref=c.hide_ref,
            exclude_from_pos=c.exclude_from_pos,
            exclude_from_bom=not c.in_bom,
            nc_pin_names=_nc_pin_names(sym_cache, c),
        )

    # Clear Pin-1 polarity silkscreen markers for every JST-GH connector
    pcb.add_silk_text("1:+3V3", -0.9, 5.8, 0.8, "F.SilkS")    # J_SHAFT Pin 1
    pcb.add_silk_text("1:+3V3", -2.8, -6.0, 0.8, "F.SilkS")   # J_R1 Pin 1
    pcb.add_silk_text("1:+3V3", 6.8, -6.2, 0.8, "F.SilkS")    # J_R2 Pin 1
    pcb.add_silk_text("1", -11.2, -2.8, 0.8, "F.SilkS")       # J_SW1 Pin 1
    pcb.add_silk_text("1", -11.2, 4.7, 0.8, "F.SilkS")        # J_SW2 Pin 1
    pcb.add_silk_text("1", 11.3, -4.7, 0.8, "F.SilkS")        # J_SW3 Pin 1
    pcb.add_silk_text("1", 11.3, 2.8, 0.8, "F.SilkS")         # J_SW4 Pin 1
    pcb.add_silk_text("1", -10.5, 7.8, 0.8, "F.SilkS")        # J_SW5 Pin 1
    # Haptic I2C + 3.3V expansion solder pad silkscreen labels
    pcb.add_silk_text("HAPTIC", 8.40, 5.55, 0.8, "F.SilkS")
    pcb.add_silk_text("3V3", 9.00, 3.81, 0.8, "F.SilkS")
    pcb.add_silk_text("GND", 9.00, 1.27, 0.8, "F.SilkS")
    pcb.add_silk_text("SDA", 9.00, -1.27, 0.8, "F.SilkS")
    pcb.add_silk_text("SCL", 9.00, -3.81, 0.8, "F.SilkS")
    pcb.add_silk_text("GRIP CTRL 0x20 v1.0", -8.0, -5.0, 0.8, "B.SilkS")

    pcb.pre_place_gnd_vias()
    failures: list[str] = []
    for net, w in [
        ("SPI_MISO", 0.20),
        ("SPI_SCK", 0.20),
        ("CS_R2", 0.20),
        ("CS_R1", 0.20),
        ("I2C_SDA", 0.20),
        ("I2C_SCL", 0.20),
        ("SW1", 0.20),
        ("SW2", 0.20),
        ("SW3", 0.20),
        ("SW4", 0.20),
        ("SW5", 0.20),
        ("+3V3", 0.25),
    ]:
        failures.extend(pcb.route_net_mst(net, width=w))

    pcb.add_gnd_vias_near_smd_pads()
    pcb.add_gnd_stitching_vias(6)
    if failures:
        raise RuntimeError(f"grip_control_pcb routing failures: {failures}")

    pcb.add_gnd_zones(margin=0.35)
    pcb.write_pcb(out_dir / "grip_control_pcb.kicad_pcb")
    return comps, pcb


def build_main_controller(
    out_dir: Path,
    sym_cache: SymbolLibraryCache,
    fp_loader: FootprintLoader,
) -> tuple[list[ComponentSpec], PCBBuilder]:
    sch = SchematicBuilder("main_controller", sym_cache)
    sch.add_note(
        20.32,
        15.24,
        "heavy-sim-cockpit Main Controller (70x50mm)\n"
        "- ESP32-S3-WROOM-1-N8R8 w/ Antenna Keepout\n"
        "- MCP73831 (500mA) + SS34 + AO3401A Load-Sharing\n"
        "- SW_PWR BEFORE AP2112K-3.3 & 100k/100k VBAT Divider (0uA off-state draw)\n"
        "- Enc2 Push on GPIO16 (NOT GPIO45)",
    )
    sch.add_pwr_flag("GND", 25.4, 254.0)
    sch.add_pwr_flag("VBUS", 50.8, 254.0)
    sch.add_pwr_flag("V_SW", 76.2, 254.0)

    comps = [
        # MCU
        ComponentSpec(
            ref="U1",
            lib_id="RF_Module:ESP32-S3-WROOM-1",
            value="ESP32-S3-WROOM-1-N8R8",
            footprint="RF_Module:ESP32-S3-WROOM-1",
            sch_x=177.8,
            sch_y=127.0,
            pin_nets={
                "1": "GND",
                "2": "+3V3",
                "3": "EN",
                "4": "POT3",
                "5": "POT2",
                "6": None,
                "7": "CS_R2",
                "8": None,
                "9": "ENC2_SW",
                "10": "I2C_SDA",
                "11": "I2C_SCL",
                "12": "CS_R1",
                "13": "USB_DM",
                "14": "USB_DP",
                "15": None,
                "16": None,
                "17": "CS_Y",
                "18": "CS_X",
                "19": None,
                "20": "SPI_SCK_MCU",
                "21": "SPI_MISO",
                "22": None,
                "23": "BTN_CFG",
                "24": None,
                "25": "RGB_DIN",
                "26": None,  # GPIO45 explicitly NC (strapping pin)
                "27": "BOOT",
                "28": None,
                "29": None,
                "30": None,
                "31": "ENC1_A",
                "32": "ENC1_B",
                "33": "ENC1_SW",
                "34": "ENC2_A",
                "35": "ENC2_B",
                "36": "UART0_RX",
                "37": "UART0_TX",
                "38": "POT1",
                "39": "VBAT_ADC",
                "40": "GND",
                "41": "GND",
            },
            pcb_x=0.0,
            pcb_y=12.25,
            pcb_angle=180.0,
            lcsc_part="C2913201",
        ),
        # USB-C + ESD
        ComponentSpec(
            ref="J_USB",
            lib_id="Connector:USB_C_Receptacle_USB2.0_16P",
            value="USB-C 16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            sch_x=50.8,
            sch_y=55.88,
            pin_nets={
                "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "SH": "GND",
                "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
                "A5": "USB_CC1", "B5": "USB_CC2",
                "A6": "USB_DP_RAW", "B6": "USB_DP_RAW",
                "A7": "USB_DM_RAW", "B7": "USB_DM_RAW",
                "A8": None, "B8": None,
            },
            pcb_x=0.0,
            pcb_y=-21.85,
            pcb_angle=180.0,
            lcsc_part="C165948",
        ),
        ComponentSpec(
            ref="U_ESD",
            lib_id="Power_Protection:USBLC6-2SC6",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            sch_x=101.6,
            sch_y=55.88,
            pin_nets={
                "1": "USB_DP_RAW",
                "2": "GND",
                "3": "USB_DM_RAW",
                "4": "USB_DM",
                "5": "VBUS",
                "6": "USB_DP",
            },
            pcb_x=0.0,
            pcb_y=-11.5,
            pcb_angle=270.0,
            lcsc_part="C2827654",
        ),
        ComponentSpec(
            ref="R_CC1",
            lib_id="Device:R",
            value="5.1k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=38.1,
            sch_y=96.52,
            pin_nets={"1": "USB_CC1", "2": "GND"},
            pcb_x=-7.5,
            pcb_y=-18.5,
            pcb_angle=90.0,
            lcsc_part="C23186",
        ),
        ComponentSpec(
            ref="R_CC2",
            lib_id="Device:R",
            value="5.1k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=63.5,
            sch_y=96.52,
            pin_nets={"1": "USB_CC2", "2": "GND"},
            pcb_x=7.5,
            pcb_y=-18.5,
            pcb_angle=90.0,
            lcsc_part="C23186",
        ),
        ComponentSpec(
            ref="C_ESD",
            lib_id="Device:C",
            value="100nF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=88.9,
            sch_y=96.52,
            pin_nets={"1": "VBUS", "2": "GND"},
            pcb_x=4.8,
            pcb_y=-11.5,
            pcb_angle=90.0,
            lcsc_part="C14663",
        ),
        # Battery + Charger + Load Sharing + SW_PWR + LDO + Divider
        ComponentSpec(
            ref="J_BAT",
            lib_id="Connector_Generic_MountingPin:Conn_01x02_MountingPin",
            value="JST-PH 2P",
            footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
            sch_x=38.1,
            sch_y=139.7,
            pin_nets={"1": "VBAT", "2": "GND", "MP": "GND"},
            pcb_x=-29.8,
            pcb_y=-11.5,
            pcb_angle=270.0,
            lcsc_part="C225233",
        ),
        ComponentSpec(
            ref="U_CHG",
            lib_id="Battery_Management:MCP73831-2-OT",
            value="MCP73831T-2ACI/OT",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            sch_x=88.9,
            sch_y=139.7,
            pin_nets={
                "1": "CHG_STAT",
                "2": "GND",
                "3": "VBAT",
                "4": "VBUS",
                "5": "CHG_PROG",
            },
            pcb_x=-19.0,
            pcb_y=-13.0,
            pcb_angle=0.0,
            lcsc_part="C424093",
        ),
        ComponentSpec(
            ref="R_PROG",
            lib_id="Device:R",
            value="2.0k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=63.5,
            sch_y=172.72,
            pin_nets={"1": "CHG_PROG", "2": "GND"},
            pcb_x=-19.5,
            pcb_y=-17.0,
            pcb_angle=0.0,
            lcsc_part="C22975",
        ),
        ComponentSpec(
            ref="C_CHG_IN",
            lib_id="Device:C",
            value="10uF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=88.9,
            sch_y=172.72,
            pin_nets={"1": "VBUS", "2": "GND"},
            pcb_x=-15.0,
            pcb_y=-13.0,
            pcb_angle=90.0,
            lcsc_part="C19702",
        ),
        ComponentSpec(
            ref="C_BAT",
            lib_id="Device:C",
            value="10uF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=114.3,
            sch_y=172.72,
            pin_nets={"1": "VBAT", "2": "GND"},
            pcb_x=-23.0,
            pcb_y=-14.0,
            pcb_angle=90.0,
            lcsc_part="C19702",
        ),
        ComponentSpec(
            ref="D_CHRG",
            lib_id="Device:LED",
            value="RED CHRG",
            footprint="LED_SMD:LED_0603_1608Metric",
            sch_x=50.8,
            sch_y=203.2,
            pin_nets={"1": "CHG_STAT", "2": "CHRG_LED_A"},
            pcb_x=-24.5,
            pcb_y=-17.5,
            pcb_angle=0.0,
            lcsc_part="C2286",
        ),
        ComponentSpec(
            ref="R_CHRG",
            lib_id="Device:R",
            value="1.0k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=88.9,
            sch_y=203.2,
            pin_nets={"1": "VBUS", "2": "CHRG_LED_A"},
            pcb_x=-24.5,
            pcb_y=-20.5,
            pcb_angle=0.0,
            lcsc_part="C21190",
        ),
        ComponentSpec(
            ref="D_USB",
            lib_id="Diode:SS34",
            value="SS34",
            footprint="Diode_SMD:D_SMA",
            sch_x=38.1,
            sch_y=228.6,
            pin_nets={"1": "V_SYS", "2": "VBUS"},
            pcb_x=-14.0,
            pcb_y=-7.0,
            pcb_angle=0.0,
            lcsc_part="C8678",
        ),
        ComponentSpec(
            ref="Q_LS",
            lib_id="Transistor_FET:AO3401A",
            value="AO3401A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            sch_x=76.2,
            sch_y=228.6,
            pin_nets={"1": "VBUS", "2": "V_SYS", "3": "VBAT"},
            pcb_x=-19.5,
            pcb_y=-7.0,
            pcb_angle=0.0,
            lcsc_part="C15127",
        ),
        ComponentSpec(
            ref="R_GATE",
            lib_id="Device:R",
            value="22k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=114.3,
            sch_y=228.6,
            pin_nets={"1": "VBUS", "2": "GND"},
            pcb_x=-23.5,
            pcb_y=-4.8,
            pcb_angle=0.0,
            lcsc_part="C31850",
        ),
        ComponentSpec(
            ref="SW_PWR",
            lib_id="Switch:SW_SPDT_SH",
            value="MSK12C02",
            footprint="Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02",
            sch_x=152.4,
            sch_y=228.6,
            pin_nets={"1": None, "2": "V_SW", "3": "V_SYS", "SH": "GND"},
            pcb_x=23.0,
            pcb_y=-22.5,
            pcb_angle=180.0,
            lcsc_part="C431540",
        ),
        ComponentSpec(
            ref="U_LDO",
            lib_id="Regulator_Linear:AP2112K-3.3",
            value="AP2112K-3.3TRG1",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            sch_x=203.2,
            sch_y=228.6,
            pin_nets={"1": "V_SW", "2": "GND", "3": "V_SW", "4": None, "5": "+3V3"},
            pcb_x=-20.5,
            pcb_y=-1.5,
            pcb_angle=0.0,
            lcsc_part="C51118",
        ),
        ComponentSpec(
            ref="C_LDO_IN",
            lib_id="Device:C",
            value="10uF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=241.3,
            sch_y=228.6,
            pin_nets={"1": "V_SW", "2": "GND"},
            pcb_x=-23.5,
            pcb_y=-1.5,
            pcb_angle=90.0,
            lcsc_part="C19702",
        ),
        ComponentSpec(
            ref="C_LDO_OUT1",
            lib_id="Device:C",
            value="10uF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=266.7,
            sch_y=228.6,
            pin_nets={"1": "+3V3", "2": "GND"},
            pcb_x=-16.0,
            pcb_y=-1.5,
            pcb_angle=90.0,
            lcsc_part="C19702",
        ),
        ComponentSpec(
            ref="C_LDO_OUT2",
            lib_id="Device:C",
            value="100nF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=292.1,
            sch_y=228.6,
            pin_nets={"1": "+3V3", "2": "GND"},
            pcb_x=-13.0,
            pcb_y=-1.5,
            pcb_angle=90.0,
            lcsc_part="C14663",
        ),
        # Battery divider AFTER SW_PWR
        ComponentSpec(
            ref="R_BAT1",
            lib_id="Device:R",
            value="100k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=114.3,
            sch_y=266.7,
            pin_nets={"1": "V_SW", "2": "VBAT_ADC"},
            pcb_x=-26.5,
            pcb_y=-1.5,
            pcb_angle=90.0,
            lcsc_part="C25803",
        ),
        ComponentSpec(
            ref="R_BAT2",
            lib_id="Device:R",
            value="100k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=139.7,
            sch_y=266.7,
            pin_nets={"1": "VBAT_ADC", "2": "GND"},
            pcb_x=-26.5,
            pcb_y=2.0,
            pcb_angle=90.0,
            lcsc_part="C25803",
        ),
        ComponentSpec(
            ref="C_ADC",
            lib_id="Device:C",
            value="100nF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=165.1,
            sch_y=266.7,
            pin_nets={"1": "VBAT_ADC", "2": "GND"},
            pcb_x=-26.5,
            pcb_y=5.5,
            pcb_angle=90.0,
            lcsc_part="C14663",
        ),
        # PWR LED
        ComponentSpec(
            ref="D_PWR",
            lib_id="Device:LED",
            value="WHT PWR",
            footprint="LED_SMD:LED_0603_1608Metric",
            sch_x=203.2,
            sch_y=266.7,
            pin_nets={"1": "GND", "2": "PWR_LED_A"},
            pcb_x=-16.0,
            pcb_y=3.5,
            pcb_angle=0.0,
            lcsc_part="C2290",
        ),
        ComponentSpec(
            ref="R_PWR",
            lib_id="Device:R",
            value="1.0k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=241.3,
            sch_y=266.7,
            pin_nets={"1": "+3V3", "2": "PWR_LED_A"},
            pcb_x=-13.0,
            pcb_y=3.5,
            pcb_angle=0.0,
            lcsc_part="C21190",
        ),
        # MCU Decoupling + Reset/Boot/Config + SK6812-B (WS2812B-compatible)
        ComponentSpec(
            ref="C_MCU1",
            lib_id="Device:C",
            value="10uF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=266.7,
            sch_y=266.7,
            pin_nets={"1": "+3V3", "2": "GND"},
            pcb_x=-13.0,
            pcb_y=7.5,
            pcb_angle=0.0,
            lcsc_part="C19702",
        ),
        ComponentSpec(
            ref="C_MCU2",
            lib_id="Device:C",
            value="100nF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=292.1,
            sch_y=266.7,
            pin_nets={"1": "+3V3", "2": "GND"},
            pcb_x=-13.0,
            pcb_y=10.5,
            pcb_angle=0.0,
            lcsc_part="C14663",
        ),
        ComponentSpec(
            ref="R_EN",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=254.0,
            sch_y=152.4,
            pin_nets={"1": "+3V3", "2": "EN"},
            pcb_x=-17.0,
            pcb_y=7.5,
            pcb_angle=0.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="C_EN",
            lib_id="Device:C",
            value="1uF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=279.4,
            sch_y=152.4,
            pin_nets={"1": "EN", "2": "GND"},
            pcb_x=-17.0,
            pcb_y=10.5,
            pcb_angle=0.0,
            lcsc_part="C15849",
        ),
        ComponentSpec(
            ref="SW_RST",
            lib_id="Switch:SW_Push",
            value="RST",
            footprint="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
            sch_x=254.0,
            sch_y=190.5,
            pin_nets={"1": "EN", "2": "GND"},
            pcb_x=-20.0,
            pcb_y=14.5,
            pcb_angle=0.0,
            lcsc_part="C318887",
        ),
        ComponentSpec(
            ref="SW_BOOT",
            lib_id="Switch:SW_Push",
            value="BOOT",
            footprint="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
            sch_x=292.1,
            sch_y=190.5,
            pin_nets={"1": "BOOT", "2": "GND"},
            pcb_x=-28.5,
            pcb_y=13.5,
            pcb_angle=0.0,
            lcsc_part="C318887",
        ),
        ComponentSpec(
            ref="R_BOOT",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=330.2,
            sch_y=190.5,
            pin_nets={"1": "+3V3", "2": "BOOT"},
            pcb_x=-14.5,
            pcb_y=15.0,
            pcb_angle=90.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="SW_CFG",
            lib_id="Switch:SW_Push",
            value="EVQP7C01P",
            footprint="Button_Switch_SMD:SW_SPST_EVQP7C",
            sch_x=330.2,
            sch_y=152.4,
            pin_nets={"1": "BTN_CFG", "2": "GND"},
            pcb_x=-14.5,
            pcb_y=-23.45,
            pcb_angle=180.0,
            lcsc_part="C388883",
        ),
        ComponentSpec(
            ref="R_CFG",
            lib_id="Device:R",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=368.3,
            sch_y=152.4,
            pin_nets={"1": "+3V3", "2": "BTN_CFG"},
            pcb_x=-14.5,
            pcb_y=-16.5,
            pcb_angle=0.0,
            lcsc_part="C25804",
        ),
        ComponentSpec(
            ref="U_LVL",
            lib_id="Logic_LevelTranslator:SN74LV1T34",
            value="SN74LV1T34DBVR",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            sch_x=254.0,
            sch_y=114.3,
            pin_nets={"1": None, "2": "RGB_DIN", "3": "GND", "4": "RGB_DIN_5V", "5": "V_SW"},
            pcb_x=13.0,
            pcb_y=-11.5,
            pcb_angle=0.0,
            lcsc_part="C100024",
        ),
        ComponentSpec(
            ref="D_RGB",
            lib_id="LED:WS2812B",
            value="SK6812-B (WS2812B)",
            footprint="LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
            sch_x=330.2,
            sch_y=114.3,
            pin_nets={"1": "V_SW", "2": None, "3": "GND", "4": "RGB_DIN_R"},
            pcb_x=14.5,
            pcb_y=-20.8,
            pcb_angle=0.0,
            lcsc_part="C5380881",
        ),
        ComponentSpec(
            ref="R_RGB",
            lib_id="Device:R",
            value="330R",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=292.1,
            sch_y=114.3,
            pin_nets={"1": "RGB_DIN_5V", "2": "RGB_DIN_R"},
            pcb_x=13.0,
            pcb_y=-15.5,
            pcb_angle=0.0,
            lcsc_part="C23138",
        ),
        ComponentSpec(
            ref="R_SCK",
            lib_id="Device:R",
            value="33R",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=254.0,
            sch_y=88.9,
            pin_nets={"1": "SPI_SCK_MCU", "2": "SPI_SCK"},
            pcb_x=0.65,
            pcb_y=-4.5,
            pcb_angle=90.0,
            lcsc_part="C23140",
        ),
        ComponentSpec(
            ref="C_RGB",
            lib_id="Device:C",
            value="100nF",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            sch_x=368.3,
            sch_y=114.3,
            pin_nets={"1": "V_SW", "2": "GND"},
            pcb_x=16.5,
            pcb_y=-15.5,
            pcb_angle=0.0,
            lcsc_part="C14663",
        ),
        # External Connectors
        ComponentSpec(
            ref="J_ENC_X",
            lib_id="Connector_Generic_MountingPin:Conn_01x05_MountingPin",
            value="JST-GH 5P",
            footprint="Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
            sch_x=266.7,
            sch_y=50.8,
            pin_nets={
                "1": "+3V3", "2": "GND", "3": "SPI_SCK", "4": "SPI_MISO", "5": "CS_X", "MP": "GND",
            },
            pcb_x=-31.9,
            pcb_y=4.8,
            pcb_angle=270.0,
            lcsc_part="C189896",
        ),
        ComponentSpec(
            ref="J_ENC_Y",
            lib_id="Connector_Generic_MountingPin:Conn_01x05_MountingPin",
            value="JST-GH 5P",
            footprint="Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
            sch_x=304.8,
            sch_y=50.8,
            pin_nets={
                "1": "+3V3", "2": "GND", "3": "SPI_SCK", "4": "SPI_MISO", "5": "CS_Y", "MP": "GND",
            },
            pcb_x=31.9,
            pcb_y=-10.0,
            pcb_angle=90.0,
            lcsc_part="C189896",
        ),
        ComponentSpec(
            ref="J_GRIP",
            lib_id="Connector_Generic_MountingPin:Conn_01x08_MountingPin",
            value="JST-GH 8P",
            footprint="Connector_JST:JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal",
            sch_x=355.6,
            sch_y=50.8,
            pin_nets={
                "1": "+3V3", "2": "GND", "3": "SPI_SCK", "4": "SPI_MISO",
                "5": "CS_R1", "6": "CS_R2", "7": "I2C_SDA", "8": "I2C_SCL", "MP": "GND",
            },
            pcb_x=31.9,
            pcb_y=7.0,
            pcb_angle=90.0,
            lcsc_part="C18077724",
        ),
        ComponentSpec(
            ref="J_CONSOLE",
            lib_id="Connector_Generic:Conn_02x10_Odd_Even",
            value="CONSOLE 2x10",
            footprint="Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical",
            sch_x=393.7,
            sch_y=114.3,
            pin_nets={
                "1": "+3V3", "2": "+3V3",
                "3": "GND", "4": "GND",
                "5": "POT1", "6": "POT2",
                "7": "POT3", "8": "GND",
                "9": "ENC1_A", "10": "ENC1_B",
                "11": "ENC1_SW", "12": "GND",
                "13": "ENC2_A", "14": "ENC2_B",
                "15": "ENC2_SW", "16": "GND",
                "17": "I2C_SDA", "18": "I2C_SCL",
                "19": "+3V3", "20": "GND",
            },
            pcb_x=19.0,
            pcb_y=-11.43,
            pcb_angle=0.0,
            lcsc_part="C124375",
            in_bom=False,
            exclude_from_pos=True,
        ),
        # On-board 4.7k I2C Pull-Ups (enables standalone Side Console operation without external pull-ups)
        ComponentSpec(
            ref="R_SDA",
            lib_id="Device:R",
            value="4.7k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=317.5,
            sch_y=266.7,
            pin_nets={"1": "+3V3", "2": "I2C_SDA"},
            pcb_x=14.5,
            pcb_y=15.5,
            pcb_angle=90.0,
            lcsc_part="C23162",
        ),
        ComponentSpec(
            ref="R_SCL",
            lib_id="Device:R",
            value="4.7k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            sch_x=342.9,
            sch_y=266.7,
            pin_nets={"1": "+3V3", "2": "I2C_SCL"},
            pcb_x=18.5,
            pcb_y=15.5,
            pcb_angle=90.0,
            lcsc_part="C23162",
        ),
        # 3x 1.2mm SMD UART0 Recovery Test Pads (F.Cu, excluded from BOM & CPL -> $0 PCBA cost)
        ComponentSpec(
            ref="TP_TX0",
            lib_id="Connector:TestPoint",
            value="TX0",
            footprint="TestPoint:TestPoint_Pad_D1.2mm",
            sch_x=368.3,
            sch_y=266.7,
            pin_nets={"1": "UART0_TX"},
            pcb_x=-8.50,
            pcb_y=-4.50,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="TP_RX0",
            lib_id="Connector:TestPoint",
            value="RX0",
            footprint="TestPoint:TestPoint_Pad_D1.2mm",
            sch_x=381.0,
            sch_y=266.7,
            pin_nets={"1": "UART0_RX"},
            pcb_x=-5.96,
            pcb_y=-4.50,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        ComponentSpec(
            ref="TP_GND",
            lib_id="Connector:TestPoint",
            value="GND",
            footprint="TestPoint:TestPoint_Pad_D1.2mm",
            sch_x=393.7,
            sch_y=266.7,
            pin_nets={"1": "GND"},
            pcb_x=-3.42,
            pcb_y=-4.50,
            pcb_angle=0.0,
            in_bom=False,
            exclude_from_pos=True,
            hide_ref=True,
        ),
        # 4x M3 Mounting Holes
        ComponentSpec("H1", "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", 342.9, 215.9, pin_nets={"1": "GND"}, pcb_x=-31.0, pcb_y=-21.0, in_bom=False, exclude_from_pos=True, hide_ref=True),
        ComponentSpec("H2", "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", 368.3, 215.9, pin_nets={"1": "GND"}, pcb_x=31.0, pcb_y=-21.0, in_bom=False, exclude_from_pos=True, hide_ref=True),
        ComponentSpec("H3", "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", 342.9, 241.3, pin_nets={"1": "GND"}, pcb_x=-31.0, pcb_y=21.0, in_bom=False, exclude_from_pos=True, hide_ref=True),
        ComponentSpec("H4", "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", 368.3, 241.3, pin_nets={"1": "GND"}, pcb_x=31.0, pcb_y=21.0, in_bom=False, exclude_from_pos=True, hide_ref=True),
    ]

    for c in comps:
        sch.add_component(c)
    sch.write_files(out_dir)

    pcb = PCBBuilder(
        board_name="main_controller",
        width_mm=70.0,
        height_mm=50.0,
        fp_loader=fp_loader,
        sch_root_uuid=sch.root_uuid,
        grid_step=0.25,
        clearance=0.16,
    )
    for c in comps:
        pcb.add_footprint(
            fp_id=c.footprint,
            ref=c.ref,
            value=c.value,
            x=c.pcb_x,
            y=c.pcb_y,
            angle=c.pcb_angle,
            pin_nets=c.pin_nets,
            sch_sym_uuid=c.sch_uuid,
            lcsc_part=c.lcsc_part,
            hide_ref=c.hide_ref,
            exclude_from_pos=c.exclude_from_pos,
            exclude_from_bom=not c.in_bom,
            nc_pin_names=_nc_pin_names(sym_cache, c),
        )

    # Strict zero-copper antenna keepout zone on F.Cu & B.Cu under ESP32-S3-WROOM-1 antenna
    pcb.add_keepout(KeepoutRect(x_min=-24.0, y_min=18.8, x_max=24.0, y_max=25.0, layers=("F.Cu", "B.Cu")))
    pcb.add_silk_text("ANTENNA KEEPOUT", 0.0, 22.0, 0.9, "F.SilkS")
    # Pin-1 polarity silkscreen markers for every JST-GH, JST-PH, and J_CONSOLE header
    pcb.add_silk_text("1:+3V3", -30.6, -1.8, 0.8, "F.SilkS")    # J_ENC_X Pin 1
    pcb.add_silk_text("1:+3V3", 30.4, -2.9, 0.8, "F.SilkS")     # J_ENC_Y Pin 1
    pcb.add_silk_text("1", 28.0, -7.5, 0.8, "F.SilkS")          # J_ENC_Y Pad 1
    pcb.add_silk_text("1:+3V3", 26.2, 11.4, 0.8, "F.SilkS")     # J_GRIP Pin 1
    pcb.add_silk_text("1:+", -27.2, -15.8, 0.8, "F.SilkS")      # J_BAT Pin 1 (VBAT+)
    pcb.add_silk_text("2:-", -26.2, -5.8, 0.8, "F.SilkS")       # J_BAT Pin 2 (GND)
    pcb.add_silk_text("1", 17.0, -11.43, 0.8, "F.SilkS")        # J_CONSOLE Pin 1
    pcb.add_silk_text("HAND-SOLDER", 25.4, 0.0, 0.8, "F.SilkS", angle=90.0)
    # UART0 recovery test pad silkscreen labels
    pcb.add_silk_text("TX0", -8.50, -6.30, 0.8, "F.SilkS")
    pcb.add_silk_text("RX0", -5.96, -6.30, 0.8, "F.SilkS")
    pcb.add_silk_text("GND", -3.42, -6.30, 0.8, "F.SilkS")
    pcb.add_silk_text("UART0", -5.96, -7.80, 0.8, "F.SilkS")
    pcb.add_silk_text("heavy-sim-cockpit MAIN v1.0", -20.0, -23.0, 0.8, "B.SilkS")

    # Pre-place GND vias, tie J_CONSOLE GND pins locally to B.Cu GND vias, and fan out U1/JST pads
    pcb.pre_place_gnd_vias()
    pcb.add_track(19.0, -8.89, 21.54, -8.89, 0.30, "F.Cu", "GND")
    pcb.add_track(19.0, -8.89, 21.54, -8.89, 0.30, "B.Cu", "GND")
    pcb.add_track(21.54, 11.43, 21.54, 13.4, 0.30, "F.Cu", "GND")
    pcb.add_track(21.54, 11.43, 21.54, 13.4, 0.30, "B.Cu", "GND")
    pcb.add_via(21.54, 13.4, "GND", size=0.55, drill=0.30)
    for gy in (-8.89, -3.81, 1.27, 6.35, 11.43):
        pcb.add_track(21.54, gy, 23.2, gy, 0.25, "B.Cu", "GND")
        pcb.add_via(23.2, gy, "GND", size=0.55, drill=0.30)

    u1_pads = [p for p in pcb.pads if abs(p.wx) <= 9.2 and -0.8 <= p.wy <= 17.5 and p.net_name and not p.net_name.startswith("unconnected-") and p.net_name != "GND"]
    for p in u1_pads:
        if p.wx < -8.0:
            ex, ey = round(p.wx - 1.75, 4), round(p.wy, 4)
        elif p.wx > 8.0:
            ex, ey = round(p.wx + 1.75, 4), round(p.wy, 4)
        elif p.wy < 0.2:
            ex, ey = round(p.wx, 4), round(p.wy - 1.75, 4)
        else:
            continue
        if pcb._seg_clear(p.wx, p.wy, ex, ey, 0.20, "F.Cu", p.net_name):
            pcb.add_track(p.wx, p.wy, ex, ey, 0.20, "F.Cu", p.net_name)
            pcb.pad_anchors[id(p)] = (ex, ey, ["F.Cu"])

    # Fan out JST-GH side-edge connector signal pads straight inward 1.75mm so adjacent traces never box pins in
    jst_pads = [p for p in pcb.pads if abs(p.wx) > 29.0 and p.net_name and not p.net_name.startswith("unconnected-") and p.net_name != "GND" and p.sx < 2.0 and p.sy < 2.0]
    for p in jst_pads:
        ex = round(p.wx - 1.75 if p.wx > 0 else p.wx + 1.75, 4)
        ey = round(p.wy, 4)
        if pcb._seg_clear(p.wx, p.wy, ex, ey, 0.20, "F.Cu", p.net_name):
            pcb.add_track(p.wx, p.wy, ex, ey, 0.20, "F.Cu", p.net_name)
            pcb.pad_anchors[id(p)] = (ex, ey, ["F.Cu"])

    failures: list[str] = []
    route_order = [
        ("USB_DM_RAW", 0.16),
        ("USB_DP_RAW", 0.16),
        ("VBUS", 0.22),
        ("USB_CC1", 0.20),
        ("USB_CC2", 0.20),
        ("USB_DP", 0.20),
        ("USB_DM", 0.20),
        ("CHG_PROG", 0.22),
        ("CHG_STAT", 0.22),
        ("CHRG_LED_A", 0.22),
        ("PWR_LED_A", 0.22),
        ("RGB_DIN_R", 0.22),
        ("RGB_DIN_5V", 0.22),
        ("RGB_DIN", 0.22),
        ("SPI_MISO", 0.20),
        ("SPI_SCK_MCU", 0.20),
        ("SPI_SCK", 0.20),
        ("BTN_CFG", 0.20),
        ("EN", 0.22),
        ("BOOT", 0.22),
        ("VBAT_ADC", 0.22),
        ("CS_X", 0.20),
        ("CS_Y", 0.20),
        ("CS_R1", 0.20),
        ("CS_R2", 0.20),
        ("I2C_SDA", 0.20),
        ("I2C_SCL", 0.20),
        ("UART0_TX", 0.20),
        ("UART0_RX", 0.20),
        ("POT1", 0.20),
        ("POT3", 0.20),
        ("ENC1_A", 0.20),
        ("ENC1_B", 0.20),
        ("ENC1_SW", 0.20),
        ("ENC2_A", 0.20),
        ("ENC2_B", 0.20),
        ("ENC2_SW", 0.20),
        ("POT2", 0.20),
        ("V_SYS", 0.30),
        ("V_SW", 0.30),
        ("VBAT", 0.30),
        ("+3V3", 0.25),
    ]
    for net, w in route_order:
        failures.extend(pcb.route_net_mst(net, width=w))

    pcb.add_gnd_vias_near_smd_pads()
    pcb.add_gnd_stitching_vias(48)
    # Bridge any interior GND islands (U1 thermal pad, J_CONSOLE, MCU caps) to perimeter M3 GND pads
    corners = [(-31.0, -21.0), (31.0, -21.0), (-31.0, 21.0), (31.0, 21.0)]
    gnd_interior = [
        p for p in pcb.pads
        if p.net_name == "GND" and abs(p.wx) < 28.0 and abs(p.wy) < 19.5
    ]
    # Pick unique pads spaced > 3mm apart to bridge to nearest corner GND hole
    bridged_pts: list[tuple[float, float]] = []
    for p in gnd_interior:
        if any(math.hypot(p.wx - bx, p.wy - by) < 3.5 for bx, by in bridged_pts):
            continue
        layers = ["F.Cu", "B.Cu"] if "*.Cu" in p.layers else ["F.Cu"]
        for cx, cy in sorted(corners, key=lambda c: math.hypot(c[0] - p.wx, c[1] - p.wy))[:2]:
            if pcb.route_pair_astar(p.wx, p.wy, layers, cx, cy, ["F.Cu", "B.Cu"], "GND", width=0.22):
                bridged_pts.append((p.wx, p.wy))
                break

    if failures:
        raise RuntimeError(f"main_controller routing failures ({len(failures)}): {failures[:10]}")

    pcb.add_gnd_zones(margin=0.35)
    pcb.write_pcb(out_dir / "main_controller.kicad_pcb")

    # Export mechanical alignment coordinates for CAD verification
    comp_map = {c.ref: c for c in comps}
    mech_specs: dict[str, tuple[float, float, float, str]] = {
        "J_USB": (1.58, 11.5, 5.2, "USB-C receptacle centered on rear edge (shell overhang 0.5mm past Y=-25.0)"),
        "SW_PWR": (0.7, 9.5, 5.2, "SPDT slide switch actuator facing -Y rear edge (slider overhang 0.35mm past Y=-25.0)"),
        "SW_CFG": (0.675, 4.6, 4.6, "EVQP7C01P right-angle tactile switch actuator facing -Y rear edge (tip at Y=-25.55)"),
        "D_RGB": (0.785, 4.0, 4.0, "SK6812-B (WS2812B-compatible, zero MSL-5 baking) top-emitting status LED behind light-pipe window"),
        "U1": (1.55, 18.0, 25.5, "ESP32-S3-WROOM-1-N8R8 module; PCB antenna overhanging/inside +Y keepout (Y>=18.8)"),
        "H1": (0.0, 3.2, 3.2, "M3 mounting hole bottom-left"),
        "H2": (0.0, 3.2, 3.2, "M3 mounting hole bottom-right"),
        "H3": (0.0, 3.2, 3.2, "M3 mounting hole top-left"),
        "H4": (0.0, 3.2, 3.2, "M3 mounting hole top-right"),
    }
    coords_payload = {
        "board": "main_controller",
        "board_w_mm": 70.0,
        "board_h_mm": 50.0,
        "pcb_thickness_mm": 1.6,
        "rear_edge_y_kicad": -25.0,
        "front_edge_y_kicad": 25.0,
        "components": {
            ref: {
                "x_kicad": round(comp_map[ref].pcb_x, 4),
                "y_kicad": round(comp_map[ref].pcb_y, 4),
                "angle_deg": round(comp_map[ref].pcb_angle, 2),
                "z_center_above_pcb_mm": z_c,
                "opening_w_mm": ow,
                "opening_h_mm": oh,
                "notes": note,
            }
            for ref, (z_c, ow, oh, note) in mech_specs.items()
        },
    }
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    coords_path = reports_dir / "rear_edge_coords.json"
    coords_path.write_text(json.dumps(coords_payload, indent=2) + "\n", encoding="utf-8", newline="\n")

    return comps, pcb


def export_jlcpcb_and_reports(
    board_name: str,
    board_dir: Path,
    comps: list[ComponentSpec],
    kicad_cli: Path,
) -> dict[str, Any]:
    sch_path = board_dir / f"{board_name}.kicad_sch"
    pcb_path = board_dir / f"{board_name}.kicad_pcb"
    reports_dir = board_dir / "reports"
    jlcpcb_dir = board_dir / "jlcpcb"
    renders_dir = board_dir / "renders"
    gerber_tmp = jlcpcb_dir / "_gerber_tmp"
    for d in (reports_dir, jlcpcb_dir, renders_dir, gerber_tmp):
        d.mkdir(parents=True, exist_ok=True)

    # 1. ERC
    erc_json = reports_dir / f"{board_name}_erc.json"
    res_erc = _run_cmd([str(kicad_cli), "sch", "erc", "--format", "json", "--output", str(erc_json), str(sch_path)])
    if res_erc.returncode != 0:
        raise RuntimeError(f"kicad-cli sch erc failed for {board_name}: {res_erc.stderr}")

    # 2. DRC (refill zones + save board + schematic parity)
    drc_json = reports_dir / f"{board_name}_drc.json"
    res_drc = _run_cmd([
        str(kicad_cli), "pcb", "drc",
        "--format", "json",
        "--schematic-parity",
        "--refill-zones",
        "--save-board",
        "--output", str(drc_json),
        str(pcb_path),
    ])
    if res_drc.returncode != 0:
        raise RuntimeError(f"kicad-cli pcb drc failed for {board_name}: {res_drc.stderr}")

    erc_data = json.loads(erc_json.read_text(encoding="utf-8"))
    drc_data = json.loads(drc_json.read_text(encoding="utf-8"))

    erc_errors = sum(
        1 for sh in erc_data.get("sheets", []) for v in sh.get("violations", []) if v.get("severity") == "error"
    )
    erc_warnings = sum(
        1 for sh in erc_data.get("sheets", []) for v in sh.get("violations", []) if v.get("severity") == "warning"
    )
    drc_errors = sum(1 for v in drc_data.get("violations", []) if v.get("severity") == "error")
    drc_warnings = sum(1 for v in drc_data.get("violations", []) if v.get("severity") == "warning")
    drc_unconnected = len(drc_data.get("unconnected_items", []))
    drc_parity = len(drc_data.get("schematic_parity", []))

    # 3. Gerbers + Drill -> ZIP
    res_g = _run_cmd([
        str(kicad_cli), "pcb", "export", "gerbers",
        "--output", str(gerber_tmp),
        "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts",
        "--subtract-soldermask",
        str(pcb_path),
    ])
    if res_g.returncode != 0:
        raise RuntimeError(f"gerbers export failed: {res_g.stderr}")

    res_d = _run_cmd([
        str(kicad_cli), "pcb", "export", "drill",
        "--output", str(gerber_tmp) + "/",
        "--format", "excellon",
        "--excellon-units", "mm",
        "--generate-map",
        "--map-format", "gerberx2",
        str(pcb_path),
    ])
    if res_d.returncode != 0:
        raise RuntimeError(f"drill export failed: {res_d.stderr}")

    zip_path = jlcpcb_dir / f"{board_name}_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(gerber_tmp.iterdir()):
            if f.is_file():
                zf.write(f, arcname=f.name)
                f.unlink()
    gerber_tmp.rmdir()

    # 4. JLCPCB BOM CSV (grouped by Footprint + JLCPCB Part # so identical parts like SW_BOOT/SW_RST merge cleanly)
    bom_path = jlcpcb_dir / f"{board_name}_bom_jlcpcb.csv"
    groups: dict[tuple[str, str], tuple[list[str], list[str]]] = {}
    for c in comps:
        if not c.in_bom:
            continue
        pkg = c.footprint.split(":", 1)[-1]
        key = (pkg, c.lcsc_part)
        vals, refs = groups.setdefault(key, ([], []))
        if c.value not in vals:
            vals.append(c.value)
        refs.append(c.ref)
    with bom_path.open("w", newline="", encoding="utf-8") as bf:
        w = csv.writer(bf, lineterminator="\n")
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
        for (pkg, lcsc), (vals, refs) in groups.items():
            if len(vals) > 1:
                comment = "TS-1187A" if lcsc == "C318887" else " / ".join(sorted(vals))
            else:
                comment = vals[0]
            w.writerow([comment, ",".join(refs), pkg, lcsc])

    # 5. JLCPCB CPL CSV via kicad-cli export pos -> JLCPCB header format
    pos_tmp = jlcpcb_dir / "_pos_tmp.csv"
    res_p = _run_cmd([
        str(kicad_cli), "pcb", "export", "pos",
        "--format", "csv",
        "--units", "mm",
        "--side", "both",
        "--exclude-dnp",
        "--output", str(pos_tmp),
        str(pcb_path),
    ])
    if res_p.returncode != 0:
        raise RuntimeError(f"pos export failed: {res_p.stderr}")

    cpl_path = jlcpcb_dir / f"{board_name}_cpl_jlcpcb.csv"
    comp_by_ref = {c.ref: c for c in comps}
    offsets_applied: list[str] = []
    preview_checklist: list[str] = []
    with pos_tmp.open("r", encoding="utf-8") as pf, cpl_path.open("w", newline="", encoding="utf-8") as cf:
        reader = csv.DictReader(pf)
        writer = csv.writer(cf, lineterminator="\n")
        writer.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for row in reader:
            ref = row["Ref"].strip()
            comp = comp_by_ref.get(ref)
            if not comp or not comp.lcsc_part:
                raise RuntimeError(f"CPL part {board_name}:{ref} missing ComponentSpec or LCSC Part #")
            if comp.lcsc_part not in JLCPCB_ROTATION_OFFSETS:
                raise RuntimeError(f"LCSC Part {comp.lcsc_part} ({board_name}:{ref}) missing from JLCPCB_ROTATION_OFFSETS")
            rule = JLCPCB_ROTATION_OFFSETS[comp.lcsc_part]
            if rule["footprint"] != comp.footprint:
                raise RuntimeError(
                    f"Footprint mismatch for {comp.lcsc_part} ({board_name}:{ref}): "
                    f"expected {rule['footprint']}, got {comp.footprint}"
                )
            side = row.get("Side", "top").strip().lower()
            layer = "Top" if side == "top" else "Bottom"
            raw_rot = float(row["Rot"])
            offset_deg = float(rule["offset_deg"])
            dx_local = float(rule.get("dx_local_mm", 0.0))
            dy_local = float(rule.get("dy_local_mm", 0.0))
            if dx_local != 0.0 or dy_local != 0.0:
                rad = math.radians(-comp.pcb_angle)
                wx = comp.pcb_x + dx_local * math.cos(rad) - dy_local * math.sin(rad)
                wy = comp.pcb_y + dx_local * math.sin(rad) + dy_local * math.cos(rad)
                mid_x, mid_y = wx, -wy
            else:
                mid_x, mid_y = float(row["PosX"]), float(row["PosY"])
            if side == "bottom":
                adj_rot = (180.0 - raw_rot + offset_deg) % 360.0
            else:
                adj_rot = (raw_rot + offset_deg) % 360.0
            if offset_deg != 0.0 or dx_local != 0.0 or dy_local != 0.0:
                offsets_applied.append(
                    f"{ref}({comp.lcsc_part}): kicad=({comp.pcb_x:.2f},{-comp.pcb_y:.2f},{raw_rot:.2f}) "
                    f"-> cpl=({mid_x:.4f},{mid_y:.4f},{adj_rot:.2f})"
                )
            if rule.get("verify_3d"):
                preview_checklist.append(
                    f"{board_name}:{ref} ({comp.value}, {comp.lcsc_part}, {row['Package']}) -> "
                    f"CPL pos=({mid_x:.4f},{mid_y:.4f}) rot={adj_rot:.2f} [offset +{offset_deg:.0f}] | {rule['note']}"
                )
            writer.writerow([
                ref,
                row["Val"],
                row["Package"],
                f"{mid_x:.4f}mm",
                f"{mid_y:.4f}mm",
                f"{adj_rot:.2f}",
                layer,
            ])
    pos_tmp.unlink()

    hand_solder_parts = [
        f"{c.ref} ({c.value}, {c.lcsc_part})"
        for c in comps
        if c.on_board and not c.in_bom and c.lcsc_part
    ]

    # 6. SVG Top & Bottom Renders
    res_svg_t = _run_cmd([
        str(kicad_cli), "pcb", "export", "svg",
        "--output", str(renders_dir / f"{board_name}_top.svg"),
        "--layers", "F.Cu,F.Mask,F.Silkscreen,Edge.Cuts",
        "--exclude-drawing-sheet",
        "--page-size-mode", "2",
        str(pcb_path),
    ])
    if res_svg_t.returncode != 0:
        raise RuntimeError(f"top svg export failed: {res_svg_t.stderr}")

    res_svg_b = _run_cmd([
        str(kicad_cli), "pcb", "export", "svg",
        "--output", str(renders_dir / f"{board_name}_bottom.svg"),
        "--layers", "B.Cu,B.Mask,B.Silkscreen,Edge.Cuts",
        "--mirror",
        "--exclude-drawing-sheet",
        "--page-size-mode", "2",
        str(pcb_path),
    ])
    if res_svg_b.returncode != 0:
        raise RuntimeError(f"bottom svg export failed: {res_svg_b.stderr}")

    # Normalize generated text files (KiCad CLI outputs) to strict LF
    for p in board_dir.rglob("*"):
        if p.is_file() and p.suffix.lower() in (".json", ".csv", ".svg", ".kicad_pcb", ".kicad_sch", ".kicad_pro"):
            raw_bytes = p.read_bytes()
            if b"\r\n" in raw_bytes:
                p.write_bytes(raw_bytes.replace(b"\r\n", b"\n"))

    return {
        "erc_errors": erc_errors,
        "erc_warnings": erc_warnings,
        "drc_errors": drc_errors,
        "drc_warnings": drc_warnings,
        "drc_unconnected": drc_unconnected,
        "drc_parity": drc_parity,
        "offsets_applied": offsets_applied,
        "preview_checklist": preview_checklist,
        "hand_solder_parts": hand_solder_parts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate all 3 heavy-sim-cockpit KiCad 10 PCBs and JLCPCB packages.")
    parser.add_argument("--kicad-cli", default=None, help="Optional path to kicad-cli executable.")
    parser.add_argument("--kicad-share", default=None, help="Optional path to KiCad share/kicad directory.")
    parser.add_argument("--boards", nargs="*", default=["mt6701_sensor_pod", "grip_control_pcb", "main_controller"])
    args = parser.parse_args()

    kicad_cli = find_kicad_cli(args.kicad_cli)
    kicad_share = find_kicad_share(kicad_cli, args.kicad_share)
    pcb_root = _repo_pcb_dir()

    sym_cache = SymbolLibraryCache(kicad_share / "symbols")
    sym_cache.register_custom("Sensor_Magnetic:MT6701CT-STD", make_mt6701_symbol())
    sym_cache.register_custom("Switch:SW_SPDT_SH", make_sw_spdt_shield_symbol())
    sym_cache.register_custom("Logic_LevelTranslator:SN74LV1T34", make_sn74lv1t34_symbol())
    fp_loader = FootprintLoader(kicad_share / "footprints")
    fp_loader.register_custom("TestPoint:TestPoint_Pad_D1.2mm", make_smd_testpoint_footprint(1.2))

    builders = {
        "mt6701_sensor_pod": build_mt6701_sensor_pod,
        "grip_control_pcb": build_grip_control_pcb,
        "main_controller": build_main_controller,
    }

    all_ok = True
    all_preview_items: list[str] = []
    for bname in args.boards:
        print(f"=== Generating {bname} ===")
        bdir = pcb_root / bname
        comps, _ = builders[bname](bdir, sym_cache, fp_loader)
        stats = export_jlcpcb_and_reports(bname, bdir, comps, kicad_cli)
        summary_counts = {k: v for k, v in stats.items() if isinstance(v, int)}
        print(f"  {bname}: {summary_counts}")
        if stats["offsets_applied"]:
            print(f"  CPL Rotation Offsets Applied ({len(stats['offsets_applied'])}):")
            for item in stats["offsets_applied"]:
                print(f"    - {item}")
        if stats["hand_solder_parts"]:
            print(
                f"  Economic PCBA Hand-Solder / DNP Excluded from SMT BOM & CPL: "
                f"{', '.join(stats['hand_solder_parts'])}"
            )
        if bname == "main_controller":
            print(
                "  J_USB (C165948, HRO TYPE-C-31-M-12): attr=smd w/ mechanical shield tabs — "
                "JLCPCB Economic SMT-only compliant (reflowed pin-in-paste; optional hand-touch reinforcement)"
            )
        all_preview_items.extend(stats["preview_checklist"])
        if (
            stats["erc_errors"]
            or stats["erc_warnings"]
            or stats["drc_errors"]
            or stats["drc_warnings"]
            or stats["drc_unconnected"]
            or stats["drc_parity"]
        ):
            all_ok = False

    if all_preview_items:
        print("\n=== JLCPCB 3D Preview Orientation Verification Checklist ===")
        for item in all_preview_items:
            print(f"  [ ] {item}")

    return 0 if all_ok else 2


if __name__ == "__main__":
    sys.exit(main())
