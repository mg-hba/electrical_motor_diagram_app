"""
================================================================================
File: core/connection/selection.py
Purpose: Selection state, HitTester, and box selection for unified ConnectionNode
         and port-addressed WireLine entities.
Version: 0.1.5
================================================================================
"""

from typing import Optional, Set, Tuple

from core.connection.graph import ConnectionGraph
from core.connection.models import (
    ConnectionNode,
    WireLine,
    point_in_rect,
    point_to_segment_distance,
    segment_contained_in_rect,
    segment_intersects_rect,
)
from utils.constants import (
    CONNECTION_TOUCH_TOLERANCE_BASE,
    CONNECTION_TOUCH_TOLERANCE_MAX,
    CONNECTION_TOUCH_TOLERANCE_MIN,
    POINT_PRIORITY_FACTOR,
)


def compute_tolerance(scale: float, cell_size_px: float = 10.0) -> float:
    if scale <= 0:
        scale = 1.0
    tol_px = max(
        CONNECTION_TOUCH_TOLERANCE_MIN,
        min(CONNECTION_TOUCH_TOLERANCE_MAX, CONNECTION_TOUCH_TOLERANCE_BASE),
    )
    world_per_px = 1.0 / max(cell_size_px * scale, 0.0001)
    return tol_px * world_per_px


class SelectionState:

    def __init__(self):
        self.node_ids: Set[str] = set()
        self.line_ids: Set[str] = set()
        self.pending_delete_ids: Set[str] = set()

    @property
    def wire_ids(self) -> Set[str]:
        return {nid for nid in self.node_ids if nid.startswith("N_s_")}

    @property
    def junction_ids(self) -> Set[str]:
        return {nid for nid in self.node_ids if not nid.startswith("N_s_")}

    def clear(self):
        self.node_ids.clear()
        self.line_ids.clear()

    def clear_all(self):
        self.clear()
        self.pending_delete_ids.clear()

    def has_any(self) -> bool:
        return bool(self.node_ids or self.line_ids)

    def add_node(self, nid: str):
        self.node_ids.add(nid)

    def add_line(self, lid: str):
        self.line_ids.add(lid)

    def toggle_node(self, nid: str) -> bool:
        if nid in self.node_ids:
            self.node_ids.discard(nid)
            return False
        self.node_ids.add(nid)
        return True

    def toggle_line(self, lid: str) -> bool:
        if lid in self.line_ids:
            self.line_ids.discard(lid)
            return False
        self.line_ids.add(lid)
        return True


class HitTester:

    def __init__(self, graph: ConnectionGraph):
        self.graph = graph

    def hit_node(self, wx: float, wy: float, tol_world: float) -> Optional[ConnectionNode]:
        best = None
        best_d = tol_world
        for n in self.graph.nodes:
            d = ((n.x - wx) ** 2 + (n.y - wy) ** 2) ** 0.5
            if d < best_d:
                best_d = d
                best = n
        return best

    def hit_line(self, wx: float, wy: float, tol_world: float) -> Optional[WireLine]:
        best = None
        best_d = tol_world
        for ln in self.graph.lines:
            d = point_to_segment_distance(wx, wy, ln.x1, ln.y1, ln.x2, ln.y2)
            if d < best_d:
                best_d = d
                best = ln
        return best

    def hit_any(self, wx: float, wy: float, tol_world: float) -> Optional[Tuple[str, object]]:
        best_kind = None
        best_obj = None
        best_score = None

        nd = self.hit_node(wx, wy, tol_world)
        if nd is not None:
            d = ((nd.x - wx) ** 2 + (nd.y - wy) ** 2) ** 0.5
            best_kind = "node"
            best_obj = nd
            best_score = d * POINT_PRIORITY_FACTOR

        ln = self.hit_line(wx, wy, tol_world)
        if ln is not None:
            d = point_to_segment_distance(wx, wy, ln.x1, ln.y1, ln.x2, ln.y2)
            if best_score is None or d < best_score:
                best_kind = "line"
                best_obj = ln
                best_score = d

        if best_kind is None:
            return None
        return (best_kind, best_obj)


def box_select(
    graph: ConnectionGraph, x1: float, y1: float, x2: float, y2: float, mode: str = "contain"
) -> Tuple[Set[str], Set[str]]:
    node_ids: Set[str] = set()
    for n in graph.nodes:
        if point_in_rect(n.x, n.y, x1, y1, x2, y2):
            node_ids.add(n.node_id)

    line_ids: Set[str] = set()
    for ln in graph.lines:
        if mode == "contain":
            if segment_contained_in_rect(ln.x1, ln.y1, ln.x2, ln.y2, x1, y1, x2, y2):
                line_ids.add(ln.line_id)
        else:
            if segment_intersects_rect(ln.x1, ln.y1, ln.x2, ln.y2, x1, y1, x2, y2):
                line_ids.add(ln.line_id)

    return node_ids, line_ids