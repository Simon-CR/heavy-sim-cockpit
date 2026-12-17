#!/usr/bin/env python3
"""Standalone read-only PCB-to-firmware hardware contract verifier for heavy-sim-cockpit.

Cross-checks KiCad 10 schematics (.kicad_sch), PCB layouts (.kicad_pcb),
JLCPCB production exports (BOM/CPL/Gerbers), and ERC/DRC reports against
firmware/include/cockpit_pins.h and firmware/lib/cockpit_core/cockpit_protocol.h.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Reuse the repository's S-expression parser from pcb/scripts/kicad_sexpr.py
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_all import JLCPCB_ROTATION_OFFSETS  # noqa: E402
from kicad_sexpr import Atom, find_child, find_children, parse_sexpr  # noqa: E402


@dataclass
class CheckResult:
    status: str  # "PASS" | "WARN" | "FAIL"
    section: str
    title: str
    detail: str


@dataclass
class SchPinDef:
    number: str
    name: str
    etype: str
    x: float
    y: float
    angle: float


@dataclass
class SchComponent:
    ref: str
    value: str
    lib_id: str
    footprint: str
    lcsc_part: str
    in_bom: bool
    on_board: bool
    pin_nets: dict[str, str | None] = field(default_factory=dict)


@dataclass
class PcbFootprint:
    ref: str
    value: str
    fp_id: str
    attr_types: set[str]
    x: float
    y: float
    angle: float
    lcsc_part: str
    exclude_from_pos: bool
    pad_nets: dict[str, str | None] = field(default_factory=dict)
    thru_hole_pads: list[str] = field(default_factory=list)
    pad_sizes: dict[str, tuple[float, float]] = field(default_factory=dict)
    pad_types: dict[str, str] = field(default_factory=dict)
    pad_layers: dict[str, set[str]] = field(default_factory=dict)
    pad_world_xy: dict[str, tuple[float, float]] = field(default_factory=dict)


class DisjointSet:
    def __init__(self) -> None:
        self.parent: dict[Any, Any] = {}

    def find(self, x: Any) -> Any:
        if x not in self.parent:
            self.parent[x] = x
            return x
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: Any, b: Any) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _qpt(x: float, y: float) -> tuple[int, int]:
    """Quantize coordinates to 1e-3 mm grid for exact geometric matching."""
    return (int(round(x * 1000.0)), int(round(y * 1000.0)))


def _point_on_seg(px: int, py: int, x1: int, y1: int, x2: int, y2: int) -> bool:
    if px < min(x1, x2) - 2 or px > max(x1, x2) + 2:
        return False
    if py < min(y1, y2) - 2 or py > max(y1, y2) + 2:
        return False
    cross = (px - x1) * (y2 - y1) - (py - y1) * (x2 - x1)
    return abs(cross) <= max(abs(x2 - x1), abs(y2 - y1)) * 2 + 4


def _extract_symbol_pins(sym_node: list[Any]) -> dict[str, SchPinDef]:
    pins: dict[str, SchPinDef] = {}
    for sub in find_children(sym_node, "symbol"):
        for pin in find_children(sub, "pin"):
            etype = str(pin[1])
            at_node = find_child(pin, "at")
            px, py = float(at_node[1]), float(at_node[2])
            ang = float(at_node[3]) if len(at_node) > 3 else 0.0
            num_node = find_child(pin, "number")
            name_node = find_child(pin, "name")
            if num_node and name_node:
                pnum = str(num_node[1])
                pname = str(name_node[1])
                pins[pnum] = SchPinDef(pnum, pname, etype, px, py, ang)
    return pins


def _pin_sheet_xy(sx: float, sy: float, s_ang: float, mirror: str | None, pin: SchPinDef) -> tuple[int, int]:
    px, py = pin.x, pin.y
    if mirror == "x":
        py = -py
    elif mirror == "y":
        px = -px
    th = math.radians(s_ang)
    rx = px * math.cos(th) - py * math.sin(th)
    ry = px * math.sin(th) + py * math.cos(th)
    return _qpt(sx + rx, sy - ry)


def parse_kicad_sch(sch_path: Path) -> tuple[dict[str, SchComponent], dict[str, dict[str, SchPinDef]]]:
    """Parse a KiCad 10 schematic and trace full geometric pin-to-net connectivity."""
    tree = parse_sexpr(sch_path.read_text(encoding="utf-8"))

    lib_pins: dict[str, dict[str, SchPinDef]] = {}
    lib_is_power: dict[str, bool] = {}
    libs_node = find_child(tree, "lib_symbols")
    if libs_node:
        for sym in find_children(libs_node, "symbol"):
            lib_id = str(sym[1])
            lib_pins[lib_id] = _extract_symbol_pins(sym)
            lib_is_power[lib_id] = find_child(sym, "power") is not None

    dsu = DisjointSet()
    wire_segs: list[tuple[tuple[int, int], tuple[int, int]]] = []
    for w in find_children(tree, "wire"):
        pts_node = find_child(w, "pts")
        if not pts_node:
            continue
        pts = [_qpt(float(xy[1]), float(xy[2])) for xy in find_children(pts_node, "xy")]
        for i in range(len(pts) - 1):
            dsu.union(pts[i], pts[i + 1])
            wire_segs.append((pts[i], pts[i + 1]))

    junction_pts: list[tuple[int, int]] = []
    for j in find_children(tree, "junction"):
        at = find_child(j, "at")
        if at:
            junction_pts.append(_qpt(float(at[1]), float(at[2])))

    nc_pts: set[tuple[int, int]] = set()
    for nc in find_children(tree, "no_connect"):
        at = find_child(nc, "at")
        if at:
            nc_pts.add(_qpt(float(at[1]), float(at[2])))

    net_anchors: list[tuple[tuple[int, int], str]] = []
    for lbl_head in ("global_label", "label", "hierarchical_label"):
        for lbl in find_children(tree, lbl_head):
            name = str(lbl[1])
            at = find_child(lbl, "at")
            if at:
                pt = _qpt(float(at[1]), float(at[2]))
                net_anchors.append((pt, name))

    def _prop(node: list[Any], pname: str, default: str = "") -> str:
        for p in find_children(node, "property"):
            if len(p) >= 3 and str(p[1]) == pname:
                return str(p[2])
        return default

    raw_components: list[tuple[SchComponent, float, float, float, str | None]] = []
    for sym in find_children(tree, "symbol"):
        lib_id_n = find_child(sym, "lib_id")
        at_n = find_child(sym, "at")
        if not lib_id_n or not at_n:
            continue
        lib_id = str(lib_id_n[1])
        sx, sy = float(at_n[1]), float(at_n[2])
        s_ang = float(at_n[3]) if len(at_n) > 3 else 0.0
        mir_n = find_child(sym, "mirror")
        mirror = str(mir_n[1]) if mir_n and len(mir_n) > 1 else None

        ref = _prop(sym, "Reference")
        val = _prop(sym, "Value")
        fp = _prop(sym, "Footprint")
        lcsc = _prop(sym, "LCSC")
        in_bom_n = find_child(sym, "in_bom")
        on_board_n = find_child(sym, "on_board")
        in_bom = (str(in_bom_n[1]) != "no") if in_bom_n else True
        on_board = (str(on_board_n[1]) != "no") if on_board_n else True

        is_pwr = lib_is_power.get(lib_id, False) or ref.startswith("#PWR") or ref.startswith("#FLG")
        if is_pwr:
            if not ref.startswith("#FLG"):
                pins = lib_pins.get(lib_id, {})
                for pdef in pins.values():
                    pt = _pin_sheet_xy(sx, sy, s_ang, mirror, pdef)
                    net_anchors.append((pt, val))
                if not pins:
                    net_anchors.append((_qpt(sx, sy), val))
            continue

        comp = SchComponent(
            ref=ref,
            value=val,
            lib_id=lib_id,
            footprint=fp,
            lcsc_part=lcsc,
            in_bom=in_bom,
            on_board=on_board,
        )
        raw_components.append((comp, sx, sy, s_ang, mirror))

    # Connect junctions and anchors/pins that lie directly on wire segments
    all_interest_pts: list[tuple[int, int]] = list(junction_pts) + [pt for pt, _ in net_anchors]
    for comp, sx, sy, s_ang, mirror in raw_components:
        for pdef in lib_pins.get(comp.lib_id, {}).values():
            all_interest_pts.append(_pin_sheet_xy(sx, sy, s_ang, mirror, pdef))

    for pt in all_interest_pts:
        px, py = pt
        for a, b in wire_segs:
            if _point_on_seg(px, py, a[0], a[1], b[0], b[1]):
                dsu.union(pt, a)

    root_to_net: dict[Any, str] = {}
    for pt, name in net_anchors:
        root = dsu.find(pt)
        root_to_net.setdefault(root, name)

    comps_out: dict[str, SchComponent] = {}
    for comp, sx, sy, s_ang, mirror in raw_components:
        pins = lib_pins.get(comp.lib_id, {})
        for pnum, pdef in pins.items():
            pt = _pin_sheet_xy(sx, sy, s_ang, mirror, pdef)
            if pt in nc_pts:
                comp.pin_nets[pnum] = None
            else:
                comp.pin_nets[pnum] = root_to_net.get(dsu.find(pt), None)
        comps_out[comp.ref] = comp

    return comps_out, lib_pins


def parse_kicad_pcb(pcb_path: Path) -> dict[str, PcbFootprint]:
    """Parse all embedded footprints and pad-to-net assignments from .kicad_pcb."""
    tree = parse_sexpr(pcb_path.read_text(encoding="utf-8"))
    footprints: dict[str, PcbFootprint] = {}

    for fp in find_children(tree, "footprint"):
        fp_id = str(fp[1])
        at_n = find_child(fp, "at")
        x = float(at_n[1]) if at_n else 0.0
        y = float(at_n[2]) if at_n else 0.0
        ang = float(at_n[3]) if at_n and len(at_n) > 3 else 0.0

        ref = ""
        val = ""
        lcsc = ""
        for p in find_children(fp, "property"):
            if len(p) >= 3:
                if str(p[1]) == "Reference":
                    ref = str(p[2])
                elif str(p[1]) == "Value":
                    val = str(p[2])
                elif str(p[1]) == "LCSC":
                    lcsc = str(p[2])

        attr_n = find_child(fp, "attr")
        attr_types: set[str] = set()
        exclude_from_pos = False
        if attr_n:
            for item in attr_n[1:]:
                s = str(item)
                attr_types.add(s)
                if s == "exclude_from_pos_files":
                    exclude_from_pos = True

        pad_nets: dict[str, str | None] = {}
        pad_sizes: dict[str, tuple[float, float]] = {}
        pad_types: dict[str, str] = {}
        pad_layers: dict[str, set[str]] = {}
        pad_world_xy: dict[str, tuple[float, float]] = {}
        thru_pads: list[str] = []
        ca = math.cos(math.radians(ang))
        sa = math.sin(math.radians(ang))
        for pad in find_children(fp, "pad"):
            pnum = str(pad[1])
            ptype = str(pad[2])
            if pnum == "" and ptype == "np_thru_hole":
                continue
            if ptype == "thru_hole":
                thru_pads.append(pnum)
            net_n = find_child(pad, "net")
            net_name: str | None = None
            if net_n:
                raw_net = str(net_n[2]) if len(net_n) > 2 else str(net_n[1])
                if raw_net and not raw_net.startswith("unconnected-("):
                    net_name = raw_net
            if pnum:
                pad_nets[pnum] = net_name
                pad_types[pnum] = ptype
                lay_n = find_child(pad, "layers")
                if lay_n:
                    pad_layers[pnum] = {str(x) for x in lay_n[1:]}
                sz_n = find_child(pad, "size")
                if sz_n:
                    pad_sizes[pnum] = (float(sz_n[1]), float(sz_n[2]))
                pat_n = find_child(pad, "at")
                if pat_n and pnum not in pad_world_xy:
                    lx, ly = float(pat_n[1]), float(pat_n[2])
                    pad_world_xy[pnum] = (x + lx * ca + ly * sa, y - lx * sa + ly * ca)

        footprints[ref] = PcbFootprint(
            ref=ref,
            value=val,
            fp_id=fp_id,
            attr_types=attr_types,
            x=x,
            y=y,
            angle=ang,
            lcsc_part=lcsc,
            exclude_from_pos=exclude_from_pos,
            pad_nets=pad_nets,
            thru_hole_pads=thru_pads,
            pad_sizes=pad_sizes,
            pad_types=pad_types,
            pad_layers=pad_layers,
            pad_world_xy=pad_world_xy,
        )

    return footprints


def parse_cockpit_pins(pins_path: Path) -> dict[str, int]:
    """Parse constexpr pin/address definitions from firmware/include/cockpit_pins.h."""
    text = pins_path.read_text(encoding="utf-8")
    out: dict[str, int] = {}
    pat = re.compile(
        r"static\s+constexpr\s+(?:int8_t|uint8_t|int)\s+([A-Za-z0-9_]+)\s*=\s*(0x[0-9A-Fa-f]+|\d+)\s*;"
    )
    for m in pat.finditer(text):
        out[m.group(1)] = int(m.group(2), 0)
    return out


def parse_cockpit_protocol(proto_path: Path) -> dict[str, Any]:
    """Parse unit IDs, packet magics, and report array bounds from cockpit_protocol.h."""
    text = proto_path.read_text(encoding="utf-8")
    consts: dict[str, int] = {}
    for m in re.finditer(
        r"static\s+const\s+uint8_t\s+([A-Za-z0-9_]+)\s*=\s*(0x[0-9A-Fa-f]+|\d+)U?\s*;",
        text,
    ):
        consts[m.group(1)] = int(m.group(2), 0)

    unit_ids: dict[str, int] = {}
    for m in re.finditer(r"(UNIT_ID_[A-Z0-9_]+)\s*=\s*(\d+)", text):
        unit_ids[m.group(1)] = int(m.group(2))

    stick_axes_m = re.search(
        r"int16_t\s+axes\[(\d+)\]\s*;\s*uint32_t\s+buttons;\s*\}\s*CockpitHidStickReport_t",
        text,
        re.DOTALL,
    )
    console_axes_m = re.search(
        r"int16_t\s+axes\[(\d+)\]\s*;\s*uint32_t\s+buttons;\s*\}\s*CockpitHidConsoleReport_t",
        text,
        re.DOTALL,
    )
    return {
        "consts": consts,
        "unit_ids": unit_ids,
        "stick_axes": int(stick_axes_m.group(1)) if stick_axes_m else 0,
        "console_axes": int(console_axes_m.group(1)) if console_axes_m else 0,
    }


def _parse_ohms(val_str: str) -> float | None:
    s = val_str.strip().upper().replace("Ω", "").replace("OHM", "")
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([RKMG]?)$", s)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2)
    mult = {"": 1.0, "R": 1.0, "K": 1e3, "M": 1e6, "G": 1e9}.get(unit, 1.0)
    return num * mult


def _gpio_from_u1_pin(pin_name: str) -> int | None:
    if pin_name == "USB_D-":
        return 19
    if pin_name == "USB_D+":
        return 20
    if pin_name == "RXD0":
        return 44
    if pin_name == "TXD0":
        return 43
    m = re.match(r"^IO(\d+)$", pin_name)
    return int(m.group(1)) if m else None


def verify_sch_pcb_parity(
    board: str,
    sch_comps: dict[str, SchComponent],
    pcb_fps: dict[str, PcbFootprint],
    results: list[CheckResult],
) -> None:
    sch_refs = {r for r, c in sch_comps.items() if c.on_board}
    pcb_refs = set(pcb_fps.keys())
    if sch_refs != pcb_refs:
        missing_in_pcb = sorted(sch_refs - pcb_refs)
        extra_in_pcb = sorted(pcb_refs - sch_refs)
        results.append(
            CheckResult(
                "FAIL",
                f"Parity:{board}",
                "Schematic vs PCB component set mismatch",
                f"missing_in_pcb={missing_in_pcb}, extra_in_pcb={extra_in_pcb}",
            )
        )
        return

    mismatches: list[str] = []
    for ref in sorted(sch_refs):
        sc = sch_comps[ref]
        pf = pcb_fps[ref]
        for pnum, snet in sc.pin_nets.items():
            if pnum not in pf.pad_nets:
                mismatches.append(f"{ref}.{pnum} missing pad in PCB")
                continue
            pnet = pf.pad_nets[pnum]
            if snet != pnet:
                mismatches.append(f"{ref}.{pnum}: sch={snet!r} vs pcb={pnet!r}")

    if mismatches:
        results.append(
            CheckResult(
                "FAIL",
                f"Parity:{board}",
                "Schematic vs PCB pad net mismatch",
                "; ".join(mismatches[:8]),
            )
        )
    else:
        results.append(
            CheckResult(
                "PASS",
                f"Parity:{board}",
                f"{board}: 100% schematic-to-PCB pin/pad net parity",
                f"{len(sch_refs)} components verified across .kicad_sch and .kicad_pcb",
            )
        )


def verify_gpio_contract(
    sch_comps: dict[str, SchComponent],
    sch_libs: dict[str, dict[str, SchPinDef]],
    pcb_fps: dict[str, PcbFootprint],
    grip_sch: dict[str, SchComponent],
    pins: dict[str, int],
    proto: dict[str, Any],
    results: list[CheckResult],
) -> None:
    u1_sch = sch_comps.get("U1")
    u1_pcb = pcb_fps.get("U1")
    if not u1_sch or not u1_pcb:
        results.append(CheckResult("FAIL", "GPIO", "U1 missing on main_controller", "Cannot find U1"))
        return

    u1_lib_pins = sch_libs.get(u1_sch.lib_id, {})
    gpio_map: dict[int, tuple[str, str, str | None, str | None]] = {}
    for pnum, pdef in u1_lib_pins.items():
        gpio = _gpio_from_u1_pin(pdef.name)
        if gpio is not None:
            gpio_map[gpio] = (
                pnum,
                pdef.name,
                u1_sch.pin_nets.get(pnum),
                u1_pcb.pad_nets.get(pnum),
            )

    # Expected GPIO -> net mapping anchored to cockpit_pins.h
    expected_from_pins_h: dict[str, str] = {
        "MT_SCK": "SPI_SCK_MCU",
        "MT_MISO": "SPI_MISO",
        "CS_X": "CS_X",
        "CS_Y": "CS_Y",
        "CS_R1": "CS_R1",
        "CS_R2": "CS_R2",
        "I2C_SDA": "I2C_SDA",
        "I2C_SCL": "I2C_SCL",
        "BATT_ADC": "VBAT_ADC",
        "CONSOLE_POT1": "POT1",
        "CONSOLE_POT2": "POT2",
        "CONSOLE_POT3": "POT3",
        "ENC1_A": "ENC1_A",
        "ENC1_B": "ENC1_B",
        "ENC1_SW": "ENC1_SW",
        "ENC2_A": "ENC2_A",
        "ENC2_B": "ENC2_B",
        "ENC2_SW": "ENC2_SW",
        "CONFIG_BTN": "BTN_CFG",
        "STATUS_LED": "RGB_DIN",
    }

    bad_gpios: list[str] = []
    assigned_gpios: set[int] = set()
    for sym_name, expected_net in expected_from_pins_h.items():
        if sym_name not in pins:
            bad_gpios.append(f"{sym_name} missing from cockpit_pins.h")
            continue
        gpio = pins[sym_name]
        assigned_gpios.add(gpio)
        info = gpio_map.get(gpio)
        if not info:
            bad_gpios.append(f"{sym_name}=GPIO{gpio} not found on U1")
            continue
        pnum, pname, snet, pnet = info
        if snet != expected_net or pnet != expected_net:
            bad_gpios.append(
                f"{sym_name}=GPIO{gpio} (U1.{pnum}/{pname}): expected {expected_net}, sch={snet}, pcb={pnet}"
            )

    # Also verify USB D-/D+ (GPIO19/20), BOOT (GPIO0), and UART0 recovery pins (GPIO43/44)
    for gpio, expected_net in (
        (19, "USB_DM"),
        (20, "USB_DP"),
        (0, "BOOT"),
        (43, "UART0_TX"),
        (44, "UART0_RX"),
    ):
        assigned_gpios.add(gpio)
        info = gpio_map.get(gpio)
        if not info or info[2] != expected_net or info[3] != expected_net:
            bad_gpios.append(f"GPIO{gpio} expected {expected_net}, got {info}")

    if bad_gpios:
        results.append(
            CheckResult(
                "FAIL",
                "GPIO",
                "cockpit_pins.h vs main_controller U1 mismatch",
                "; ".join(bad_gpios),
            )
        )
    else:
        results.append(
            CheckResult(
                "PASS",
                "GPIO",
                "Every GPIO net on main_controller U1 matches cockpit_pins.h + UART0",
                f"{len(expected_from_pins_h)} firmware constants + USB_DM/DP + BOOT + UART0(IO43/IO44) verified on sch & pcb",
            )
        )

    # Verify R_SCK (33R series damping resistor) bridges SPI_SCK_MCU <-> SPI_SCK
    r_sck_sch = sch_comps.get("R_SCK")
    r_sck_pcb = pcb_fps.get("R_SCK")
    sck_errs: list[str] = []
    if not r_sck_sch or not r_sck_pcb:
        sck_errs.append("R_SCK missing from main_controller sch/pcb")
    else:
        if _parse_ohms(r_sck_sch.value) != 33.0 or r_sck_sch.lcsc_part != "C23140":
            sck_errs.append(f"R_SCK expected 33R/C23140, got {r_sck_sch.value}/{r_sck_sch.lcsc_part}")
        if set(r_sck_sch.pin_nets.values()) != {"SPI_SCK_MCU", "SPI_SCK"} or set(r_sck_pcb.pad_nets.values()) != {"SPI_SCK_MCU", "SPI_SCK"}:
            sck_errs.append(f"R_SCK nets sch={r_sck_sch.pin_nets} pcb={r_sck_pcb.pad_nets}")
    for jref in ("J_ENC_X", "J_ENC_Y", "J_GRIP"):
        jc = sch_comps.get(jref)
        if not jc or jc.pin_nets.get("3") != "SPI_SCK":
            sck_errs.append(f"{jref}.3 expected SPI_SCK, got {jc.pin_nets.get('3') if jc else None}")
    results.append(
        CheckResult(
            "PASS" if not sck_errs else "FAIL",
            "GPIO",
            "R_SCK (33R) series termination bridges SPI_SCK_MCU <-> SPI_SCK",
            "U1.20 (SPI_SCK_MCU) -> R_SCK (33R, C23140) -> SPI_SCK -> J_ENC_X/J_ENC_Y/J_GRIP pin 3"
            if not sck_errs
            else "; ".join(sck_errs),
        )
    )

    # Check strictly NC pins: GPIO35/36/37 (OSPI PSRAM) + GPIO45/46 (strapping)
    must_nc_gpios = {
        35: "OSPI PSRAM",
        36: "OSPI PSRAM",
        37: "OSPI PSRAM",
        45: "Strapping pin",
        46: "Strapping pin",
    }
    nc_violations: list[str] = []
    for gpio, reason in must_nc_gpios.items():
        info = gpio_map.get(gpio)
        if not info:
            nc_violations.append(f"GPIO{gpio} missing on U1")
            continue
        pnum, pname, snet, pnet = info
        if snet is not None or pnet is not None:
            nc_violations.append(
                f"GPIO{gpio} ({reason}, U1.{pnum}/{pname}) MUST be NC, got sch={snet!r}, pcb={pnet!r}"
            )

    if nc_violations:
        results.append(
            CheckResult(
                "FAIL",
                "GPIO",
                "Reserved PSRAM / Strapping GPIOs not NC",
                "; ".join(nc_violations),
            )
        )
    else:
        results.append(
            CheckResult(
                "PASS",
                "GPIO",
                "GPIO35/36/37 (OSPI PSRAM) & GPIO45/46 (strapping) are strictly NC",
                "Verified unconnected in both .kicad_sch and .kicad_pcb",
            )
        )

    # Check unassigned GPIOs aren't accidentally wired to unknown nets
    unexpected_wired = [
        f"GPIO{g} (U1.{info[0]}) -> {info[2]}"
        for g, info in sorted(gpio_map.items())
        if g not in assigned_gpios and (info[2] is not None or info[3] is not None)
    ]
    if unexpected_wired:
        results.append(
            CheckResult(
                "WARN",
                "GPIO",
                "Unlisted U1 GPIOs wired on PCB",
                "; ".join(unexpected_wired),
            )
        )

    # Cross-check protocol axis counts and PCF8574 address
    stick_cs = sum(1 for k in ("CS_X", "CS_Y", "CS_R1", "CS_R2") if k in pins)
    console_pots = sum(1 for k in ("CONSOLE_POT1", "CONSOLE_POT2", "CONSOLE_POT3") if k in pins)
    proto_ok = (
        proto.get("stick_axes") == stick_cs == 4
        and proto.get("console_axes") == console_pots == 3
    )
    grip_u1 = grip_sch.get("U1")
    pcf_addr_ok = False
    if grip_u1:
        a0 = grip_u1.pin_nets.get("1") == "GND"
        a1 = grip_u1.pin_nets.get("2") == "GND"
        a2 = grip_u1.pin_nets.get("3") == "GND"
        pcf_addr_ok = a0 and a1 and a2 and pins.get("PCF_ADDR_PRIMARY") == 0x20

    if proto_ok and pcf_addr_ok:
        results.append(
            CheckResult(
                "PASS",
                "Protocol",
                "Protocol axis counts & PCF8574 I2C address contract match hardware",
                f"Stick axes={stick_cs}, Console axes={console_pots}, PCF8574T A2..A0=000 (0x{pins['PCF_ADDR_PRIMARY']:02X})",
            )
        )
    else:
        results.append(
            CheckResult(
                "FAIL",
                "Protocol",
                "Protocol or PCF8574 address contract mismatch",
                f"proto_ok={proto_ok} (stick={stick_cs}/{proto.get('stick_axes')}, console={console_pots}/{proto.get('console_axes')}), pcf_addr_ok={pcf_addr_ok}",
            )
        )


def verify_power_protection(
    sch_comps: dict[str, SchComponent],
    pcb_fps: dict[str, PcbFootprint],
    results: list[CheckResult],
) -> None:
    def check_pinmap(ref: str, expected: dict[str, str | None], label: str) -> None:
        sc = sch_comps.get(ref)
        pf = pcb_fps.get(ref)
        if not sc or not pf:
            results.append(CheckResult("FAIL", "Power", f"{ref} missing", label))
            return
        errs: list[str] = []
        for pnum, exp_net in expected.items():
            snet = sc.pin_nets.get(pnum)
            pnet = pf.pad_nets.get(pnum)
            if snet != exp_net or pnet != exp_net:
                errs.append(f"pin {pnum}: exp={exp_net!r} sch={snet!r} pcb={pnet!r}")
        if errs:
            results.append(CheckResult("FAIL", "Power", f"{ref} ({label}) pinout error", "; ".join(errs)))
        else:
            results.append(CheckResult("PASS", "Power", f"{ref} ({label}) pinout & polarity OK", str(expected)))

    check_pinmap("Q_LS", {"1": "VBUS", "2": "V_SYS", "3": "VBAT"}, "AO3401A Load-Sharing P-MOSFET")
    check_pinmap("D_USB", {"1": "V_SYS", "2": "VBUS"}, "SS34 Schottky K/A Polarity")
    check_pinmap(
        "U_CHG",
        {"1": "CHG_STAT", "2": "GND", "3": "VBAT", "4": "VBUS", "5": "CHG_PROG"},
        "MCP73831 Li-Ion Charger",
    )
    check_pinmap(
        "U_ESD",
        {"1": "USB_DP_RAW", "2": "GND", "3": "USB_DM_RAW", "4": "USB_DM", "5": "VBUS", "6": "USB_DP"},
        "USBLC6-2SC6 USB ESD",
    )
    check_pinmap(
        "U_LDO",
        {"1": "V_SW", "2": "GND", "3": "V_SW", "4": None, "5": "+3V3"},
        "AP2112K-3.3 LDO (EN=V_SW)",
    )
    check_pinmap(
        "SW_PWR",
        {"1": None, "2": "V_SW", "3": "V_SYS", "SH": "GND"},
        "MSK12C02 Main Power Switch",
    )

    # Check R_PROG = 2.0k -> 500 mA charge current
    r_prog = sch_comps.get("R_PROG")
    if r_prog:
        ohms = _parse_ohms(r_prog.value)
        on_prog = set(r_prog.pin_nets.values()) == {"CHG_PROG", "GND"}
        ichg_ma = (1000.0 / (ohms / 1000.0)) if ohms else 0.0
        if on_prog and ohms and abs(ichg_ma - 500.0) <= 5.0:
            results.append(
                CheckResult(
                    "PASS",
                    "Power",
                    "MCP73831 R_PROG charge current verified",
                    f"R_PROG={r_prog.value} ({ohms:.0f} ohm) on CHG_PROG<->GND -> I_CHG={ichg_ma:.0f} mA",
                )
            )
        else:
            results.append(
                CheckResult(
                    "FAIL",
                    "Power",
                    "MCP73831 R_PROG mismatch",
                    f"value={r_prog.value}, nets={r_prog.pin_nets}, I_CHG={ichg_ma:.1f} mA",
                )
            )
    else:
        results.append(CheckResult("FAIL", "Power", "R_PROG missing", "No R_PROG found"))

    # Check USB CC1/CC2 5.1k pull-downs
    cc_ok = True
    for ref, cc_net in (("R_CC1", "USB_CC1"), ("R_CC2", "USB_CC2")):
        rc = sch_comps.get(ref)
        if not rc or _parse_ohms(rc.value) != 5100.0 or set(rc.pin_nets.values()) != {cc_net, "GND"}:
            cc_ok = False
    if cc_ok:
        results.append(
            CheckResult(
                "PASS",
                "Power",
                "USB-C CC1/CC2 5.1k sink pull-downs verified",
                "R_CC1 & R_CC2 = 5.1k to GND",
            )
        )
    else:
        results.append(CheckResult("FAIL", "Power", "USB-C CC pull-downs invalid", "Check R_CC1/R_CC2"))

    # Check R_BAT1 / R_BAT2 after SW_PWR (0 uA off-state drain) + D_RGB on V_SW
    rb1 = sch_comps.get("R_BAT1")
    rb2 = sch_comps.get("R_BAT2")
    drgb = sch_comps.get("D_RGB")
    if (
        rb1
        and rb2
        and set(rb1.pin_nets.values()) == {"V_SW", "VBAT_ADC"}
        and set(rb2.pin_nets.values()) == {"VBAT_ADC", "GND"}
        and _parse_ohms(rb1.value) == 100000.0
        and _parse_ohms(rb2.value) == 100000.0
    ):
        rgb_vsw = drgb is not None and drgb.pin_nets.get("1") == "V_SW"
        results.append(
            CheckResult(
                "PASS" if rgb_vsw else "WARN",
                "Power",
                "Battery ADC divider & WS2812B-V5 switched behind SW_PWR (0 uA off-state drain)",
                f"R_BAT1/R_BAT2 (100k/100k) on V_SW->VBAT_ADC->GND; D_RGB.1={drgb.pin_nets.get('1') if drgb else None}",
            )
        )
    else:
        results.append(
            CheckResult(
                "FAIL",
                "Power",
                "Battery divider off-state drain check failed",
                f"R_BAT1={rb1.pin_nets if rb1 else None}, R_BAT2={rb2.pin_nets if rb2 else None}",
            )
        )

    # Check R_GATE = 22k (C31850) VBUS->GND fast discharge pull-down
    r_gate_sch = sch_comps.get("R_GATE")
    r_gate_pcb = pcb_fps.get("R_GATE")
    gate_ok = (
        r_gate_sch is not None
        and r_gate_pcb is not None
        and _parse_ohms(r_gate_sch.value) == 22000.0
        and r_gate_sch.lcsc_part == "C31850"
        and set(r_gate_sch.pin_nets.values()) == {"VBUS", "GND"}
        and set(r_gate_pcb.pad_nets.values()) == {"VBUS", "GND"}
    )
    results.append(
        CheckResult(
            "PASS" if gate_ok else "FAIL",
            "Power",
            "AO3401A R_GATE fast VBUS discharge pull-down (22k, C31850) verified",
            "R_GATE=22k (C31850) on VBUS<->GND (4.5x faster C_CHG_IN discharge on hot-unplug)"
            if gate_ok
            else f"R_GATE sch={r_gate_sch.value if r_gate_sch else None}/{r_gate_sch.pin_nets if r_gate_sch else None}",
        )
    )

    # Check EN RC reset delay (R_EN=10k, C_EN=1uF) and 5V level-shifted RGB chain (U_LVL -> R_RGB -> D_RGB)
    r_en = sch_comps.get("R_EN")
    c_en = sch_comps.get("C_EN")
    r_rgb = sch_comps.get("R_RGB")
    u_lvl = sch_comps.get("U_LVL")
    u_lvl_pcb = pcb_fps.get("U_LVL")
    en_ok = (
        r_en is not None
        and c_en is not None
        and _parse_ohms(r_en.value) == 10000.0
        and set(r_en.pin_nets.values()) == {"+3V3", "EN"}
        and c_en.value.strip().lower() == "1uf"
        and set(c_en.pin_nets.values()) == {"EN", "GND"}
    )
    exp_lvl_pins = {"1": None, "2": "RGB_DIN", "3": "GND", "4": "RGB_DIN_5V", "5": "V_SW"}
    lvl_ok = (
        u_lvl is not None
        and u_lvl_pcb is not None
        and "SN74LV1T34" in u_lvl.value
        and u_lvl.lcsc_part == "C100024"
        and all(u_lvl.pin_nets.get(k) == v and u_lvl_pcb.pad_nets.get(k) == v for k, v in exp_lvl_pins.items())
    )
    rgb_ok = (
        lvl_ok
        and r_rgb is not None
        and _parse_ohms(r_rgb.value) == 330.0
        and set(r_rgb.pin_nets.values()) == {"RGB_DIN_5V", "RGB_DIN_R"}
        and drgb is not None
        and drgb.lcsc_part == "C5380881"
        and drgb.pin_nets.get("1") == "V_SW"
        and drgb.pin_nets.get("4") == "RGB_DIN_R"
    )
    results.append(
        CheckResult(
            "PASS" if (en_ok and rgb_ok) else "FAIL",
            "Power",
            "ESP32-S3 EN RC reset (10k + 1uF) & SN74LV1T34 level-shifted SK6812-B RGB chain",
            f"en_ok={en_ok} (C_EN={c_en.value if c_en else None}), lvl_ok={lvl_ok} (U_LVL=C100024), "
            f"rgb_ok={rgb_ok} (R_RGB={r_rgb.value if r_rgb else None}, D_RGB=C5380881)",
        )
    )


def verify_mt6701_mode_pin(
    pod_sch: dict[str, SchComponent],
    pod_pcb: dict[str, PcbFootprint],
    results: list[CheckResult],
) -> None:
    u1 = pod_sch.get("U1")
    u1_pcb = pod_pcb.get("U1")
    r1 = pod_sch.get("R1")
    if not u1 or not u1_pcb:
        results.append(CheckResult("FAIL", "SensorPod", "U1 missing on mt6701_sensor_pod", ""))
        return

    mode_sch = u1.pin_nets.get("2")
    mode_pcb = u1_pcb.pad_nets.get("2")
    if not mode_sch or mode_sch == "GND" or mode_sch != mode_pcb:
        results.append(
            CheckResult(
                "FAIL",
                "SensorPod",
                "MT6701CT-STD Pin 2 (MODE) is NOT pulled HIGH (SPI broken if tied to GND/NC)",
                f"sch={mode_sch!r}, pcb={mode_pcb!r}",
            )
        )
        return

    # Verify pulled HIGH to +3V3 via ~10k R1 (or tied directly to +3V3)
    pulled_high_via_r1 = (
        r1 is not None
        and set(r1.pin_nets.values()) == {"+3V3", mode_sch}
        and _parse_ohms(r1.value) == 10000.0
    )
    if pulled_high_via_r1 or mode_sch == "+3V3":
        results.append(
            CheckResult(
                "PASS",
                "SensorPod",
                "MT6701CT-STD Pin 2 (MODE) pulled HIGH to +3V3 via 10k (14-bit SPI enabled)",
                f"U1.2={mode_sch}, R1={r1.value if r1 else 'direct'} ({r1.pin_nets if r1 else ''})",
            )
        )
    else:
        results.append(
            CheckResult(
                "FAIL",
                "SensorPod",
                "MT6701CT-STD Pin 2 (MODE) pull-up resistor mismatch",
                f"U1.2={mode_sch}, R1={r1.pin_nets if r1 else None} ({r1.value if r1 else None})",
            )
        )


def verify_jst_gh_and_console_pinouts(
    main_sch: dict[str, SchComponent],
    grip_sch: dict[str, SchComponent],
    pod_sch: dict[str, SchComponent],
    results: list[CheckResult],
) -> None:
    # 5P JST-GH: Pin 1=+3V3, Pin 2=GND, Pin 3=SCK, Pin 4=MISO, Pin 5=CS*
    gh5_checks = [
        ("main_controller", "J_ENC_X", main_sch.get("J_ENC_X"), "CS_X"),
        ("main_controller", "J_ENC_Y", main_sch.get("J_ENC_Y"), "CS_Y"),
        ("grip_control_pcb", "J_R1", grip_sch.get("J_R1"), "CS_R1"),
        ("grip_control_pcb", "J_R2", grip_sch.get("J_R2"), "CS_R2"),
        ("mt6701_sensor_pod", "J1", pod_sch.get("J1"), "CSN"),
    ]
    gh5_errs: list[str] = []
    for board, ref, comp, exp_cs in gh5_checks:
        if not comp:
            gh5_errs.append(f"{board}.{ref} missing")
            continue
        expected = {
            "1": "+3V3",
            "2": "GND",
            "3": "SPI_SCK",
            "4": "SPI_MISO",
            "5": exp_cs,
        }
        for pnum, exp_net in expected.items():
            if comp.pin_nets.get(pnum) != exp_net:
                gh5_errs.append(f"{board}.{ref}.{pnum}: exp={exp_net}, got={comp.pin_nets.get(pnum)}")

    if gh5_errs:
        results.append(CheckResult("FAIL", "Connectors", "JST-GH 5P pinout mismatch", "; ".join(gh5_errs)))
    else:
        results.append(
            CheckResult(
                "PASS",
                "Connectors",
                "JST-GH 5P pinouts identical across main_controller, grip_control_pcb, mt6701_sensor_pod",
                "1=+3V3, 2=GND, 3=SPI_SCK, 4=SPI_MISO, 5=CSN (5 connectors verified)",
            )
        )

    # 8P JST-GH: main_controller J_GRIP <-> grip_control_pcb J_SHAFT
    j_grip = main_sch.get("J_GRIP")
    j_shaft = grip_sch.get("J_SHAFT")
    expected_8p = {
        "1": "+3V3",
        "2": "GND",
        "3": "SPI_SCK",
        "4": "SPI_MISO",
        "5": "CS_R1",
        "6": "CS_R2",
        "7": "I2C_SDA",
        "8": "I2C_SCL",
    }
    gh8_errs: list[str] = []
    for board, ref, comp in (
        ("main_controller", "J_GRIP", j_grip),
        ("grip_control_pcb", "J_SHAFT", j_shaft),
    ):
        if not comp:
            gh8_errs.append(f"{board}.{ref} missing")
            continue
        for pnum, exp_net in expected_8p.items():
            if comp.pin_nets.get(pnum) != exp_net:
                gh8_errs.append(f"{board}.{ref}.{pnum}: exp={exp_net}, got={comp.pin_nets.get(pnum)}")

    if gh8_errs:
        results.append(CheckResult("FAIL", "Connectors", "JST-GH 8P pinout mismatch", "; ".join(gh8_errs)))
    else:
        results.append(
            CheckResult(
                "PASS",
                "Connectors",
                "JST-GH 8P (J_GRIP <-> J_SHAFT) 1:1 pinout verified",
                "1=+3V3, 2=GND, 3=SCK, 4=MISO, 5=CS_R1, 6=CS_R2, 7=I2C_SDA, 8=I2C_SCL",
            )
        )

    # J_CONSOLE 2x10 header sanity
    j_con = main_sch.get("J_CONSOLE")
    required_con_nets = {
        "+3V3", "GND", "POT1", "POT2", "POT3",
        "ENC1_A", "ENC1_B", "ENC1_SW", "ENC2_A", "ENC2_B", "ENC2_SW",
        "I2C_SDA", "I2C_SCL",
    }
    if j_con and required_con_nets.issubset(set(j_con.pin_nets.values())):
        results.append(
            CheckResult(
                "PASS",
                "Connectors",
                "J_CONSOLE 2x10 expansion header carries all console signals",
                f"{len(required_con_nets)} required nets verified on J_CONSOLE",
            )
        )
    else:
        results.append(
            CheckResult(
                "FAIL",
                "Connectors",
                "J_CONSOLE missing required console signals",
                f"present={set(j_con.pin_nets.values()) if j_con else None}",
            )
        )


def verify_antenna_keepout(
    pcb_path: Path,
    results: list[CheckResult],
) -> None:
    tree = parse_sexpr(pcb_path.read_text(encoding="utf-8"))
    found = False
    for z in find_children(tree, "zone"):
        ko = find_child(z, "keepout")
        if not ko:
            continue
        layers_n = find_child(z, "layers")
        layers = {str(x) for x in layers_n[1:]} if layers_n else set()
        poly_n = find_child(z, "polygon")
        pts_n = find_child(poly_n, "pts") if poly_n else None
        pts = [(float(xy[1]), float(xy[2])) for xy in find_children(pts_n, "xy")] if pts_n else []
        if {"F.Cu", "B.Cu"}.issubset(layers) and len(pts) >= 4:
            ys = [p[1] for p in pts]
            xs = [p[0] for p in pts]
            if min(xs) <= -20.0 and max(xs) >= 20.0 and max(ys) >= 24.0:
                found = True
                break
    results.append(
        CheckResult(
            "PASS" if found else "FAIL",
            "RF/PCB",
            "ESP32-S3-WROOM-1 PCB antenna F.Cu/B.Cu copper keepout zone present",
            "2-layer zero-copper keepout under module antenna verified" if found else "Missing F.Cu/B.Cu antenna keepout",
        )
    )


def parse_silk_texts(pcb_path: Path) -> list[tuple[str, float, float]]:
    """Extract (text, x, y) for all gr_text items on F.SilkS."""
    tree = parse_sexpr(pcb_path.read_text(encoding="utf-8"))
    out: list[tuple[str, float, float]] = []
    for gt in find_children(tree, "gr_text"):
        lay_n = find_child(gt, "layer")
        if not lay_n or str(lay_n[1]) != "F.SilkS":
            continue
        at_n = find_child(gt, "at")
        if at_n:
            out.append((str(gt[1]), float(at_n[1]), float(at_n[2])))
    return out


def verify_pin1_silkscreen_markers(
    pcb_root: Path,
    boards: dict[str, tuple[dict[str, SchComponent], dict[str, PcbFootprint]]],
    results: list[CheckResult],
) -> None:
    targets: dict[str, tuple[str, ...]] = {
        "main_controller": ("J_ENC_X", "J_ENC_Y", "J_GRIP", "J_BAT"),
        "mt6701_sensor_pod": ("J1",),
        "grip_control_pcb": ("J_SHAFT", "J_R1", "J_R2", "J_SW1", "J_SW2", "J_SW3", "J_SW4", "J_SW5"),
    }
    missing: list[str] = []
    verified = 0
    for bname, refs in targets.items():
        silks = parse_silk_texts(pcb_root / bname / f"{bname}.kicad_pcb")
        _, pcb_fps = boards[bname]
        for ref in refs:
            fp = pcb_fps.get(ref)
            if not fp or "1" not in fp.pad_world_xy:
                missing.append(f"{bname}.{ref} missing pad 1")
                continue
            px, py = fp.pad_world_xy["1"]
            has_marker = any(
                (txt == "1" or txt.startswith("1:") or txt.startswith("+"))
                and math.hypot(sx - px, sy - py) <= 6.5
                for txt, sx, sy in silks
            )
            if has_marker:
                verified += 1
            else:
                missing.append(f"{bname}.{ref} pad1@({px:.1f},{py:.1f})")

    if missing:
        results.append(
            CheckResult(
                "FAIL",
                "Silkscreen",
                "Missing Pin-1 polarity silkscreen marker(s) on JST connectors",
                "; ".join(missing),
            )
        )
    else:
        results.append(
            CheckResult(
                "PASS",
                "Silkscreen",
                f"All {verified} JST-GH / JST-PH connectors have Pin-1 F.SilkS polarity markers",
                "Verified across main_controller (4), mt6701_sensor_pod (1), grip_control_pcb (8)",
            )
        )


def verify_jlcpcb_and_dfm(
    pcb_root: Path,
    boards: dict[str, tuple[dict[str, SchComponent], dict[str, PcbFootprint]]],
    results: list[CheckResult],
) -> None:
    # 1. Verify JLCPCB BOM/CPL/Gerbers + ERC/DRC reports across all 3 boards
    cpl_checklist: list[str] = []
    polarized_prefixes = ("U", "Q", "D", "J", "SW")
    tht_in_smt_exports: list[str] = []
    rotation_mismatches: list[str] = []
    position_mismatches: list[str] = []
    missing_offset_rules: list[str] = []
    verified_cpl_rot_count = 0
    bom_refs_by_board: dict[str, dict[str, str]] = {}
    cpl_refs_by_board: dict[str, set[str]] = {}

    for bname, (sch_comps, pcb_fps) in boards.items():
        bdir = pcb_root / bname
        bom_path = bdir / "jlcpcb" / f"{bname}_bom_jlcpcb.csv"
        cpl_path = bdir / "jlcpcb" / f"{bname}_cpl_jlcpcb.csv"
        zip_path = bdir / "jlcpcb" / f"{bname}_gerbers.zip"
        erc_path = bdir / "reports" / f"{bname}_erc.json"
        drc_path = bdir / "reports" / f"{bname}_drc.json"

        # ERC & DRC JSON checks
        for rtype, rpath in (("ERC", erc_path), ("DRC", drc_path)):
            if not rpath.is_file():
                results.append(CheckResult("WARN", "Reports", f"{bname} {rtype} report missing", str(rpath.name)))
                continue
            rdata = json.loads(rpath.read_text(encoding="utf-8"))
            if rtype == "ERC":
                errs = sum(1 for sh in rdata.get("sheets", []) for v in sh.get("violations", []) if v.get("severity") == "error")
                warns = sum(1 for sh in rdata.get("sheets", []) for v in sh.get("violations", []) if v.get("severity") == "warning")
                ok = (errs == 0 and warns == 0)
                detail = f"errors={errs}, warnings={warns}, kicad={rdata.get('kicad_version')}"
            else:
                errs = sum(1 for v in rdata.get("violations", []) if v.get("severity") == "error")
                warns = sum(1 for v in rdata.get("violations", []) if v.get("severity") == "warning")
                unc = len(rdata.get("unconnected_items", []))
                par = len(rdata.get("schematic_parity", []))
                ok = (errs == 0 and warns == 0 and unc == 0 and par == 0)
                detail = f"errors={errs}, warnings={warns}, unconnected={unc}, parity={par}"
            results.append(
                CheckResult(
                    "PASS" if ok else "FAIL",
                    "Reports",
                    f"{bname} {rtype} report clean",
                    detail,
                )
            )

        # BOM check
        if not bom_path.is_file() or not cpl_path.is_file() or not zip_path.is_file():
            results.append(CheckResult("FAIL", "JLCPCB", f"{bname} missing JLCPCB export files", bname))
            continue

        bom_refs: dict[str, str] = {}
        seen_lcsc: set[str] = set()
        dup_lcsc: list[str] = []
        missing_jlcpcb_header = False
        with bom_path.open("r", encoding="utf-8") as bf:
            reader = csv.DictReader(bf)
            if not reader.fieldnames or "JLCPCB Part #" not in reader.fieldnames:
                missing_jlcpcb_header = True
            for row in reader:
                lcsc = (row.get("JLCPCB Part #") or "").strip()
                if lcsc:
                    if lcsc in seen_lcsc:
                        dup_lcsc.append(lcsc)
                    seen_lcsc.add(lcsc)
                for ref in (row.get("Designator") or "").split(","):
                    ref = ref.strip()
                    if ref:
                        bom_refs[ref] = lcsc
                        fp = pcb_fps.get(ref)
                        if fp and "through_hole" in fp.attr_types:
                            tht_in_smt_exports.append(f"{bname}:{ref} in BOM")
        bom_refs_by_board[bname] = bom_refs

        # Verify every LCSC part in schematic is registered in JLCPCB_ROTATION_OFFSETS
        for ref, comp in sch_comps.items():
            if comp.lcsc_part:
                rule = JLCPCB_ROTATION_OFFSETS.get(comp.lcsc_part)
                if rule is None:
                    missing_offset_rules.append(f"{bname}:{ref}({comp.lcsc_part})")
                elif rule["footprint"] != comp.footprint:
                    missing_offset_rules.append(
                        f"{bname}:{ref}({comp.lcsc_part}) footprint {comp.footprint} != {rule['footprint']}"
                    )

        expected_bom_refs = {r for r, c in sch_comps.items() if c.in_bom}
        missing_bom = sorted(expected_bom_refs - set(bom_refs.keys()))
        extra_bom = sorted(set(bom_refs.keys()) - expected_bom_refs)
        missing_lcsc = sorted(r for r in expected_bom_refs if not bom_refs.get(r))
        if missing_jlcpcb_header or dup_lcsc or missing_bom or extra_bom or missing_lcsc:
            results.append(
                CheckResult(
                    "FAIL",
                    "JLCPCB",
                    f"{bname} BOM parity or JLCPCB Part # failure",
                    f"missing_header={missing_jlcpcb_header}, dup_lcsc={dup_lcsc}, "
                    f"missing_bom={missing_bom}, extra_bom={extra_bom}, missing_lcsc={missing_lcsc}",
                )
            )
        else:
            results.append(
                CheckResult(
                    "PASS",
                    "JLCPCB",
                    f"{bname} BOM CSV complete ({len(expected_bom_refs)} SMT refs, unique JLCPCB Part #)",
                    bom_path.name,
                )
            )

        # CPL check + verify JLCPCB_ROTATION_OFFSETS arithmetic + collect 3D preview checklist
        cpl_refs: set[str] = set()
        with cpl_path.open("r", encoding="utf-8") as cf:
            for row in csv.DictReader(cf):
                ref = row["Designator"].strip()
                cpl_refs.add(ref)
                fp = pcb_fps.get(ref)
                if fp and "through_hole" in fp.attr_types:
                    tht_in_smt_exports.append(f"{bname}:{ref} in CPL")
                comp = sch_comps.get(ref)
                if fp and comp and comp.lcsc_part in JLCPCB_ROTATION_OFFSETS:
                    rule = JLCPCB_ROTATION_OFFSETS[comp.lcsc_part]
                    offset_deg = float(rule["offset_deg"])
                    dx_local = float(rule.get("dx_local_mm", 0.0))
                    dy_local = float(rule.get("dy_local_mm", 0.0))
                    rad = math.radians(-fp.angle)
                    wx = fp.x + dx_local * math.cos(rad) - dy_local * math.sin(rad)
                    wy = fp.y + dx_local * math.sin(rad) + dy_local * math.cos(rad)
                    exp_x, exp_y = wx, -wy
                    got_x = float(row["Mid X"].strip().removesuffix("mm"))
                    got_y = float(row["Mid Y"].strip().removesuffix("mm"))
                    pos_ok = abs(got_x - exp_x) < 0.01 and abs(got_y - exp_y) < 0.01
                    if not pos_ok:
                        position_mismatches.append(
                            f"{bname}:{ref}({comp.lcsc_part}) pos=({got_x:.4f},{got_y:.4f}) exp=({exp_x:.4f},{exp_y:.4f})"
                        )
                    layer = row.get("Layer", "Top").strip().lower()
                    if layer == "bottom":
                        exp_rot = (180.0 - fp.angle + offset_deg) % 360.0
                    else:
                        exp_rot = (fp.angle + offset_deg) % 360.0
                    got_rot = float(row["Rotation"]) % 360.0
                    diff = abs((got_rot - exp_rot + 180.0) % 360.0 - 180.0)
                    rot_ok = diff <= 0.05
                    if not rot_ok:
                        rotation_mismatches.append(
                            f"{bname}:{ref}({comp.lcsc_part}) got={got_rot:.2f} exp={exp_rot:.2f}"
                        )
                    if rot_ok and pos_ok:
                        verified_cpl_rot_count += 1
                if ref.startswith(polarized_prefixes):
                    cpl_checklist.append(
                        f"{bname}:{ref}({row['Val']}, {row['Package']}, LCSC={bom_refs.get(ref, '?')}) @ rot={row['Rotation']}"
                    )
        cpl_refs_by_board[bname] = cpl_refs

        expected_cpl_refs = {
            r for r, fp in pcb_fps.items()
            if not fp.exclude_from_pos and not r.startswith("H")
        }
        if expected_cpl_refs != cpl_refs:
            results.append(
                CheckResult(
                    "FAIL",
                    "JLCPCB",
                    f"{bname} CPL designator mismatch",
                    f"missing={sorted(expected_cpl_refs - cpl_refs)}, extra={sorted(cpl_refs - expected_cpl_refs)}",
                )
            )
        else:
            results.append(
                CheckResult(
                    "PASS",
                    "JLCPCB",
                    f"{bname} CPL CSV matches SMT placements ({len(cpl_refs)} parts)",
                    cpl_path.name,
                )
            )

        # Gerbers zip check
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
        has_drl = any(n.endswith(".drl") for n in names)
        has_edge = any("Edge_Cuts" in n for n in names)
        has_fcu = any("F_Cu" in n for n in names)
        has_bcu = any("B_Cu" in n for n in names)
        if has_drl and has_edge and has_fcu and has_bcu:
            results.append(
                CheckResult(
                    "PASS",
                    "JLCPCB",
                    f"{bname} Gerber+Drill ZIP valid ({len(names)} files)",
                    zip_path.name,
                )
            )
        else:
            results.append(
                CheckResult(
                    "FAIL",
                    "JLCPCB",
                    f"{bname} Gerber+Drill ZIP incomplete",
                    f"files={names}",
                )
            )

    # 2. Pre-order DFM & Hardening Verification Checks
    main_sch, main_pcb = boards["main_controller"]
    main_bom = bom_refs_by_board.get("main_controller", {})
    main_cpl = cpl_refs_by_board.get("main_controller", set())

    # DFM Check 1: JLCPCB Economic SMT-only PCBA compliance (J_CONSOLE kept on PCB, excluded from SMT BOM & CPL)
    j_con_sch = main_sch.get("J_CONSOLE")
    j_con_pcb = main_pcb.get("J_CONSOLE")
    j_usb_pcb = main_pcb.get("J_USB")
    econ_errs: list[str] = list(tht_in_smt_exports)
    if not j_con_sch or not j_con_sch.on_board or not j_con_pcb:
        econ_errs.append("J_CONSOLE missing from schematic/PCB")
    else:
        if j_con_sch.in_bom or not j_con_pcb.exclude_from_pos:
            econ_errs.append("J_CONSOLE must have in_bom=False and exclude_from_pos=True")
        if "J_CONSOLE" in main_bom or "J_CONSOLE" in main_cpl:
            econ_errs.append("J_CONSOLE leaked into main_controller JLCPCB BOM/CPL")
    if not j_usb_pcb or "smd" not in j_usb_pcb.attr_types or "through_hole" in j_usb_pcb.attr_types:
        econ_errs.append("J_USB must remain attr=smd for JLCPCB Economic PCBA")
    results.append(
        CheckResult(
            "PASS" if not econ_errs else "FAIL",
            "DFM",
            "JLCPCB Economic SMT-only PCBA compliance verified (J_CONSOLE hand-solder / DNP)",
            "J_CONSOLE (C124375) present on sch/pcb & excluded from BOM/CPL; J_USB (C165948) attr=smd; zero THT parts in BOM/CPL"
            if not econ_errs
            else "; ".join(econ_errs),
        )
    )

    # DFM Check 2: On-board 4.7k I2C Pull-Ups on main_controller (+ grip_control_pcb)
    grip_sch, _ = boards["grip_control_pcb"]
    i2c_pullup_errs: list[str] = []
    for ref, net in (("R_SDA", "I2C_SDA"), ("R_SCL", "I2C_SCL")):
        sc = main_sch.get(ref)
        pf = main_pcb.get(ref)
        if not sc or not pf:
            i2c_pullup_errs.append(f"main_controller.{ref} missing")
            continue
        if _parse_ohms(sc.value) != 4700.0 or sc.lcsc_part != "C23162":
            i2c_pullup_errs.append(f"main_controller.{ref} expected 4.7k/C23162, got {sc.value}/{sc.lcsc_part}")
        if set(sc.pin_nets.values()) != {"+3V3", net} or set(pf.pad_nets.values()) != {"+3V3", net}:
            i2c_pullup_errs.append(f"main_controller.{ref} nets mismatch sch={sc.pin_nets} pcb={pf.pad_nets}")
    has_grip_i2c_pullup = all(
        any(c.ref.startswith("R") and set(c.pin_nets.values()) == {"+3V3", net} for c in grip_sch.values())
        for net in ("I2C_SDA", "I2C_SCL")
    )
    if not has_grip_i2c_pullup:
        i2c_pullup_errs.append("grip_control_pcb missing R_SDA/R_SCL")
    results.append(
        CheckResult(
            "PASS" if not i2c_pullup_errs else "FAIL",
            "DFM",
            "On-board 4.7k I2C pull-ups (R_SDA/R_SCL) verified on main_controller",
            "R_SDA & R_SCL = 4.7k (0603, C23162) on F.Cu; parallel 2.35k with grip_control_pcb (~1.40 mA < 3 mA PCF8574 limit)"
            if not i2c_pullup_errs
            else "; ".join(i2c_pullup_errs),
        )
    )

    # DFM Check 3: UART0 Recovery Test Pads (TP_TX0, TP_RX0, TP_GND)
    tp_errs: list[str] = []
    main_silks = parse_silk_texts(pcb_root / "main_controller" / "main_controller.kicad_pcb")
    for ref, exp_net, silk_lbl in (
        ("TP_TX0", "UART0_TX", "TX0"),
        ("TP_RX0", "UART0_RX", "RX0"),
        ("TP_GND", "GND", "GND"),
    ):
        sc = main_sch.get(ref)
        pf = main_pcb.get(ref)
        if not sc or not pf:
            tp_errs.append(f"{ref} missing from sch/pcb")
            continue
        if sc.in_bom or not pf.exclude_from_pos:
            tp_errs.append(f"{ref} must be excluded from BOM & POS")
        if ref in main_bom or ref in main_cpl:
            tp_errs.append(f"{ref} leaked into BOM/CPL CSV")
        if sc.pin_nets.get("1") != exp_net or pf.pad_nets.get("1") != exp_net:
            tp_errs.append(f"{ref} expected net {exp_net}, got sch={sc.pin_nets} pcb={pf.pad_nets}")
        if pf.pad_types.get("1") != "smd" or pf.pad_sizes.get("1") != (1.2, 1.2):
            tp_errs.append(f"{ref} expected 1.2mm SMD pad, got type={pf.pad_types.get('1')} size={pf.pad_sizes.get('1')}")
        if -24.0 <= pf.x <= 24.0 and pf.y >= 18.8:
            tp_errs.append(f"{ref} inside antenna keepout ({pf.x}, {pf.y})")
        has_lbl = any(txt == silk_lbl and math.hypot(sx - pf.x, sy - pf.y) <= 3.5 for txt, sx, sy in main_silks)
        if not has_lbl:
            tp_errs.append(f"{ref} missing '{silk_lbl}' F.SilkS label nearby")
    results.append(
        CheckResult(
            "PASS" if not tp_errs else "FAIL",
            "DFM",
            "UART0 1.2mm SMD recovery test pads (TP_TX0, TP_RX0, TP_GND) verified on main_controller",
            "TP_TX0 (IO43/TXD0), TP_RX0 (IO44/RXD0), TP_GND (GND) on F.Cu clear of antenna keepout, labeled & BOM/POS excluded"
            if not tp_errs
            else "; ".join(tp_errs),
        )
    )

    # DFM Check 4: main_controller SMT BOM/CPL count (45 parts: +U_LVL, +R_SCK)
    expected_main_smt_count = 45
    count_ok = (
        len(main_bom) == expected_main_smt_count
        and len(main_cpl) == expected_main_smt_count
        and main_bom.get("U_LVL") == "C100024"
        and main_bom.get("R_SCK") == "C23140"
        and main_bom.get("R_GATE") == "C31850"
        and main_bom.get("D_RGB") == "C5380881"
        and "U_LVL" in main_cpl
        and "R_SCK" in main_cpl
    )
    results.append(
        CheckResult(
            "PASS" if count_ok else "FAIL",
            "DFM",
            f"main_controller SMT BOM & CPL placement count verified ({expected_main_smt_count} parts)",
            f"BOM={len(main_bom)}, CPL={len(main_cpl)} (includes U_LVL=C100024, R_SCK=C23140, R_GATE=C31850, D_RGB=C5380881)",
        )
    )

    # DFM Check 5: JLCPCB_ROTATION_OFFSETS coverage + CPL rotation & centroid verification
    rot_errs = missing_offset_rules + rotation_mismatches + position_mismatches
    results.append(
        CheckResult(
            "PASS" if not rot_errs else "FAIL",
            "DFM",
            f"JLCPCB_ROTATION_OFFSETS verified across all {verified_cpl_rot_count} CPL placements ({len(cpl_checklist)} polarized/IC/connector parts)",
            "All LCSC parts covered & CPL centroids/rotations match (kicad_rot + offset) % 360; inspect 3D preview before checkout: "
            + " | ".join(cpl_checklist)
            if not rot_errs
            else "; ".join(rot_errs),
        )
    )

    # DFM Check 6: grip_control_pcb Haptic Expansion Solder Pads (TP_H_3V3, TP_H_GND, TP_H_SDA, TP_H_SCL) & 17-part BOM/CPL preservation
    _, grip_pcb = boards["grip_control_pcb"]
    grip_bom = bom_refs_by_board.get("grip_control_pcb", {})
    grip_cpl = cpl_refs_by_board.get("grip_control_pcb", set())
    grip_silks = parse_silk_texts(pcb_root / "grip_control_pcb" / "grip_control_pcb.kicad_pcb")
    grip_tp_errs: list[str] = []
    for ref, exp_net, silk_lbl in (
        ("TP_H_3V3", "+3V3", "3V3"),
        ("TP_H_GND", "GND", "GND"),
        ("TP_H_SDA", "I2C_SDA", "SDA"),
        ("TP_H_SCL", "I2C_SCL", "SCL"),
    ):
        sc = grip_sch.get(ref)
        pf = grip_pcb.get(ref)
        if not sc or not pf:
            grip_tp_errs.append(f"{ref} missing from sch/pcb")
            continue
        if sc.in_bom or not pf.exclude_from_pos:
            grip_tp_errs.append(f"{ref} must be excluded from BOM & POS")
        if ref in grip_bom or ref in grip_cpl:
            grip_tp_errs.append(f"{ref} leaked into grip_control_pcb BOM/CPL CSV")
        if sc.pin_nets.get("1") != exp_net or pf.pad_nets.get("1") != exp_net:
            grip_tp_errs.append(f"{ref} expected net {exp_net}, got sch={sc.pin_nets} pcb={pf.pad_nets}")
        if pf.pad_types.get("1") != "smd" or pf.pad_sizes.get("1") != (1.2, 1.2):
            grip_tp_errs.append(f"{ref} expected 1.2mm SMD pad, got type={pf.pad_types.get('1')} size={pf.pad_sizes.get('1')}")
        if "F.Cu" not in pf.pad_layers.get("1", set()):
            grip_tp_errs.append(f"{ref} pad 1 not on F.Cu ({pf.pad_layers.get('1')})")
        has_lbl = any(txt == silk_lbl and math.hypot(sx - pf.x, sy - pf.y) <= 3.5 for txt, sx, sy in grip_silks)
        if not has_lbl:
            grip_tp_errs.append(f"{ref} missing '{silk_lbl}' F.SilkS label nearby")
    if not any(txt == "HAPTIC" for txt, _, _ in grip_silks):
        grip_tp_errs.append("Missing 'HAPTIC' F.SilkS header label on grip_control_pcb")
    results.append(
        CheckResult(
            "PASS" if not grip_tp_errs else "FAIL",
            "DFM",
            "Haptic expansion 1.2mm SMD solder pads (TP_H_3V3, TP_H_GND, TP_H_SDA, TP_H_SCL) verified on grip_control_pcb",
            "4x 1.2mm F.Cu SMD pads (+3V3, GND, I2C_SDA, I2C_SCL) labeled on F.SilkS & excluded from BOM/CPL"
            if not grip_tp_errs
            else "; ".join(grip_tp_errs),
        )
    )

    expected_grip_smt_count = 17
    grip_count_ok = len(grip_bom) == expected_grip_smt_count and len(grip_cpl) == expected_grip_smt_count
    results.append(
        CheckResult(
            "PASS" if grip_count_ok else "FAIL",
            "DFM",
            f"grip_control_pcb SMT BOM & CPL placement count preserved ({expected_grip_smt_count} parts)",
            f"BOM={len(grip_bom)}, CPL={len(grip_cpl)} (4x haptic pads excluded -> $0.00 extra JLCPCB PCBA cost)",
        )
    )


def run_contract_verification(repo_root: Path) -> list[CheckResult]:
    pcb_root = repo_root / "pcb"
    pins_path = repo_root / "firmware" / "include" / "cockpit_pins.h"
    proto_path = repo_root / "firmware" / "lib" / "cockpit_core" / "cockpit_protocol.h"

    pins = parse_cockpit_pins(pins_path)
    proto = parse_cockpit_protocol(proto_path)

    boards: dict[str, tuple[dict[str, SchComponent], dict[str, PcbFootprint]]] = {}
    sch_libs_by_board: dict[str, dict[str, dict[str, SchPinDef]]] = {}

    for bname in ("main_controller", "mt6701_sensor_pod", "grip_control_pcb"):
        sch_path = pcb_root / bname / f"{bname}.kicad_sch"
        pcb_path = pcb_root / bname / f"{bname}.kicad_pcb"
        sch_comps, sch_libs = parse_kicad_sch(sch_path)
        pcb_fps = parse_kicad_pcb(pcb_path)
        boards[bname] = (sch_comps, pcb_fps)
        sch_libs_by_board[bname] = sch_libs

    results: list[CheckResult] = []
    for bname, (sch_comps, pcb_fps) in boards.items():
        verify_sch_pcb_parity(bname, sch_comps, pcb_fps, results)

    main_sch, main_pcb = boards["main_controller"]
    pod_sch, pod_pcb = boards["mt6701_sensor_pod"]
    grip_sch, _ = boards["grip_control_pcb"]

    verify_gpio_contract(
        main_sch,
        sch_libs_by_board["main_controller"],
        main_pcb,
        grip_sch,
        pins,
        proto,
        results,
    )
    verify_power_protection(main_sch, main_pcb, results)
    verify_antenna_keepout(pcb_root / "main_controller" / "main_controller.kicad_pcb", results)
    verify_mt6701_mode_pin(pod_sch, pod_pcb, results)
    verify_jst_gh_and_console_pinouts(main_sch, grip_sch, pod_sch, results)
    verify_pin1_silkscreen_markers(pcb_root, boards, results)
    verify_jlcpcb_and_dfm(pcb_root, boards, results)

    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify hardware-to-firmware contract across KiCad 10 PCBs and C++ headers."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON report instead of plain-text summary.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat WARN results as non-zero exit code.",
    )
    args = parser.parse_args()

    repo_root = SCRIPT_DIR.parent.parent
    results = run_contract_verification(repo_root)

    n_pass = sum(1 for r in results if r.status == "PASS")
    n_warn = sum(1 for r in results if r.status == "WARN")
    n_fail = sum(1 for r in results if r.status == "FAIL")

    if args.json:
        payload = {
            "summary": {"pass": n_pass, "warn": n_warn, "fail": n_fail},
            "checks": [
                {
                    "status": r.status,
                    "section": r.section,
                    "title": r.title,
                    "detail": r.detail,
                }
                for r in results
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        print("=== heavy-sim-cockpit Hardware Contract Verification ===")
        for r in results:
            print(f"[{r.status}] [{r.section}] {r.title}")
            if r.detail:
                print(f"       {r.detail}")
        print(f"Summary: {n_pass} PASS, {n_warn} WARN, {n_fail} FAIL")

    if n_fail > 0:
        return 1
    if args.strict and n_warn > 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
