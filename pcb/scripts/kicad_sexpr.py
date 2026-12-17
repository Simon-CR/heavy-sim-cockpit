"""KiCad S-expression parser, symbol resolver, and footprint embedder."""

from __future__ import annotations

import copy
import math
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def det_uuid(seed: str) -> str:
    """Return a deterministic UUID v5 string from a seed."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"heavy-sim-cockpit:{seed}"))


class Atom(str):
    """Unquoted S-expression atom."""


def tokenize(text: str) -> list[str]:
    """Tokenize a KiCad S-expression string."""
    tokens: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c in "()":
            tokens.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            buf: list[str] = ['"']
            while j < n:
                ch = text[j]
                if ch == "\\":
                    if j + 1 < n:
                        buf.append(text[j : j + 2])
                        j += 2
                        continue
                buf.append(ch)
                if ch == '"':
                    j += 1
                    break
                j += 1
            tokens.append("".join(buf))
            i = j
        else:
            j = i
            while j < n and text[j] not in " \t\r\n()":
                j += 1
            tokens.append(text[i:j])
            i = j
    return tokens


def unquote(tok: str) -> str:
    if len(tok) >= 2 and tok[0] == '"' and tok[-1] == '"':
        inner = tok[1:-1]
        return inner.replace('\\"', '"').replace("\\\\", "\\").replace("\\n", "\n")
    return tok


def quote_str(s: str) -> str:
    escaped = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'


def parse_sexpr(text: str) -> list[Any]:
    """Parse a KiCad S-expression document into nested Python lists."""
    tokens = tokenize(text)
    stack: list[list[Any]] = [[]]
    for tok in tokens:
        if tok == "(":
            lst: list[Any] = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            if len(stack) == 1:
                raise ValueError("Unbalanced ')' in S-expression")
            stack.pop()
        else:
            if tok.startswith('"'):
                stack[-1].append(unquote(tok))
            else:
                stack[-1].append(Atom(tok))
    if len(stack) != 1:
        raise ValueError("Unclosed '(' in S-expression")
    return stack[0][0] if len(stack[0]) == 1 else stack[0]


_INLINE_HEADS = {
    "xy",
    "at",
    "size",
    "start",
    "end",
    "center",
    "mid",
    "pts",
    "offset",
    "scale",
    "rotate",
    "xyz",
    "font",
    "stroke",
    "fill",
    "effects",
    "justify",
    "color",
    "layers",
    "drill",
    "net",
    "teardrops",
    "keepout",
    "pin_names",
    "pin_numbers",
    "number",
    "name",
}


def format_sexpr(node: Any, indent: int = 0) -> str:
    """Format nested Python lists back to KiCad S-expression syntax."""
    if isinstance(node, Atom):
        return str(node)
    if isinstance(node, str):
        return quote_str(node)
    if isinstance(node, (int, float)):
        return str(node)
    if not isinstance(node, list):
        return str(node)
    if not node:
        return "()"

    head = str(node[0]) if node else ""
    has_sublist = any(isinstance(x, list) for x in node[1:])

    # Keep small or leaf nodes inline
    if not has_sublist or (
        head in _INLINE_HEADS
        and all(
            not isinstance(x, list)
            or (
                len(x) <= 4
                and not any(isinstance(y, list) for y in x)
            )
            for x in node[1:]
        )
        and len(node) <= 10
    ):
        parts = [format_sexpr(x, indent) for x in node]
        return "(" + " ".join(parts) + ")"

    pad = "\t" * indent
    child_pad = "\t" * (indent + 1)
    lines = ["(" + format_sexpr(node[0], indent)]
    inline_args: list[str] = []
    started_multiline = False
    for child in node[1:]:
        if not started_multiline and not isinstance(child, list):
            inline_args.append(format_sexpr(child, indent))
        else:
            if inline_args:
                lines[0] += " " + " ".join(inline_args)
                inline_args.clear()
            started_multiline = True
            lines.append(child_pad + format_sexpr(child, indent + 1))
    if inline_args:
        lines[0] += " " + " ".join(inline_args)
    return "\n".join(lines) + f"\n{pad})"


def find_children(node: list[Any], head: str) -> list[list[Any]]:
    return [x for x in node if isinstance(x, list) and x and x[0] == head]


def find_child(node: list[Any], head: str) -> list[Any] | None:
    for x in node:
        if isinstance(x, list) and x and x[0] == head:
            return x
    return None


@dataclass
class PinDef:
    number: str
    name: str
    etype: str
    x: float
    y: float
    angle: float


class SymbolLibraryCache:
    """Loads KiCad .kicad_sym libraries and resolves symbol inheritance."""

    def __init__(self, symbols_dir: Path) -> None:
        self.symbols_dir = symbols_dir
        self._libs: dict[str, dict[str, list[Any]]] = {}
        self._custom: dict[str, list[Any]] = {}

    def register_custom(self, lib_id: str, sym_sexpr: list[Any]) -> None:
        self._custom[lib_id] = copy.deepcopy(sym_sexpr)

    def _load_lib(self, lib_name: str) -> dict[str, list[Any]]:
        if lib_name in self._libs:
            return self._libs[lib_name]
        lib_path = self.symbols_dir / f"{lib_name}.kicad_sym"
        if not lib_path.is_file():
            raise FileNotFoundError(f"Symbol library not found: {lib_path}")
        tree = parse_sexpr(lib_path.read_text(encoding="utf-8"))
        mapping: dict[str, list[Any]] = {}
        for item in tree[1:]:
            if isinstance(item, list) and item and item[0] == "symbol":
                mapping[item[1]] = item
        self._libs[lib_name] = mapping
        return mapping

    def get_resolved_symbol(self, lib_id: str) -> list[Any]:
        """Return a flattened (symbol 'Lib:Name' ...) node ready for lib_symbols."""
        if lib_id in self._custom:
            return copy.deepcopy(self._custom[lib_id])

        lib_name, sym_name = lib_id.split(":", 1)
        lib = self._load_lib(lib_name)
        if sym_name not in lib:
            raise KeyError(f"Symbol '{sym_name}' not found in {lib_name}.kicad_sym")
        raw = copy.deepcopy(lib[sym_name])
        ext = find_child(raw, "extends")
        if ext is None:
            raw[1] = lib_id
            return raw

        parent_name = ext[1]
        parent = copy.deepcopy(lib[parent_name])
        # Build flattened symbol from parent, overriding properties from child
        child_props: dict[str, list[Any]] = {}
        for p in find_children(raw, "property"):
            child_props[p[1]] = p

        out: list[Any] = [Atom("symbol"), lib_id]
        for item in parent[2:]:
            if isinstance(item, list) and item:
                if item[0] == "property" and item[1] in child_props:
                    out.append(child_props[item[1]])
                elif item[0] == "symbol":
                    sub = copy.deepcopy(item)
                    sub[1] = sub[1].replace(parent_name, sym_name, 1)
                    out.append(sub)
                else:
                    out.append(item)
        # Append any properties only in child
        parent_prop_names = {p[1] for p in find_children(parent, "property")}
        for pname, pnode in child_props.items():
            if pname not in parent_prop_names:
                out.append(pnode)
        return out

    def get_pins(self, lib_id: str) -> dict[str, PinDef]:
        """Extract all pin definitions (number -> PinDef) for a symbol."""
        sym = self.get_resolved_symbol(lib_id)
        pins: dict[str, PinDef] = {}
        for sub in find_children(sym, "symbol"):
            for pin in find_children(sub, "pin"):
                etype = str(pin[1])
                at_node = find_child(pin, "at")
                px, py = float(at_node[1]), float(at_node[2])
                ang = float(at_node[3]) if len(at_node) > 3 else 0.0
                name_node = find_child(pin, "name")
                num_node = find_child(pin, "number")
                pnum = str(num_node[1])
                pname = str(name_node[1])
                pins[pnum] = PinDef(pnum, pname, etype, px, py, ang)
        return pins

    def is_power_symbol(self, lib_id: str) -> bool:
        sym = self.get_resolved_symbol(lib_id)
        return find_child(sym, "power") is not None


@dataclass
class PadInfo:
    number: str
    pad_type: str  # smd, thru_hole, np_thru_hole
    shape: str
    wx: float  # board world X
    wy: float  # board world Y
    sx: float  # effective X size on board
    sy: float  # effective Y size on board
    drill: float
    layers: list[str]
    net_name: str | None


class FootprintLoader:
    """Loads KiCad .kicad_mod footprints and embeds them into .kicad_pcb."""

    def __init__(self, footprints_dir: Path) -> None:
        self.footprints_dir = footprints_dir
        self._cache: dict[str, list[Any]] = {}
        self._custom: dict[str, list[Any]] = {}

    def register_custom(self, fp_id: str, fp_sexpr: list[Any]) -> None:
        self._custom[fp_id] = copy.deepcopy(fp_sexpr)

    def _load_raw(self, fp_id: str) -> list[Any]:
        if fp_id in self._custom:
            return copy.deepcopy(self._custom[fp_id])
        if fp_id in self._cache:
            return copy.deepcopy(self._cache[fp_id])
        lib_name, fp_name = fp_id.split(":", 1)
        path = self.footprints_dir / f"{lib_name}.pretty" / f"{fp_name}.kicad_mod"
        if not path.is_file():
            raise FileNotFoundError(f"Footprint not found: {path}")
        parsed = parse_sexpr(path.read_text(encoding="utf-8"))
        self._cache[fp_id] = parsed
        return copy.deepcopy(parsed)

    def build_embedded_footprint(
        self,
        fp_id: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        angle: float,
        pad_nets: dict[str, tuple[int, str]],
        sch_root_uuid: str,
        sch_sym_uuid: str,
        sheet_file: str,
        lcsc_part: str = "",
        hide_ref: bool = False,
        exclude_from_pos: bool = False,
        exclude_from_bom: bool = False,
    ) -> tuple[list[Any], list[PadInfo]]:
        """Return an embedded (footprint ...) S-expression and board-space PadInfo list."""
        raw = self._load_raw(fp_id)
        out: list[Any] = [Atom("footprint"), fp_id]
        layer_node = find_child(raw, "layer") or [Atom("layer"), "F.Cu"]
        out.append(layer_node)
        out.append([Atom("uuid"), det_uuid(f"fp:{sheet_file}:{ref}")])
        if angle % 360 != 0:
            out.append([Atom("at"), round(x, 4), round(y, 4), round(angle % 360, 4)])
        else:
            out.append([Atom("at"), round(x, 4), round(y, 4)])

        pad_infos: list[PadInfo] = []
        rad = math.radians(-angle)  # KiCad PCB rotation is CCW in Y-down screen? Wait: let's verify!
        # Wait: in KiCad PCB (Y-down), positive rotation angle is CCW visually, which is:
        # x' = x*cos(a) + y*sin(a), y' = -x*sin(a) + y*cos(a) !
        # Wait: let's double check KiCad PCB rotation formula empirically with kicad-cli!
        ca = math.cos(math.radians(angle))
        sa = math.sin(math.radians(angle))

        skip_heads = {"version", "generator", "generator_version", "layer"}
        pad_idx = 0
        for item in raw[2:]:
            if not isinstance(item, list) or not item:
                continue
            head = item[0]
            if head in skip_heads:
                continue
            if head == "property":
                pname = item[1]
                pnode = copy.deepcopy(item)
                if pname == "Reference":
                    pnode[2] = ref
                    if hide_ref and find_child(pnode, "hide") is None:
                        pnode.append([Atom("hide"), Atom("yes")])
                elif pname == "Value":
                    pnode[2] = value
                if find_child(pnode, "uuid") is None:
                    pnode.append([Atom("uuid"), det_uuid(f"fp_prop:{ref}:{pname}")])
                out.append(pnode)
                continue

            if head == "attr":
                anode = copy.deepcopy(item)
                if exclude_from_pos and Atom("exclude_from_pos_files") not in anode:
                    anode.append(Atom("exclude_from_pos_files"))
                if exclude_from_bom and Atom("exclude_from_bom") not in anode:
                    anode.append(Atom("exclude_from_bom"))
                out.append(anode)
                continue

            if head == "pad":
                pad_idx += 1
                pnode = copy.deepcopy(item)
                pnum = str(pnode[1])
                ptype = str(pnode[2])
                pshape = str(pnode[3])
                at_n = find_child(pnode, "at")
                lx, ly = float(at_n[1]), float(at_n[2])
                lp_ang = float(at_n[3]) if len(at_n) > 3 else 0.0
                # Transform local pad coordinates to board coordinates (Y-down CCW rotation)
                wx = x + (lx * ca + ly * sa)
                wy = y + (-lx * sa + ly * ca)

                # Update pad's own rotation if parent footprint rotated
                tot_ang = (lp_ang + angle) % 360
                if len(at_n) > 3:
                    at_n[3] = round(tot_ang, 4)
                elif angle % 360 != 0:
                    at_n.append(round(tot_ang, 4))

                sz_n = find_child(pnode, "size")
                psx, psy = float(sz_n[1]), float(sz_n[2])
                # Effective axis-aligned bounding size on board after tot_ang
                t_rad = math.radians(tot_ang)
                eff_sx = abs(psx * math.cos(t_rad)) + abs(psy * math.sin(t_rad))
                eff_sy = abs(psx * math.sin(t_rad)) + abs(psy * math.cos(t_rad))

                drill_n = find_child(pnode, "drill")
                drill_d = 0.0
                if drill_n:
                    nums = [v for v in drill_n[1:] if isinstance(v, (int, float)) or (isinstance(v, Atom) and v.replace(".", "", 1).isdigit())]
                    if nums:
                        drill_d = max(float(v) for v in nums)

                layers_n = find_child(pnode, "layers")
                layers = [str(l) for l in layers_n[1:]] if layers_n else []

                # Remove existing net/uuid if any, then attach new net
                pnode = [x for x in pnode if not (isinstance(x, list) and x and x[0] in ("net", "uuid"))]
                net_name = None
                if pnum in pad_nets and pad_nets[pnum][0] > 0:
                    nid, nname = pad_nets[pnum]
                    net_name = nname
                    pnode.append([Atom("net"), nid, nname])
                pnode.append([Atom("uuid"), det_uuid(f"fp_pad:{ref}:{pnum}:{pad_idx}")])
                out.append(pnode)

                pad_infos.append(
                    PadInfo(
                        number=pnum,
                        pad_type=ptype,
                        shape=pshape,
                        wx=wx,
                        wy=wy,
                        sx=eff_sx,
                        sy=eff_sy,
                        drill=drill_d,
                        layers=layers,
                        net_name=net_name,
                    )
                )
                continue

            # Ensure UUIDs on graphic/zone elements; transform footprint-embedded zone polygons to board coords
            cnode = copy.deepcopy(item)
            if isinstance(cnode, list) and cnode and cnode[0] == "zone":
                for poly in find_children(cnode, "polygon"):
                    for pts in find_children(poly, "pts"):
                        for pt in find_children(pts, "xy"):
                            lx, ly = float(pt[1]), float(pt[2])
                            pt[1] = round(x + (lx * ca + ly * sa), 4)
                            pt[2] = round(y + (-lx * sa + ly * ca), 4)
                if find_child(cnode, "uuid") is None:
                    cnode.append([Atom("uuid"), det_uuid(f"fp_g:{ref}:{len(out)}")])
            elif isinstance(cnode, list) and cnode and cnode[0] in (
                "fp_line",
                "fp_rect",
                "fp_circle",
                "fp_arc",
                "fp_poly",
                "fp_text",
            ):
                if find_child(cnode, "uuid") is None:
                    cnode.append([Atom("uuid"), det_uuid(f"fp_g:{ref}:{len(out)}")])
            out.append(cnode)

        # Add LCSC property if provided
        if lcsc_part:
            out.append(
                [
                    Atom("property"),
                    "LCSC",
                    lcsc_part,
                    [Atom("at"), 0, 0, 0],
                    [Atom("layer"), "F.Fab"],
                    [Atom("hide"), Atom("yes")],
                    [Atom("uuid"), det_uuid(f"fp_prop:{ref}:LCSC")],
                    [Atom("effects"), [Atom("font"), [Atom("size"), 1, 1], [Atom("thickness"), 0.15]]],
                ]
            )

        out.append([Atom("path"), f"/{sch_root_uuid}/{sch_sym_uuid}"])
        out.append([Atom("sheetname"), "/"])
        out.append([Atom("sheetfile"), sheet_file])
        out.append([Atom("embedded_fonts"), Atom("no")])
        return out, pad_infos
