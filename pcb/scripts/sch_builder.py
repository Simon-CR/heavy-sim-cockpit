"""KiCad 10 Schematic (.kicad_sch) and Project (.kicad_pro) builder."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kicad_sexpr import Atom, PinDef, SymbolLibraryCache, det_uuid, format_sexpr


def make_mt6701_symbol() -> list[Any]:
    """Build custom Sensor_Magnetic:MT6701CT-STD SOP-8 symbol."""
    lib_id = "Sensor_Magnetic:MT6701CT-STD"
    pins_left = [
        ("1", "VDD", "power_in", 3.81),
        ("2", "MODE", "input", 1.27),
        ("3", "OUT", "output", -1.27),
        ("4", "GND", "power_in", -3.81),
    ]
    pins_right = [
        ("8", "CSN", "input", 3.81),
        ("7", "CLK", "input", 1.27),
        ("6", "DO", "output", -1.27),
        ("5", "PUSH", "output", -3.81),
    ]
    sub_pins: list[Any] = [
        Atom("symbol"),
        "MT6701CT-STD_1_1",
        [
            Atom("rectangle"),
            [Atom("start"), -6.35, 6.35],
            [Atom("end"), 6.35, -6.35],
            [Atom("stroke"), [Atom("width"), 0.254], [Atom("type"), Atom("default")]],
            [Atom("fill"), [Atom("type"), Atom("background")]],
        ],
    ]
    for num, name, etype, py in pins_left:
        sub_pins.append(
            [
                Atom("pin"),
                Atom(etype),
                Atom("line"),
                [Atom("at"), -10.16, py, 0],
                [Atom("length"), 3.81],
                [Atom("name"), name, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
                [Atom("number"), num, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
            ]
        )
    for num, name, etype, py in pins_right:
        sub_pins.append(
            [
                Atom("pin"),
                Atom(etype),
                Atom("line"),
                [Atom("at"), 10.16, py, 180],
                [Atom("length"), 3.81],
                [Atom("name"), name, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
                [Atom("number"), num, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
            ]
        )
    return [
        Atom("symbol"),
        lib_id,
        [Atom("pin_names"), [Atom("offset"), 1.016]],
        [Atom("exclude_from_sim"), Atom("no")],
        [Atom("in_bom"), Atom("yes")],
        [Atom("on_board"), Atom("yes")],
        [Atom("property"), "Reference", "U", [Atom("at"), 0, 7.62, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
        [Atom("property"), "Value", "MT6701CT-STD", [Atom("at"), 0, -7.62, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
        [Atom("property"), "Footprint", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        [Atom("property"), "Datasheet", "~", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        [Atom("property"), "Description", "MagnTek MT6701CT-STD 14-bit Magnetic Angle Sensor", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        sub_pins,
    ]


def make_sw_spdt_shield_symbol() -> list[Any]:
    """Build Switch:SW_SPDT_SH (pins 1, 2, 3, SH)."""
    lib_id = "Switch:SW_SPDT_SH"
    pins = [
        ("1", "A", "passive", -7.62, 2.54, 0),
        ("2", "B", "passive", 7.62, 0.0, 180),
        ("3", "C", "passive", -7.62, -2.54, 0),
        ("SH", "SH", "passive", 0.0, -7.62, 90),
    ]
    sub_pins: list[Any] = [
        Atom("symbol"),
        "SW_SPDT_SH_1_1",
        [
            Atom("rectangle"),
            [Atom("start"), -5.08, 5.08],
            [Atom("end"), 5.08, -5.08],
            [Atom("stroke"), [Atom("width"), 0.254], [Atom("type"), Atom("default")]],
            [Atom("fill"), [Atom("type"), Atom("background")]],
        ],
    ]
    for num, name, etype, px, py, ang in pins:
        sub_pins.append(
            [
                Atom("pin"),
                Atom(etype),
                Atom("line"),
                [Atom("at"), px, py, ang],
                [Atom("length"), 2.54],
                [Atom("name"), name, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
                [Atom("number"), num, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
            ]
        )
    return [
        Atom("symbol"),
        lib_id,
        [Atom("pin_names"), [Atom("offset"), 1.016]],
        [Atom("exclude_from_sim"), Atom("no")],
        [Atom("in_bom"), Atom("yes")],
        [Atom("on_board"), Atom("yes")],
        [Atom("property"), "Reference", "SW", [Atom("at"), 0, 6.35, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
        [Atom("property"), "Value", "SW_SPDT", [Atom("at"), 0, 8.89, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
        [Atom("property"), "Footprint", "Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        [Atom("property"), "Datasheet", "~", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        [Atom("property"), "Description", "SPDT slide switch with shield pads", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        sub_pins,
    ]


def make_sn74lv1t34_symbol() -> list[Any]:
    """Build custom Logic_LevelTranslator:SN74LV1T34 SOT-23-5 single-bit level shifter symbol."""
    lib_id = "Logic_LevelTranslator:SN74LV1T34"
    pins = [
        ("1", "NC", "no_connect", -7.62, -2.54, 0),
        ("2", "A", "input", -7.62, 2.54, 0),
        ("3", "GND", "power_in", 0.0, -7.62, 90),
        ("4", "Y", "output", 7.62, 0.0, 180),
        ("5", "VCC", "power_in", 0.0, 7.62, 270),
    ]
    sub_pins: list[Any] = [
        Atom("symbol"),
        "SN74LV1T34_1_1",
        [
            Atom("rectangle"),
            [Atom("start"), -5.08, 5.08],
            [Atom("end"), 5.08, -5.08],
            [Atom("stroke"), [Atom("width"), 0.254], [Atom("type"), Atom("default")]],
            [Atom("fill"), [Atom("type"), Atom("background")]],
        ],
    ]
    for num, name, etype, px, py, ang in pins:
        sub_pins.append(
            [
                Atom("pin"),
                Atom(etype),
                Atom("line"),
                [Atom("at"), px, py, ang],
                [Atom("length"), 2.54],
                [Atom("name"), name, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
                [Atom("number"), num, [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
            ]
        )
    return [
        Atom("symbol"),
        lib_id,
        [Atom("pin_names"), [Atom("offset"), 1.016]],
        [Atom("exclude_from_sim"), Atom("no")],
        [Atom("in_bom"), Atom("yes")],
        [Atom("on_board"), Atom("yes")],
        [Atom("property"), "Reference", "U", [Atom("at"), -5.08, 6.35, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
        [Atom("property"), "Value", "SN74LV1T34DBVR", [Atom("at"), 5.08, -6.35, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]]],
        [Atom("property"), "Footprint", "Package_TO_SOT_SMD:SOT-23-5", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        [Atom("property"), "Datasheet", "https://www.ti.com/lit/ds/symlink/sn74lv1t34.pdf", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        [Atom("property"), "Description", "Single Power Supply Single Buffer Gate CMOS Logic Level Shifter, SOT-23-5", [Atom("at"), 0, 0, 0], [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]]],
        sub_pins,
    ]


@dataclass
class ComponentSpec:
    ref: str
    lib_id: str
    value: str
    footprint: str
    sch_x: float
    sch_y: float
    sch_angle: float = 0.0
    pin_nets: dict[str, str | None] = field(default_factory=dict)  # None = NC
    pcb_x: float = 0.0
    pcb_y: float = 0.0
    pcb_angle: float = 0.0
    lcsc_part: str = ""
    in_bom: bool = True
    on_board: bool = True
    exclude_from_pos: bool = False
    hide_ref: bool = False
    sch_uuid: str = ""


class SchematicBuilder:
    """Builds a KiCad 10 .kicad_sch and .kicad_pro from ComponentSpecs."""

    def __init__(self, project_name: str, sym_cache: SymbolLibraryCache) -> None:
        self.project_name = project_name
        self.sym_cache = sym_cache
        self.root_uuid = det_uuid(f"sch_root:{project_name}")
        self.components: list[ComponentSpec] = []
        self.used_lib_ids: set[str] = set()
        self.symbols_out: list[list[Any]] = []
        self.wires_out: list[list[Any]] = []
        self.labels_out: list[list[Any]] = []
        self.nc_out: list[list[Any]] = []
        self.texts_out: list[list[Any]] = []
        self._pwr_idx = 0

    @staticmethod
    def _pin_sheet_pos(
        sx: float, sy: float, s_ang: float, pin: PinDef
    ) -> tuple[float, float, float]:
        """Compute pin tip (x, y) and outward wire angle in schematic sheet coords."""
        th = math.radians(s_ang)
        rx = pin.x * math.cos(th) - pin.y * math.sin(th)
        ry = pin.x * math.sin(th) + pin.y * math.cos(th)
        wx = round(sx + rx, 4)
        wy = round(sy - ry, 4)
        # In symbol space, pin points from tip inward at pin.angle; outward is pin.angle + 180
        # Wait: let's track outward direction in sheet space (Y-down):
        out_sym_ang = math.radians((pin.angle + 180.0 + s_ang) % 360.0)
        dx = math.cos(out_sym_ang)
        dy = -math.sin(out_sym_ang)
        out_sheet_ang = math.degrees(math.atan2(-dy, dx)) % 360.0
        return wx, wy, out_sheet_ang

    def add_note(self, x: float, y: float, text: str) -> None:
        self.texts_out.append(
            [
                Atom("text"),
                text,
                [Atom("exclude_from_sim"), Atom("no")],
                [Atom("at"), x, y, 0],
                [
                    Atom("effects"),
                    [Atom("font"), [Atom("size"), 1.5, 1.5]],
                    [Atom("justify"), Atom("left")],
                ],
                [Atom("uuid"), det_uuid(f"note:{self.project_name}:{x}:{y}:{text[:20]}")],
            ]
        )

    def add_power_symbol(self, lib_id: str, net_name: str, x: float, y: float, angle: float = 0.0) -> None:
        self._pwr_idx += 1
        ref = f"#PWR{self._pwr_idx:03d}" if lib_id != "power:PWR_FLAG" else f"#FLG{self._pwr_idx:03d}"
        self.used_lib_ids.add(lib_id)
        sym_uuid = det_uuid(f"pwr:{self.project_name}:{ref}")
        self.symbols_out.append(
            [
                Atom("symbol"),
                [Atom("lib_id"), lib_id],
                [Atom("at"), round(x, 4), round(y, 4), angle],
                [Atom("unit"), 1],
                [Atom("exclude_from_sim"), Atom("no")],
                [Atom("in_bom"), Atom("yes")],
                [Atom("on_board"), Atom("yes")],
                [Atom("dnp"), Atom("no")],
                [Atom("fields_autoplaced"), Atom("yes")],
                [Atom("uuid"), sym_uuid],
                [
                    Atom("property"),
                    "Reference",
                    ref,
                    [Atom("at"), round(x, 4), round(y + 2.54, 4), 0],
                    [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
                ],
                [
                    Atom("property"),
                    "Value",
                    net_name,
                    [Atom("at"), round(x, 4), round(y - 2.54, 4), 0],
                    [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]],
                ],
                [
                    Atom("property"),
                    "Footprint",
                    "",
                    [Atom("at"), round(x, 4), round(y, 4), 0],
                    [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
                ],
                [
                    Atom("property"),
                    "Datasheet",
                    "",
                    [Atom("at"), round(x, 4), round(y, 4), 0],
                    [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
                ],
                [
                    Atom("property"),
                    "Description",
                    "",
                    [Atom("at"), round(x, 4), round(y, 4), 0],
                    [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
                ],
                [Atom("pin"), "1", [Atom("uuid"), det_uuid(f"pwrpin:{sym_uuid}:1")]],
                [
                    Atom("instances"),
                    [
                        Atom("project"),
                        self.project_name,
                        [
                            Atom("path"),
                            f"/{self.root_uuid}",
                            [Atom("reference"), ref],
                            [Atom("unit"), 1],
                        ],
                    ],
                ],
            ]
        )

    def add_component(self, comp: ComponentSpec) -> None:
        comp.sch_uuid = det_uuid(f"sch_sym:{self.project_name}:{comp.ref}")
        self.components.append(comp)
        self.used_lib_ids.add(comp.lib_id)

        pins = self.sym_cache.get_pins(comp.lib_id)
        pin_entries: list[list[Any]] = []
        for pnum in pins:
            pin_entries.append(
                [Atom("pin"), pnum, [Atom("uuid"), det_uuid(f"pin:{comp.sch_uuid}:{pnum}")]]
            )

        sym_node: list[Any] = [
            Atom("symbol"),
            [Atom("lib_id"), comp.lib_id],
            [Atom("at"), round(comp.sch_x, 4), round(comp.sch_y, 4), comp.sch_angle],
            [Atom("unit"), 1],
            [Atom("exclude_from_sim"), Atom("no")],
            [Atom("in_bom"), Atom("yes" if comp.in_bom else "no")],
            [Atom("on_board"), Atom("yes" if comp.on_board else "no")],
            [Atom("dnp"), Atom("no")],
            [Atom("fields_autoplaced"), Atom("yes")],
            [Atom("uuid"), comp.sch_uuid],
            [
                Atom("property"),
                "Reference",
                comp.ref,
                [Atom("at"), round(comp.sch_x, 4), round(comp.sch_y - 3.81, 4), 0],
                [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]],
            ],
            [
                Atom("property"),
                "Value",
                comp.value,
                [Atom("at"), round(comp.sch_x, 4), round(comp.sch_y + 3.81, 4), 0],
                [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]]],
            ],
            [
                Atom("property"),
                "Footprint",
                comp.footprint,
                [Atom("at"), round(comp.sch_x, 4), round(comp.sch_y, 4), 0],
                [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
            ],
            [
                Atom("property"),
                "Datasheet",
                "~",
                [Atom("at"), round(comp.sch_x, 4), round(comp.sch_y, 4), 0],
                [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
            ],
            [
                Atom("property"),
                "Description",
                "",
                [Atom("at"), round(comp.sch_x, 4), round(comp.sch_y, 4), 0],
                [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
            ],
        ]
        if comp.lcsc_part:
            sym_node.append(
                [
                    Atom("property"),
                    "LCSC",
                    comp.lcsc_part,
                    [Atom("at"), round(comp.sch_x, 4), round(comp.sch_y, 4), 0],
                    [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
                ]
            )
        sym_node.extend(pin_entries)
        sym_node.append(
            [
                Atom("instances"),
                [
                    Atom("project"),
                    self.project_name,
                    [
                        Atom("path"),
                        f"/{self.root_uuid}",
                        [Atom("reference"), comp.ref],
                        [Atom("unit"), 1],
                    ],
                ],
            ]
        )
        self.symbols_out.append(sym_node)

        # Wire each pin to a global label, power symbol, or no_connect
        # Snap stub length to 5.08 mm (200 mil)
        for pnum, pdef in pins.items():
            net = comp.pin_nets.get(pnum, None)
            px, py, out_ang = self._pin_sheet_pos(comp.sch_x, comp.sch_y, comp.sch_angle, pdef)
            if net is None:
                self.nc_out.append(
                    [
                        Atom("no_connect"),
                        [Atom("at"), px, py],
                        [Atom("uuid"), det_uuid(f"nc:{comp.sch_uuid}:{pnum}")],
                    ]
                )
                continue

            # Add 5.08mm wire stub along outward angle
            rad = math.radians(out_ang)
            ex = round(px + 5.08 * math.cos(rad), 4)
            ey = round(py - 5.08 * math.sin(rad), 4)
            self.wires_out.append(
                [
                    Atom("wire"),
                    [Atom("pts"), [Atom("xy"), px, py], [Atom("xy"), ex, ey]],
                    [Atom("stroke"), [Atom("width"), 0], [Atom("type"), Atom("default")]],
                    [Atom("uuid"), det_uuid(f"wire:{comp.sch_uuid}:{pnum}")],
                ]
            )

            power_map = {
                "GND": "power:GND",
                "+3V3": "power:+3V3",
                "VBUS": "power:VBUS",
                "VBAT": "power:+BATT",
            }
            if net in power_map:
                pwr_lib = power_map[net]
                # Power symbols point UP (pin at 0,0 with pin angle 90 or 270)
                # Placing at (ex, ey) connects directly to wire endpoint!
                pwr_ang = 0.0
                if net == "GND" and ey < comp.sch_y:
                    pwr_ang = 180.0
                self.add_power_symbol(pwr_lib, net, ex, ey, pwr_ang)
            else:
                # Place global_label at (ex, ey) oriented away from wire
                # KiCad global_label: angle 0 = text extends right (wire attaches on left)
                # angle 180 = text extends left (wire attaches on right)
                lbl_ang = 0
                just = Atom("left")
                if abs(math.cos(rad)) < 0.5:
                    lbl_ang = 90 if math.sin(rad) > 0 else 270
                elif math.cos(rad) < 0:
                    lbl_ang = 180
                    just = Atom("right")
                self.labels_out.append(
                    [
                        Atom("global_label"),
                        net,
                        [Atom("shape"), Atom("bidirectional")],
                        [Atom("at"), ex, ey, lbl_ang],
                        [Atom("fields_autoplaced"), Atom("yes")],
                        [
                            Atom("effects"),
                            [Atom("font"), [Atom("size"), 1.0, 1.0]],
                            [Atom("justify"), just],
                        ],
                        [Atom("uuid"), det_uuid(f"glbl:{comp.sch_uuid}:{pnum}")],
                        [
                            Atom("property"),
                            "Intersheetrefs",
                            "${INTERSHEET_REFS}",
                            [Atom("at"), ex, ey, 0],
                            [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
                        ],
                    ]
                )

    def add_pwr_flag(self, net_name: str, x: float, y: float) -> None:
        """Attach a PWR_FLAG symbol + power symbol at (x, y) to satisfy ERC power_pin_not_driven."""
        power_map = {
            "GND": "power:GND",
            "+3V3": "power:+3V3",
            "VBUS": "power:VBUS",
            "VBAT": "power:+BATT",
        }
        if net_name in power_map:
            pwr_lib = power_map[net_name]
            self.add_power_symbol(pwr_lib, net_name, x, y, 0.0)
            self.add_power_symbol("power:PWR_FLAG", "PWR_FLAG", x, y, 0.0)
        else:
            # Attach PWR_FLAG via a global_label for switched power nets like V_SW
            self.add_power_symbol("power:PWR_FLAG", "PWR_FLAG", x, y, 0.0)
            self.labels_out.append(
                [
                    Atom("global_label"),
                    net_name,
                    [Atom("shape"), Atom("bidirectional")],
                    [Atom("at"), round(x, 4), round(y, 4), 180],
                    [Atom("fields_autoplaced"), Atom("yes")],
                    [
                        Atom("effects"),
                        [Atom("font"), [Atom("size"), 1.0, 1.0]],
                        [Atom("justify"), Atom("right")],
                    ],
                    [Atom("uuid"), det_uuid(f"glbl_flg:{self.project_name}:{net_name}")],
                    [
                        Atom("property"),
                        "Intersheetrefs",
                        "${INTERSHEET_REFS}",
                        [Atom("at"), round(x, 4), round(y, 4), 0],
                        [Atom("effects"), [Atom("font"), [Atom("size"), 1.27, 1.27]], [Atom("hide"), Atom("yes")]],
                    ],
                ]
            )

    def write_files(self, out_dir: Path) -> tuple[Path, Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        sch_path = out_dir / f"{self.project_name}.kicad_sch"
        pro_path = out_dir / f"{self.project_name}.kicad_pro"

        lib_syms = [self.sym_cache.get_resolved_symbol(lid) for lid in sorted(self.used_lib_ids)]
        sch_tree: list[Any] = [
            Atom("kicad_sch"),
            [Atom("version"), 20250114],
            [Atom("generator"), "eeschema"],
            [Atom("generator_version"), "10.0"],
            [Atom("uuid"), self.root_uuid],
            [Atom("paper"), "A3"],
            [Atom("lib_symbols"), *lib_syms],
            *self.texts_out,
            *self.wires_out,
            *self.nc_out,
            *self.labels_out,
            *self.symbols_out,
            [
                Atom("sheet_instances"),
                [Atom("path"), "/", [Atom("page"), "1"]],
            ],
            [Atom("embedded_fonts"), Atom("no")],
        ]
        sch_path.write_text(format_sexpr(sch_tree) + "\n", encoding="utf-8", newline="\n")

        pro_data = build_kicad_pro(self.project_name, self.root_uuid)
        pro_path.write_text(json.dumps(pro_data, indent=2) + "\n", encoding="utf-8", newline="\n")
        return sch_path, pro_path


def build_kicad_pro(project_name: str, root_uuid: str) -> dict[str, Any]:
    """Build a valid KiCad 10 .kicad_pro dict with JLCPCB 2-layer DRC rules."""
    return {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "apply_defaults_to_fp_fields": False,
                    "apply_defaults_to_fp_shapes": False,
                    "apply_defaults_to_fp_text": False,
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_italic": False,
                    "copper_text_size_h": 1.2,
                    "copper_text_size_v": 1.2,
                    "copper_text_thickness": 0.25,
                    "copper_text_upright": False,
                    "courtyard_line_width": 0.05,
                    "fab_line_width": 0.1,
                    "fab_text_italic": False,
                    "fab_text_size_h": 1.0,
                    "fab_text_size_v": 1.0,
                    "fab_text_thickness": 0.15,
                    "fab_text_upright": False,
                    "other_line_width": 0.15,
                    "other_text_italic": False,
                    "other_text_size_h": 1.0,
                    "other_text_size_v": 1.0,
                    "other_text_thickness": 0.15,
                    "other_text_upright": False,
                    "silk_line_width": 0.15,
                    "silk_text_italic": False,
                    "silk_text_size_h": 0.8,
                    "silk_text_size_v": 0.8,
                    "silk_text_thickness": 0.15,
                    "silk_text_upright": False,
                    "zones": {"45_degree_only": False, "min_clearance": 0.25},
                },
                "diff_pair_dimensions": [],
                "drc_exclusions": [],
                "meta": {"version": 2},
                "rule_severities": {
                    "annular_width": "error",
                    "clearance": "error",
                    "connection_width": "warning",
                    "copper_edge_clearance": "error",
                    "copper_sliver": "warning",
                    "courtyards_overlap": "error",
                    "creepage": "error",
                    "drill_out_of_range": "error",
                    "duplicate_footprints": "error",
                    "extra_footprint": "error",
                    "footprint": "error",
                    "footprint_filters_mismatch": "ignore",
                    "footprint_symbol_mismatch": "ignore",
                    "footprint_type_mismatch": "error",
                    "hole_clearance": "error",
                    "hole_near_hole": "error",
                    "hole_to_hole": "error",
                    "invalid_outline": "error",
                    "isolated_copper": "warning",
                    "item_on_disabled_layer": "error",
                    "items_not_allowed": "error",
                    "lib_footprint_issues": "ignore",
                    "lib_footprint_mismatch": "ignore",
                    "malformed_courtyard": "error",
                    "missing_courtyard": "ignore",
                    "missing_footprint": "error",
                    "net_conflict": "error",
                    "npth_inside_courtyard": "ignore",
                    "padstack": "error",
                    "pth_inside_courtyard": "ignore",
                    "shorting_items": "error",
                    "silk_edge_clearance": "ignore",
                    "silk_over_copper": "ignore",
                    "silk_overlap": "ignore",
                    "solder_mask_bridge": "ignore",
                    "starved_thermal": "warning",
                    "text_height": "ignore",
                    "text_thickness": "ignore",
                    "through_hole_pad_without_hole": "error",
                    "track_angle": "error",
                    "track_dangling": "error",
                    "track_segment_length": "error",
                    "track_width": "error",
                    "tracks_crossing": "error",
                    "unconnected_items": "error",
                    "unresolved_variable": "error",
                    "via_dangling": "error",
                    "zone_has_empty_net": "error",
                    "zones_intersect": "error",
                },
                "rules": {
                    "allow_blind_buried_vias": False,
                    "allow_microvias": False,
                    "max_error": 0.005,
                    "min_clearance": 0.15,
                    "min_connection": 0.0,
                    "min_copper_edge_clearance": 0.25,
                    "min_groove_width": 0.0,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_microvia_diameter": 0.2,
                    "min_microvia_drill": 0.1,
                    "min_resolved_spokes": 2,
                    "min_silk_clearance": 0.0,
                    "min_text_height": 0.8,
                    "min_text_thickness": 0.08,
                    "min_through_hole_diameter": 0.2,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.5,
                    "solder_mask_clearance": 0.0,
                    "solder_mask_min_width": 0.0,
                    "solder_mask_to_copper_clearance": 0.0,
                    "use_height_for_length_calcs": True,
                },
                "via_dimensions": [],
                "zones_allow_external_fillets": False,
                "zones_use_no_outline": True,
            },
            "layer_pairs": [],
            "layer_presets": [],
            "viewports": [],
        },
        "boards": [],
        "cvpcb": {"equivalence_files": []},
        "erc": {
            "erc_exclusions": [],
            "meta": {"version": 0},
            "rule_severities": {
                "bus_definition_conflict": "error",
                "bus_entry_needed": "error",
                "bus_label_syntax": "error",
                "bus_to_bus_conflict": "error",
                "bus_to_net_conflict": "error",
                "conflicting_netclasses": "error",
                "different_unit_footprint": "error",
                "different_unit_net": "error",
                "duplicate_reference": "error",
                "duplicate_sheet_names": "error",
                "endpoint_off_grid": "warning",
                "extra_units": "error",
                "footprint_filter": "ignore",
                "footprint_link_issues": "ignore",
                "four_way_junction": "ignore",
                "global_label_dangling": "error",
                "hier_label_mismatch": "error",
                "label_dangling": "error",
                "label_multiple_wires": "warning",
                "lib_symbol_issues": "ignore",
                "lib_symbol_mismatch": "ignore",
                "missing_bidi_pin": "warning",
                "missing_input_pin": "warning",
                "missing_power_pin": "error",
                "missing_unit": "warning",
                "multiple_net_names": "warning",
                "net_not_bus_member": "warning",
                "no_connect_connected": "error",
                "no_connect_dangling": "error",
                "pin_not_connected": "error",
                "pin_not_driven": "error",
                "pin_to_pin": "warning",
                "power_pin_not_driven": "error",
                "same_local_global_label": "warning",
                "similar_label_and_power": "warning",
                "similar_labels": "warning",
                "similar_power": "warning",
                "simulation_model_issue": "ignore",
                "single_global_label": "ignore",
                "unannotated": "error",
                "unconnected_wire_endpoint": "error",
                "unit_value_mismatch": "error",
                "unresolved_variable": "error",
                "wire_dangling": "error",
            },
        },
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": f"{project_name}.kicad_pro", "version": 3},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.15,
                    "diff_pair_gap": 0.25,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.2,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 2147483647,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                    "wire_width": 6,
                }
            ],
            "meta": {"version": 4},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": [],
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {
            "annotate_start_num": 0,
            "connection_grid_size": 50.0,
            "drawing": {
                "default_line_thickness": 6.0,
                "default_text_size": 50.0,
                "junction_size_choice": 3,
                "label_size_ratio": 0.375,
                "pin_symbol_size": 25.0,
                "text_offset_ratio": 0.15,
            },
            "legacy_lib_dir": "",
            "legacy_lib_list": [],
            "meta": {"version": 1},
            "subpart_first_id": 65,
            "subpart_id_separator": 0,
        },
        "sheets": [[root_uuid, "Root"]],
        "text_variables": {},
    }
