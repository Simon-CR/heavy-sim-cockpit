"""KiCad 10 PCB (.kicad_pcb) builder and 2-layer DRC-aware A* router."""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kicad_sexpr import Atom, FootprintLoader, PadInfo, det_uuid, format_sexpr


@dataclass
class KeepoutRect:
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    layers: tuple[str, ...] = ("F.Cu", "B.Cu")
    no_copper: bool = True
    no_tracks: bool = True
    no_vias: bool = True


@dataclass
class TrackSeg:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str
    net_id: int
    net_name: str


@dataclass
class ViaItem:
    x: float
    y: float
    size: float
    drill: float
    net_id: int
    net_name: str


def _dist_point_to_seg_sq(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 <= 1e-12:
        return (px - x1) ** 2 + (py - y1) ** 2
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return (px - proj_x) ** 2 + (py - proj_y) ** 2


def _segs_distance(
    ax1: float, ay1: float, ax2: float, ay2: float,
    bx1: float, by1: float, bx2: float, by2: float,
) -> float:
    """Minimum Euclidean distance between two 2D segments."""
    # Check intersection first
    def ccw(px, py, qx, qy, rx, ry):
        return (ry - py) * (qx - px) > (qy - py) * (rx - px)

    # Bounding box quick reject
    if max(ax1, ax2) + 2.0 < min(bx1, bx2) or max(bx1, bx2) + 2.0 < min(ax1, ax2):
        pass
    # Collinear/crossing check via parametric intersection
    da_x, da_y = ax2 - ax1, ay2 - ay1
    db_x, db_y = bx2 - bx1, by2 - by1
    denom = da_x * db_y - da_y * db_x
    if abs(denom) > 1e-12:
        t = ((bx1 - ax1) * db_y - (by1 - ay1) * db_x) / denom
        u = ((bx1 - ax1) * da_y - (by1 - ay1) * da_x) / denom
        if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
            return 0.0

    d2 = min(
        _dist_point_to_seg_sq(ax1, ay1, bx1, by1, bx2, by2),
        _dist_point_to_seg_sq(ax2, ay2, bx1, by1, bx2, by2),
        _dist_point_to_seg_sq(bx1, by1, ax1, ay1, ax2, ay2),
        _dist_point_to_seg_sq(bx2, by2, ax1, ay1, ax2, ay2),
    )
    return math.sqrt(max(0.0, d2))


def _dist_seg_to_box(
    x1: float, y1: float, x2: float, y2: float,
    cx: float, cy: float, half_w: float, half_h: float,
) -> float:
    """Approximate/conservative distance from segment to axis-aligned box."""
    # Sample closest point on segment to box center, and endpoints/corners
    best = float("inf")
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.15) + 1)
    for i in range(steps + 1):
        t = i / steps
        px = x1 + t * (x2 - x1)
        py = y1 + t * (y2 - y1)
        dx = max(0.0, abs(px - cx) - half_w)
        dy = max(0.0, abs(py - cy) - half_h)
        d = math.hypot(dx, dy)
        if d < best:
            best = d
            if best == 0.0:
                return 0.0
    return best


class PCBBuilder:
    """Builds and routes a 2-layer KiCad 10 .kicad_pcb."""

    def __init__(
        self,
        board_name: str,
        width_mm: float,
        height_mm: float,
        fp_loader: FootprintLoader,
        sch_root_uuid: str,
        grid_step: float = 0.25,
        clearance: float = 0.20,
    ) -> None:
        self.board_name = board_name
        self.width = width_mm
        self.height = height_mm
        self.fp_loader = fp_loader
        self.sch_root_uuid = sch_root_uuid
        self.grid_step = grid_step
        self.clearance = clearance

        self.nets: dict[str, int] = {"": 0}
        self.footprints: list[list[Any]] = []
        self.pads: list[PadInfo] = []
        self.tracks: list[TrackSeg] = []
        self.vias: list[ViaItem] = []
        self.keepouts: list[KeepoutRect] = []
        self.graphics: list[list[Any]] = []
        self.zones: list[list[Any]] = []
        self._bucket_size = 2.5
        self._pad_buckets: dict[tuple[int, int], list[PadInfo]] = {}
        self._track_buckets: dict[tuple[int, int], list[TrackSeg]] = {}
        self._via_buckets: dict[tuple[int, int], list[ViaItem]] = {}
        self.pad_anchors: dict[int, tuple[float, float, list[str]]] = {}

    def _cells_for_aabb(self, xmin: float, ymin: float, xmax: float, ymax: float, pad: float = 0.6) -> list[tuple[int, int]]:
        bs = self._bucket_size
        ix0 = int(math.floor((xmin - pad) / bs))
        ix1 = int(math.floor((xmax + pad) / bs))
        iy0 = int(math.floor((ymin - pad) / bs))
        iy1 = int(math.floor((ymax + pad) / bs))
        return [(ix, iy) for ix in range(ix0, ix1 + 1) for iy in range(iy0, iy1 + 1)]

    def _index_pad(self, p: PadInfo) -> None:
        hw = max(p.sx, p.drill) / 2.0
        hh = max(p.sy, p.drill) / 2.0
        for cell in self._cells_for_aabb(p.wx - hw, p.wy - hh, p.wx + hw, p.wy + hh):
            self._pad_buckets.setdefault(cell, []).append(p)

    def _index_track(self, t: TrackSeg) -> None:
        pad = t.width / 2.0 + 0.5
        for cell in self._cells_for_aabb(min(t.x1, t.x2), min(t.y1, t.y2), max(t.x1, t.x2), max(t.y1, t.y2), pad=pad):
            self._track_buckets.setdefault(cell, []).append(t)

    def _index_via(self, v: ViaItem) -> None:
        r = v.size / 2.0 + 0.5
        for cell in self._cells_for_aabb(v.x - r, v.y - r, v.x + r, v.y + r):
            self._via_buckets.setdefault(cell, []).append(v)

    def net_id(self, name: str | None) -> int:
        if not name:
            return 0
        if name not in self.nets:
            self.nets[name] = len(self.nets)
        return self.nets[name]

    def add_footprint(
        self,
        fp_id: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        angle: float,
        pin_nets: dict[str, str | None],
        sch_sym_uuid: str,
        lcsc_part: str = "",
        hide_ref: bool = False,
        exclude_from_pos: bool = False,
        exclude_from_bom: bool = False,
        nc_pin_names: dict[str, str] | None = None,
    ) -> list[PadInfo]:
        pad_nets: dict[str, tuple[int, str]] = {}
        for pnum, nname in pin_nets.items():
            if nname:
                pad_nets[pnum] = (self.net_id(nname), nname)
            elif nc_pin_names and pnum in nc_pin_names:
                pname = nc_pin_names[pnum] or f"Pad{pnum}"
                unc_net = f"unconnected-({ref}-{pname}-Pad{pnum})"
                pad_nets[pnum] = (self.net_id(unc_net), unc_net)
        fp_node, pad_infos = self.fp_loader.build_embedded_footprint(
            fp_id=fp_id,
            ref=ref,
            value=value,
            x=x,
            y=y,
            angle=angle,
            pad_nets=pad_nets,
            sch_root_uuid=self.sch_root_uuid,
            sch_sym_uuid=sch_sym_uuid,
            sheet_file=f"{self.board_name}.kicad_sch",
            lcsc_part=lcsc_part,
            hide_ref=hide_ref,
            exclude_from_pos=exclude_from_pos,
            exclude_from_bom=exclude_from_bom,
        )
        self.footprints.append(fp_node)
        self.pads.extend(pad_infos)
        for p in pad_infos:
            self._index_pad(p)
        return pad_infos

    def add_keepout(self, kr: KeepoutRect) -> None:
        self.keepouts.append(kr)
        self.zones.append(
            [
                Atom("zone"),
                [Atom("net"), 0],
                [Atom("net_name"), ""],
                [Atom("layers"), *kr.layers],
                [Atom("uuid"), det_uuid(f"ko:{self.board_name}:{len(self.zones)}")],
                [Atom("hatch"), Atom("edge"), 0.508],
                [Atom("connect_pads"), [Atom("clearance"), 0]],
                [Atom("min_thickness"), 0.254],
                [
                    Atom("keepout"),
                    [Atom("tracks"), Atom("not_allowed" if kr.no_tracks else "allowed")],
                    [Atom("vias"), Atom("not_allowed" if kr.no_vias else "allowed")],
                    [Atom("pads"), Atom("not_allowed")],
                    [Atom("copperpour"), Atom("not_allowed" if kr.no_copper else "allowed")],
                    [Atom("footprints"), Atom("allowed")],
                ],
                [
                    Atom("polygon"),
                    [
                        Atom("pts"),
                        [Atom("xy"), kr.x_min, kr.y_min],
                        [Atom("xy"), kr.x_max, kr.y_min],
                        [Atom("xy"), kr.x_max, kr.y_max],
                        [Atom("xy"), kr.x_min, kr.y_max],
                    ],
                ],
            ]
        )

    def add_silk_text(self, text: str, x: float, y: float, size: float = 1.0, layer: str = "F.SilkS", angle: float = 0.0) -> None:
        self.graphics.append(
            [
                Atom("gr_text"),
                text,
                [Atom("at"), round(x, 3), round(y, 3), angle],
                [Atom("layer"), layer],
                [Atom("uuid"), det_uuid(f"txt:{self.board_name}:{text}:{x}:{y}:{layer}")],
                [
                    Atom("effects"),
                    [Atom("font"), [Atom("size"), size, size], [Atom("thickness"), 0.15]],
                    *([[Atom("justify"), Atom("mirror")]] if layer.startswith("B.") else []),
                ],
            ]
        )

    def add_silk_circle(self, cx: float, cy: float, radius: float, layer: str = "F.SilkS", width: float = 0.15) -> None:
        self.graphics.append(
            [
                Atom("gr_circle"),
                [Atom("center"), round(cx, 3), round(cy, 3)],
                [Atom("end"), round(cx + radius, 3), round(cy, 3)],
                [Atom("stroke"), [Atom("width"), width], [Atom("type"), Atom("solid")]],
                [Atom("fill"), Atom("no")],
                [Atom("layer"), layer],
                [Atom("uuid"), det_uuid(f"circ:{self.board_name}:{cx}:{cy}:{radius}:{layer}")],
            ]
        )

    def add_gnd_zones(self, margin: float = 0.35) -> None:
        gnd_id = self.net_id("GND")
        hw = self.width / 2.0 - margin
        hh = self.height / 2.0 - margin
        for layer in ("F.Cu", "B.Cu"):
            self.zones.append(
                [
                    Atom("zone"),
                    [Atom("net"), gnd_id],
                    [Atom("net_name"), "GND"],
                    [Atom("layer"), layer],
                    [Atom("uuid"), det_uuid(f"gndzone:{self.board_name}:{layer}")],
                    [Atom("hatch"), Atom("edge"), 0.508],
                    [Atom("priority"), 0],
                    [Atom("connect_pads"), [Atom("clearance"), 0.20]],
                    [Atom("min_thickness"), 0.20],
                    [Atom("filled_areas_thickness"), Atom("no")],
                    [
                        Atom("fill"),
                        Atom("yes"),
                        [Atom("thermal_gap"), 0.20],
                        [Atom("thermal_bridge_width"), 0.25],
                        [Atom("island_removal_mode"), 0],
                    ],
                    [
                        Atom("polygon"),
                        [
                            Atom("pts"),
                            [Atom("xy"), round(-hw, 3), round(-hh, 3)],
                            [Atom("xy"), round(hw, 3), round(-hh, 3)],
                            [Atom("xy"), round(hw, 3), round(hh, 3)],
                            [Atom("xy"), round(-hw, 3), round(hh, 3)],
                        ],
                    ],
                ]
            )

    def _in_keepout(self, x: float, y: float, layer: str, pad_r: float = 0.2) -> bool:
        for ko in self.keepouts:
            if layer in ko.layers and ko.no_tracks:
                if (ko.x_min - pad_r) <= x <= (ko.x_max + pad_r) and (ko.y_min - pad_r) <= y <= (ko.y_max + pad_r):
                    return True
        return False

    def _seg_clear(
        self,
        x1: float, y1: float, x2: float, y2: float,
        width: float, layer: str, net_name: str,
        ignore_pad_overlap: bool = False,
    ) -> bool:
        hw_lim = self.width / 2.0 - 0.30 - width / 2.0
        hh_lim = self.height / 2.0 - 0.30 - width / 2.0
        if min(x1, x2) < -hw_lim or max(x1, x2) > hw_lim:
            return False
        if min(y1, y2) < -hh_lim or max(y1, y2) > hh_lim:
            return False

        # Keepout check
        for ko in self.keepouts:
            if layer in ko.layers and ko.no_tracks:
                cx = (ko.x_min + ko.x_max) / 2.0
                cy = (ko.y_min + ko.y_max) / 2.0
                if _dist_seg_to_box(x1, y1, x2, y2, cx, cy, (ko.x_max - ko.x_min) / 2.0, (ko.y_max - ko.y_min) / 2.0) < width / 2.0 + 0.15:
                    return False

        # Query spatial buckets for nearby obstacles
        cells = self._cells_for_aabb(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), pad=width / 2.0 + 0.8)
        seen_pads: set[int] = set()
        for cell in cells:
            for p in self._pad_buckets.get(cell, ()):
                pid = id(p)
                if pid in seen_pads:
                    continue
                seen_pads.add(pid)
                if p.pad_type == "np_thru_hole":
                    req = p.drill / 2.0 + width / 2.0 + 0.30
                    if math.sqrt(_dist_point_to_seg_sq(p.wx, p.wy, x1, y1, x2, y2)) < req:
                        return False
                    continue
                if p.net_name == net_name:
                    continue
                on_layer = (layer in p.layers) or ("*.Cu" in p.layers)
                if not on_layer:
                    if p.drill > 0:
                        req_h = p.drill / 2.0 + width / 2.0 + 0.30
                        if math.sqrt(_dist_point_to_seg_sq(p.wx, p.wy, x1, y1, x2, y2)) < req_h:
                            return False
                    continue
                req = width / 2.0 + self.clearance
                d = _dist_seg_to_box(x1, y1, x2, y2, p.wx, p.wy, p.sx / 2.0, p.sy / 2.0)
                if d < req:
                    return False

        seen_tracks: set[int] = set()
        for cell in cells:
            for t in self._track_buckets.get(cell, ()):
                if t.layer != layer or t.net_name == net_name:
                    continue
                tid = id(t)
                if tid in seen_tracks:
                    continue
                seen_tracks.add(tid)
                req = width / 2.0 + t.width / 2.0 + self.clearance
                if _segs_distance(x1, y1, x2, y2, t.x1, t.y1, t.x2, t.y2) < req:
                    return False

        seen_vias: set[int] = set()
        for cell in cells:
            for v in self._via_buckets.get(cell, ()):
                if v.net_name == net_name:
                    continue
                vid = id(v)
                if vid in seen_vias:
                    continue
                seen_vias.add(vid)
                req = width / 2.0 + v.size / 2.0 + self.clearance
                if math.sqrt(_dist_point_to_seg_sq(v.x, v.y, x1, y1, x2, y2)) < req:
                    return False

        return True

    def _via_clear(self, x: float, y: float, size: float, drill: float, net_name: str) -> bool:
        hw_lim = self.width / 2.0 - 0.35 - size / 2.0
        hh_lim = self.height / 2.0 - 0.35 - size / 2.0
        if abs(x) > hw_lim or abs(y) > hh_lim:
            return False
        for ko in self.keepouts:
            if ko.no_vias:
                if (ko.x_min - size / 2.0 - 0.15) <= x <= (ko.x_max + size / 2.0 + 0.15) and (ko.y_min - size / 2.0 - 0.15) <= y <= (ko.y_max + size / 2.0 + 0.15):
                    return False
        cells = self._cells_for_aabb(x, y, x, y, pad=size / 2.0 + 0.8)
        seen_pads: set[int] = set()
        for cell in cells:
            for p in self._pad_buckets.get(cell, ()):
                pid = id(p)
                if pid in seen_pads:
                    continue
                seen_pads.add(pid)
                if p.net_name == net_name and p.pad_type != "np_thru_hole":
                    if abs(x - p.wx) < (p.sx / 2.0 + size / 2.0 + 0.05) and abs(y - p.wy) < (p.sy / 2.0 + size / 2.0 + 0.05):
                        return False
                    continue
                if p.pad_type == "np_thru_hole":
                    if math.hypot(x - p.wx, y - p.wy) < (p.drill / 2.0 + drill / 2.0 + 0.30):
                        return False
                    continue
                dx = max(0.0, abs(x - p.wx) - p.sx / 2.0)
                dy = max(0.0, abs(y - p.wy) - p.sy / 2.0)
                if math.hypot(dx, dy) < (size / 2.0 + self.clearance):
                    return False
                if p.drill > 0 and math.hypot(x - p.wx, y - p.wy) < (p.drill / 2.0 + drill / 2.0 + 0.30):
                    return False
        seen_tracks: set[int] = set()
        for cell in cells:
            for t in self._track_buckets.get(cell, ()):
                if t.net_name == net_name:
                    continue
                tid = id(t)
                if tid in seen_tracks:
                    continue
                seen_tracks.add(tid)
                if math.sqrt(_dist_point_to_seg_sq(x, y, t.x1, t.y1, t.x2, t.y2)) < (size / 2.0 + t.width / 2.0 + self.clearance):
                    return False
        seen_vias: set[int] = set()
        for cell in cells:
            for v in self._via_buckets.get(cell, ()):
                vid = id(v)
                if vid in seen_vias:
                    continue
                seen_vias.add(vid)
                if v.net_name == net_name:
                    # Avoid co-located or too-close same-net vias (min hole-to-hole 0.25 + drill)
                    if math.hypot(x - v.x, y - v.y) < max(size + self.clearance, drill + 0.35):
                        return False
                    continue
                if math.hypot(x - v.x, y - v.y) < (size / 2.0 + v.size / 2.0 + self.clearance):
                    return False
                if math.hypot(x - v.x, y - v.y) < (drill / 2.0 + v.drill / 2.0 + 0.30):
                    return False
        return True

    def add_track(self, x1: float, y1: float, x2: float, y2: float, width: float, layer: str, net_name: str) -> None:
        if math.hypot(x2 - x1, y2 - y1) < 1e-4:
            return
        seg = TrackSeg(round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4), width, layer, self.net_id(net_name), net_name)
        self.tracks.append(seg)
        self._index_track(seg)

    def add_via(self, x: float, y: float, net_name: str, size: float = 0.6, drill: float = 0.3) -> None:
        rx, ry = round(x, 4), round(y, 4)
        for v in self.vias:
            if v.net_name == net_name and math.hypot(v.x - rx, v.y - ry) < 0.05:
                return
        via = ViaItem(rx, ry, size, drill, self.net_id(net_name), net_name)
        self.vias.append(via)
        self._index_via(via)

    def _snap(self, v: float) -> int:
        return int(round(v / self.grid_step))

    def _unsnap(self, g: int) -> float:
        return round(g * self.grid_step, 4)

    def route_pair_astar(
        self,
        sx: float, sy: float, s_layers: list[str],
        tx: float, ty: float, t_layers: list[str],
        net_name: str,
        width: float = 0.22,
        via_size: float = 0.60,
        via_drill: float = 0.30,
        max_expansions: int = 80000,
    ) -> bool:
        """Route a point-to-point connection using 2-layer A* with pad escape."""
        if math.hypot(tx - sx, ty - sy) < 0.05 and set(s_layers) & set(t_layers):
            return True

        # Try direct 1-segment or L-route first on shared layer
        for lay in ("F.Cu", "B.Cu"):
            if lay in s_layers and lay in t_layers:
                if self._seg_clear(sx, sy, tx, ty, width, lay, net_name):
                    self.add_track(sx, sy, tx, ty, width, lay, net_name)
                    return True
                for mx, my in ((tx, sy), (sx, ty)):
                    if self._seg_clear(sx, sy, mx, my, width, lay, net_name) and self._seg_clear(mx, my, tx, ty, width, lay, net_name):
                        self.add_track(sx, sy, mx, my, width, lay, net_name)
                        self.add_track(mx, my, tx, ty, width, lay, net_name)
                        return True

        # Grid A* between snapped neighborhoods
        gs = self.grid_step
        gx_min = self._snap(-self.width / 2.0 + 0.5)
        gx_max = self._snap(self.width / 2.0 - 0.5)
        gy_min = self._snap(-self.height / 2.0 + 0.5)
        gy_max = self._snap(self.height / 2.0 - 0.5)

        def candidate_snaps(px: float, py: float, layers: list[str]) -> list[tuple[int, int, int]]:
            cx, cy = self._snap(px), self._snap(py)
            cands: list[tuple[float, int, int, int]] = []
            for dx in range(-8, 9):
                for dy in range(-8, 9):
                    gx, gy = cx + dx, cy + dy
                    if not (gx_min <= gx <= gx_max and gy_min <= gy <= gy_max):
                        continue
                    wx, wy = self._unsnap(gx), self._unsnap(gy)
                    for li, lay in enumerate(("F.Cu", "B.Cu")):
                        if lay not in layers:
                            continue
                        if self._seg_clear(px, py, wx, wy, width, lay, net_name):
                            cands.append((math.hypot(wx - px, wy - py), gx, gy, li))
            cands.sort(key=lambda z: z[0])
            return [(gx, gy, li) for _, gx, gy, li in cands[:16]]

        starts = candidate_snaps(sx, sy, s_layers)
        goals = candidate_snaps(tx, ty, t_layers)
        if not starts or not goals:
            return False

        goal_set = set(goals)
        goal_x, goal_y = self._snap(tx), self._snap(ty)

        # 8-neighbor moves (4 orthogonal + 4 diagonal 45 deg)
        dirs = [
            (1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414),
        ]
        layer_names = ("F.Cu", "B.Cu")
        pq: list[tuple[float, float, int, int, int, int]] = []  # (f, g, gx, gy, l, dir_idx)
        dist: dict[tuple[int, int, int], float] = {}
        parent: dict[tuple[int, int, int], tuple[int, int, int] | None] = {}
        start_map: dict[tuple[int, int, int], tuple[float, float]] = {}

        for gx, gy, li in starts:
            wx, wy = self._unsnap(gx), self._unsnap(gy)
            g0 = math.hypot(wx - sx, wy - sy) / gs + (0.2 if li == 1 else 0.0)
            h0 = math.hypot(gx - goal_x, gy - goal_y)
            st = (gx, gy, li)
            dist[st] = g0
            parent[st] = None
            start_map[st] = (sx, sy)
            heapq.heappush(pq, (g0 + h0 * 1.15, g0, gx, gy, li, -1))

        # Cache segment checks locally per expansion
        via_ok_cache: dict[tuple[int, int], bool] = {}
        expansions = 0
        reached: tuple[int, int, int] | None = None

        while pq and expansions < max_expansions:
            _, g, gx, gy, li, prev_d = heapq.heappop(pq)
            st = (gx, gy, li)
            if g > dist.get(st, float("inf")) + 1e-6:
                continue
            if st in goal_set:
                reached = st
                break
            expansions += 1
            x1, y1 = self._unsnap(gx), self._unsnap(gy)
            lay = layer_names[li]

            for di, (dx, dy, cost) in enumerate(dirs):
                nx, ny = gx + dx, gy + dy
                if not (gx_min <= nx <= gx_max and gy_min <= ny <= gy_max):
                    continue
                x2, y2 = self._unsnap(nx), self._unsnap(ny)
                if not self._seg_clear(x1, y1, x2, y2, width, lay, net_name):
                    continue
                turn_pen = 0.15 if (prev_d >= 0 and prev_d != di) else 0.0
                ng = g + cost + turn_pen
                nst = (nx, ny, li)
                if ng < dist.get(nst, float("inf")):
                    dist[nst] = ng
                    parent[nst] = st
                    h = math.hypot(nx - goal_x, ny - goal_y)
                    heapq.heappush(pq, (ng + h * 1.15, ng, nx, ny, li, di))

            # Layer transition via
            nli = 1 - li
            nst = (gx, gy, nli)
            vkey = (gx, gy)
            if vkey not in via_ok_cache:
                via_ok_cache[vkey] = self._via_clear(x1, y1, via_size, via_drill, net_name)
            if via_ok_cache[vkey]:
                ng = g + 4.5  # prefer staying on same layer unless needed
                if ng < dist.get(nst, float("inf")):
                    dist[nst] = ng
                    parent[nst] = st
                    h = math.hypot(gx - goal_x, gy - goal_y)
                    heapq.heappush(pq, (ng + h * 1.15, ng, gx, gy, nli, -1))

        if reached is None:
            return False

        # Reconstruct path
        chain: list[tuple[int, int, int]] = []
        cur: tuple[int, int, int] | None = reached
        while cur is not None:
            chain.append(cur)
            cur = parent[cur]
        chain.reverse()

        # Connect start pad -> chain[0]
        gx0, gy0, l0 = chain[0]
        self.add_track(sx, sy, self._unsnap(gx0), self._unsnap(gy0), width, layer_names[l0], net_name)

        # Merge collinear segments and insert vias
        i = 0
        while i < len(chain) - 1:
            ax, ay, al = chain[i]
            bx, by, bl = chain[i + 1]
            if al != bl:
                self.add_via(self._unsnap(ax), self._unsnap(ay), net_name, size=via_size, drill=via_drill)
                i += 1
                continue
            dx, dy = bx - ax, by - ay
            j = i + 1
            while j + 1 < len(chain):
                cx, cy, cl = chain[j + 1]
                if cl == al and (cx - chain[j][0], cy - chain[j][1]) == (dx, dy):
                    j += 1
                else:
                    break
            ex, ey, _ = chain[j]
            self.add_track(self._unsnap(ax), self._unsnap(ay), self._unsnap(ex), self._unsnap(ey), width, layer_names[al], net_name)
            i = j

        # Connect chain[-1] -> target pad
        gxe, gye, le = chain[-1]
        self.add_track(self._unsnap(gxe), self._unsnap(gye), tx, ty, width, layer_names[le], net_name)
        return True

    def route_net_mst(
        self,
        net_name: str,
        width: float = 0.22,
        via_size: float = 0.60,
        via_drill: float = 0.30,
    ) -> list[str]:
        """Route all pads of a net via Minimum Spanning Tree + A*. Returns failed pairs."""
        net_pads = [p for p in self.pads if p.net_name == net_name]
        if len(net_pads) <= 1:
            return []

        def pad_layers(p: PadInfo) -> list[str]:
            if "*.Cu" in p.layers:
                return ["F.Cu", "B.Cu"]
            return [l for l in p.layers if l in ("F.Cu", "B.Cu")]

        def pad_point(p: PadInfo) -> tuple[float, float, list[str]]:
            if id(p) in self.pad_anchors:
                return self.pad_anchors[id(p)]
            return p.wx, p.wy, pad_layers(p)

        # Prim's MST over pads
        connected = [net_pads[0]]
        remaining = net_pads[1:]
        failures: list[str] = []

        while remaining:
            best_pair = None
            best_d = float("inf")
            for u in connected:
                ux, uy, _ = pad_point(u)
                for v in remaining:
                    vx, vy, _ = pad_point(v)
                    d = math.hypot(ux - vx, uy - vy)
                    if d < best_d:
                        best_d = d
                        best_pair = (u, v)
            u, v = best_pair
            ux, uy, ul = pad_point(u)
            vx, vy, vl = pad_point(v)
            ok = self.route_pair_astar(
                ux, uy, ul,
                vx, vy, vl,
                net_name=net_name,
                width=width,
                via_size=via_size,
                via_drill=via_drill,
            )
            if not ok:
                failures.append(f"{net_name}: ({u.wx:.2f},{u.wy:.2f})->({v.wx:.2f},{v.wy:.2f})")
            connected.append(v)
            remaining.remove(v)
        return failures

    def pre_place_gnd_vias(self, via_size: float = 0.55, via_drill: float = 0.30) -> None:
        """Before signal routing, stitch adjacent GND pads and drop GND vias where open space exists."""
        gnd_pads = [p for p in self.pads if p.net_name == "GND" and "*.Cu" not in p.layers]
        # Connect adjacent GND pads (< 1.6mm apart) on F.Cu so multi-pin GND clusters share vias cleanly
        for i, p1 in enumerate(gnd_pads):
            for p2 in gnd_pads[i + 1 :]:
                d = math.hypot(p1.wx - p2.wx, p1.wy - p2.wy)
                if 0.2 < d < 1.6 and self._seg_clear(p1.wx, p1.wy, p2.wx, p2.wy, 0.22, "F.Cu", "GND"):
                    self.add_track(p1.wx, p1.wy, p2.wx, p2.wy, 0.22, "F.Cu", "GND")

        for p in gnd_pads:
            # If another GND via is already very close and reachable, connect to it
            near_vias = [v for v in self.vias if v.net_name == "GND" and math.hypot(v.x - p.wx, v.y - p.wy) < 2.2]
            if near_vias:
                nv = min(near_vias, key=lambda v: math.hypot(v.x - p.wx, v.y - p.wy))
                if self._seg_clear(p.wx, p.wy, nv.x, nv.y, 0.20, "F.Cu", "GND"):
                    self.add_track(p.wx, p.wy, nv.x, nv.y, 0.20, "F.Cu", "GND")
                    continue
            placed = False
            for r in (1.5, 1.8, 2.1):
                if placed:
                    break
                for ang_deg in (90, 270, 0, 180):
                    rad = math.radians(ang_deg)
                    vx = round(p.wx + r * math.cos(rad), 3)
                    vy = round(p.wy + r * math.sin(rad), 3)
                    if self._via_clear(vx, vy, via_size, via_drill, "GND") and self._seg_clear(p.wx, p.wy, vx, vy, 0.20, "F.Cu", "GND"):
                        self.add_track(p.wx, p.wy, vx, vy, 0.20, "F.Cu", "GND")
                        self.add_via(vx, vy, "GND", size=via_size, drill=via_drill)
                        placed = True
                        break

    def add_gnd_vias_near_smd_pads(self, via_size: float = 0.55, via_drill: float = 0.30) -> None:
        """Ensure every F.Cu-only GND pad is connected to a GND via / B.Cu ground plane."""
        gnd_pads = [p for p in self.pads if p.net_name == "GND" and "*.Cu" not in p.layers]
        gnd_anchors: list[tuple[float, float, list[str]]] = [
            (p.wx, p.wy, ["F.Cu", "B.Cu"])
            for p in self.pads
            if p.net_name == "GND" and "*.Cu" in p.layers
        ] + [(v.x, v.y, ["F.Cu", "B.Cu"]) for v in self.vias if v.net_name == "GND"]

        # Skip pads that already have a GND track touching them
        unlinked: list[PadInfo] = []
        for p in gnd_pads:
            has_track = any(
                t.net_name == "GND" and t.layer == "F.Cu"
                and (math.hypot(t.x1 - p.wx, t.y1 - p.wy) < 0.1 or math.hypot(t.x2 - p.wx, t.y2 - p.wy) < 0.1)
                for t in self.tracks
            )
            if has_track:
                continue
            placed = False
            for r in (1.2, 1.5, 1.85, 2.25, 2.75, 3.3, 4.0):
                if placed:
                    break
                for ang_deg in (90, 270, 0, 180, 45, 135, 225, 315, 30, 60, 120, 150, 210, 240, 300, 330):
                    rad = math.radians(ang_deg)
                    vx = round(p.wx + r * math.cos(rad), 3)
                    vy = round(p.wy + r * math.sin(rad), 3)
                    if self._via_clear(vx, vy, via_size, via_drill, "GND") and self._seg_clear(p.wx, p.wy, vx, vy, 0.20, "F.Cu", "GND"):
                        self.add_track(p.wx, p.wy, vx, vy, 0.20, "F.Cu", "GND")
                        self.add_via(vx, vy, "GND", size=via_size, drill=via_drill)
                        gnd_anchors.append((vx, vy, ["F.Cu", "B.Cu"]))
                        placed = True
                        break
            if not placed:
                unlinked.append(p)

        # Fallback: route remaining GND pads via A* to nearest GND anchor
        for p in unlinked:
            if not gnd_anchors:
                continue
            gnd_anchors_sorted = sorted(gnd_anchors, key=lambda a: math.hypot(a[0] - p.wx, a[1] - p.wy))
            for ax, ay, alayers in gnd_anchors_sorted[:8]:
                if self.route_pair_astar(p.wx, p.wy, ["F.Cu"], ax, ay, alayers, "GND", width=0.20, via_size=via_size, via_drill=via_drill):
                    break

    def add_gnd_stitching_vias(self, count: int = 8, via_size: float = 0.55, via_drill: float = 0.30) -> None:
        """Place stitching vias in open areas to tie F.Cu and B.Cu GND planes together."""
        placed = 0
        step_x = max(2.5, (self.width - 4.0) / 10.0)
        step_y = max(2.5, (self.height - 4.0) / 8.0)
        y = -self.height / 2.0 + 2.0
        while y <= self.height / 2.0 - 2.0 and placed < count:
            x = -self.width / 2.0 + 2.0
            while x <= self.width / 2.0 - 2.0 and placed < count:
                if self._via_clear(round(x, 2), round(y, 2), via_size, via_drill, "GND"):
                    self.add_via(round(x, 2), round(y, 2), "GND", size=via_size, drill=via_drill)
                    placed += 1
                x += step_x
            y += step_y

    def write_pcb(self, out_path: Path) -> Path:
        hw, hh = self.width / 2.0, self.height / 2.0
        net_nodes = [[Atom("net"), nid, nname] for nname, nid in sorted(self.nets.items(), key=lambda kv: kv[1])]

        seg_nodes = [
            [
                Atom("segment"),
                [Atom("start"), s.x1, s.y1],
                [Atom("end"), s.x2, s.y2],
                [Atom("width"), s.width],
                [Atom("layer"), s.layer],
                [Atom("net"), s.net_id],
                [Atom("uuid"), det_uuid(f"seg:{self.board_name}:{idx}")],
            ]
            for idx, s in enumerate(self.tracks)
        ]

        via_nodes = [
            [
                Atom("via"),
                [Atom("at"), v.x, v.y],
                [Atom("size"), v.size],
                [Atom("drill"), v.drill],
                [Atom("layers"), "F.Cu", "B.Cu"],
                [Atom("net"), v.net_id],
                [Atom("uuid"), det_uuid(f"via:{self.board_name}:{idx}")],
            ]
            for idx, v in enumerate(self.vias)
        ]

        edge_rect = [
            Atom("gr_rect"),
            [Atom("start"), round(-hw, 4), round(-hh, 4)],
            [Atom("end"), round(hw, 4), round(hh, 4)],
            [Atom("stroke"), [Atom("width"), 0.1], [Atom("type"), Atom("solid")]],
            [Atom("fill"), Atom("no")],
            [Atom("layer"), "Edge.Cuts"],
            [Atom("uuid"), det_uuid(f"edge:{self.board_name}")],
        ]

        pcb_tree: list[Any] = [
            Atom("kicad_pcb"),
            [Atom("version"), 20241229],
            [Atom("generator"), "pcbnew"],
            [Atom("generator_version"), "10.0"],
            [Atom("general"), [Atom("thickness"), 1.6], [Atom("legacy_teardrops"), Atom("no")]],
            [Atom("paper"), "A4"],
            [
                Atom("layers"),
                [0, "F.Cu", Atom("signal")],
                [2, "B.Cu", Atom("signal")],
                [9, "F.Adhes", Atom("user"), "F.Adhesive"],
                [11, "B.Adhes", Atom("user"), "B.Adhesive"],
                [13, "F.Paste", Atom("user")],
                [15, "B.Paste", Atom("user")],
                [5, "F.SilkS", Atom("user"), "F.Silkscreen"],
                [7, "B.SilkS", Atom("user"), "B.Silkscreen"],
                [1, "F.Mask", Atom("user")],
                [3, "B.Mask", Atom("user")],
                [17, "Dwgs.User", Atom("user"), "User.Drawings"],
                [19, "Cmts.User", Atom("user"), "User.Comments"],
                [21, "Eco1.User", Atom("user"), "User.Eco1"],
                [23, "Eco2.User", Atom("user"), "User.Eco2"],
                [25, "Edge.Cuts", Atom("user")],
                [27, "Margin", Atom("user")],
                [31, "F.CrtYd", Atom("user"), "F.Courtyard"],
                [29, "B.CrtYd", Atom("user"), "B.Courtyard"],
                [35, "F.Fab", Atom("user")],
                [33, "B.Fab", Atom("user")],
            ],
            [
                Atom("setup"),
                [Atom("pad_to_mask_clearance"), 0],
                [Atom("allow_soldermask_bridges_in_footprints"), Atom("no")],
                [Atom("tenting"), Atom("front"), Atom("back")],
                [Atom("aux_axis_origin"), 0, 0],
                [Atom("grid_origin"), 0, 0],
                [
                    Atom("pcbplotparams"),
                    [Atom("layerselection"), Atom("0x00000000_00000000_55555555_5755f5ff")],
                    [Atom("plot_on_all_layers_selection"), Atom("0x00000000_00000000_00000000_00000000")],
                    [Atom("disableapertmacros"), Atom("no")],
                    [Atom("usegerberextensions"), Atom("no")],
                    [Atom("usegerberattributes"), Atom("yes")],
                    [Atom("usegerberadvancedattributes"), Atom("yes")],
                    [Atom("creategerberjobfile"), Atom("yes")],
                    [Atom("useauxorigin"), Atom("no")],
                    [Atom("subtractmaskfromsilk"), Atom("yes")],
                ],
            ],
            *net_nodes,
            *self.footprints,
            edge_rect,
            *self.graphics,
            *seg_nodes,
            *via_nodes,
            *self.zones,
            [Atom("embedded_fonts"), Atom("no")],
        ]
        out_path.write_text(format_sexpr(pcb_tree) + "\n", encoding="utf-8", newline="\n")
        return out_path
