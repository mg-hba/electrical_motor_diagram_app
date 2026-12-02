"""
================================================================================
File: core/connection/models.py
Purpose: Unified Port-Based Netlist data models (ConnectionNode, WireLine,
         ConnectionMode, ConflictInfo) + geometry utilities.
Version: 0.1.5
================================================================================
"""

from dataclasses import dataclass, field
from enum import Enum
from math import hypot
from typing import Dict, Optional, Tuple

from utils.constants import SPLIT_EPSILON


class ConnectionMode(Enum):
    SELECT = "select"
    DELETE = "delete"
    CROSSING = "crossing"
    PENCIL = "pencil"
    SELECT_BOX = "select_box"


ALL_PORTS = ("t", "b", "l", "r")
SOURCE_PORTS = ("b",)
OPPOSITE_PORT = {"t": "b", "b": "t", "l": "r", "r": "l"}


def points_equal(x1: float, y1: float, x2: float, y2: float, eps: float = SPLIT_EPSILON) -> bool:
    return abs(x1 - x2) < eps and abs(y1 - y2) < eps


def is_horizontal_coords(x1: float, y1: float, x2: float, y2: float, eps: float = SPLIT_EPSILON) -> bool:
    return abs(y1 - y2) < eps and abs(x2 - x1) >= eps


def is_vertical_coords(x1: float, y1: float, x2: float, y2: float, eps: float = SPLIT_EPSILON) -> bool:
    return abs(x1 - x2) < eps and abs(y2 - y1) >= eps


def point_to_segment_distance(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx = x2 - x1
    dy = y2 - y1
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq < 1e-12:
        return hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / seg_len_sq))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return hypot(px - proj_x, py - proj_y)


def point_on_segment_interior(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float, eps: float = SPLIT_EPSILON
) -> bool:
    if abs(y1 - y2) < eps:  # Horizontal
        if abs(py - y1) > eps:
            return False
        xmin, xmax = min(x1, x2), max(x1, x2)
        return (xmin + eps) < px < (xmax - eps)
    if abs(x1 - x2) < eps:  # Vertical
        if abs(px - x1) > eps:
            return False
        ymin, ymax = min(y1, y2), max(y1, y2)
        return (ymin + eps) < py < (ymax - eps)
    return False


def point_in_rect(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> bool:
    xmin, xmax = min(x1, x2), max(x1, x2)
    ymin, ymax = min(y1, y2), max(y1, y2)
    return xmin <= px <= xmax and ymin <= py <= ymax


def segment_contained_in_rect(
    lx1: float, ly1: float, lx2: float, ly2: float, rx1: float, ry1: float, rx2: float, ry2: float
) -> bool:
    return point_in_rect(lx1, ly1, rx1, ry1, rx2, ry2) and point_in_rect(lx2, ly2, rx1, ry1, rx2, ry2)


def segment_intersects_rect(
    lx1: float, ly1: float, lx2: float, ly2: float, rx1: float, ry1: float, rx2: float, ry2: float
) -> bool:
    if point_in_rect(lx1, ly1, rx1, ry1, rx2, ry2) or point_in_rect(lx2, ly2, rx1, ry1, rx2, ry2):
        return True
    xmin, xmax = min(rx1, rx2), max(rx1, rx2)
    ymin, ymax = min(ry1, ry2), max(ry1, ry2)
    lxmin, lxmax = min(lx1, lx2), max(lx1, lx2)
    lymin, lymax = min(ly1, ly2), max(ly1, ly2)
    if abs(ly1 - ly2) < SPLIT_EPSILON:
        return (ymin <= ly1 <= ymax) and (lxmax >= xmin and lxmin <= xmax)
    if abs(lx1 - lx2) < SPLIT_EPSILON:
        return (xmin <= lx1 <= xmax) and (lymax >= ymin and lymin <= ymax)
    return False


def ports_for_segment(x1: float, y1: float, x2: float, y2: float, eps: float = SPLIT_EPSILON) -> Tuple[str, str]:
    """Return (from_port, to_port) for an orthogonal segment from (x1,y1) -> (x2,y2)."""
    dx = x2 - x1
    dy = y2 - y1
    if abs(dx) >= abs(dy):
        return ("r", "l") if dx >= 0 else ("l", "r")
    return ("t", "b") if dy >= 0 else ("b", "t")


def extract_id_number(item_id: str) -> int:
    try:
        return int(str(item_id).split("_")[-1])
    except (ValueError, IndexError):
        return 0


class ConnectionNode:
    """
    Unified node in the connection netlist:
      - kind == 'source' (■): base terminal point emitted by winding diagram.
        Only bottom port 'b' can connect. Not movable, not deletable. ID: N_s_001...
      - kind == 'node' (□): user node / junction / corner / tee / tip.
        Has 4 ports ('t', 'b', 'l', 'r'), max 1 wire per port. ID: N_001...
    """

    def __init__(
        self,
        node_id: str,
        x: float,
        y: float,
        kind: str = "node",
        pole_index: int = 0,
        wire_type: str = "",
        label: str = "",
        ports: Optional[Dict[str, Optional[str]]] = None,
        phase_group: Optional[str] = None,
    ):
        self.node_id = str(node_id)
        self.kind = "source" if kind == "source" else "node"
        self.x = float(x)
        self.y = float(y)
        self.pole_index = int(pole_index)
        self.wire_type = str(wire_type or "")
        self.label = str(label or self.node_id)
        self.phase_group = phase_group if phase_group in ("R", "U") else None
        self.selected = False
        self.is_phase_start = False
        self.is_phase_end = False

        allowed = SOURCE_PORTS if self.kind == "source" else ALL_PORTS
        self.ports: Dict[str, Optional[str]] = {p: None for p in allowed}
        if isinstance(ports, dict):
            for p in allowed:
                val = ports.get(p)
                self.ports[p] = str(val) if val else None

    @property
    def wire_id(self) -> str:
        return self.node_id

    @property
    def junction_id(self) -> str:
        return self.node_id

    @property
    def allowed_ports(self) -> Tuple[str, ...]:
        return SOURCE_PORTS if self.kind == "source" else ALL_PORTS

    @property
    def is_deletable(self) -> bool:
        return self.kind == "node"

    @property
    def is_movable(self) -> bool:
        return self.kind == "node"

    def is_port_allowed(self, port: str) -> bool:
        return port in self.ports

    def is_port_free(self, port: str) -> bool:
        return port in self.ports and self.ports[port] is None

    def connected_line_ids(self):
        return [lid for lid in self.ports.values() if lid]

    def occupied_ports(self):
        return [p for p, lid in self.ports.items() if lid]

    def clear_ports(self):
        for p in self.ports:
            self.ports[p] = None

    def to_dict(self) -> dict:
        data = {
            "id": self.node_id,
            "kind": self.kind,
            "x": round(self.x, 4),
            "y": round(self.y, 4),
            "ports": dict(self.ports),
            "phase_group": self.phase_group,
        }
        if self.kind == "source":
            data["pole"] = self.pole_index
            data["type"] = self.wire_type
            data["label"] = self.label
        return data

    @classmethod
    def from_dict(cls, d: dict) -> "ConnectionNode":
        if not isinstance(d, dict):
            raise ValueError("ConnectionNode data must be dict")
        node_id = str(d.get("id", "")).strip()
        if not node_id:
            raise ValueError("ConnectionNode missing id")
        kind = d.get("kind")
        if kind not in ("source", "node"):
            kind = "source" if node_id.startswith("N_s_") else "node"
        return cls(
            node_id=node_id,
            x=float(d.get("x", 0.0)),
            y=float(d.get("y", 0.0)),
            kind=kind,
            pole_index=int(d.get("pole", 0)),
            wire_type=str(d.get("type", "")),
            label=str(d.get("label", node_id)),
            ports=d.get("ports"),
            phase_group=d.get("phase_group"),
        )


class WireLine:
    """
    Port-addressed orthogonal wire connecting (from_node, from_port) -> (to_node, to_port).
    Address example: 'L_001=N_s_001b,N_001t'
    """

    def __init__(
        self,
        line_id: str,
        from_node: str,
        from_port: str,
        to_node: str,
        to_port: str,
        x1: float = 0.0,
        y1: float = 0.0,
        x2: float = 0.0,
        y2: float = 0.0,
        phase_group: Optional[str] = None,
    ):
        self.line_id = str(line_id)
        self.from_node = str(from_node)
        self.from_port = str(from_port)
        self.to_node = str(to_node)
        self.to_port = str(to_port)
        self.x1 = float(x1)
        self.y1 = float(y1)
        self.x2 = float(x2)
        self.y2 = float(y2)
        self.phase_group = phase_group if phase_group in ("R", "U") else None
        self.selected = False

    @property
    def address(self) -> str:
        return f"{self.line_id}={self.from_node}{self.from_port},{self.to_node}{self.to_port}"

    @property
    def is_horizontal(self) -> bool:
        return abs(self.y1 - self.y2) < SPLIT_EPSILON and abs(self.x2 - self.x1) >= SPLIT_EPSILON

    @property
    def is_vertical(self) -> bool:
        return abs(self.x1 - self.x2) < SPLIT_EPSILON and abs(self.y2 - self.y1) >= SPLIT_EPSILON

    @property
    def is_deletable(self) -> bool:
        return True

    def length(self) -> float:
        return hypot(self.x2 - self.x1, self.y2 - self.y1)

    def endpoints(self):
        return (self.x1, self.y1), (self.x2, self.y2)

    def other_node(self, node_id: str) -> Optional[str]:
        if self.from_node == node_id:
            return self.to_node
        if self.to_node == node_id:
            return self.from_node
        return None

    def to_dict(self) -> dict:
        return {
            "id": self.line_id,
            "from_node": self.from_node,
            "from_port": self.from_port,
            "to_node": self.to_node,
            "to_port": self.to_port,
            "address": self.address,
            "phase_group": self.phase_group,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "WireLine":
        if not isinstance(d, dict):
            raise ValueError("WireLine data must be dict")
        line_id = str(d.get("id", "")).strip()
        from_node = str(d.get("from_node", "")).strip()
        from_port = str(d.get("from_port", "")).strip()
        to_node = str(d.get("to_node", "")).strip()
        to_port = str(d.get("to_port", "")).strip()
        if not (line_id and from_node and from_port and to_node and to_port):
            raise ValueError(f"WireLine missing port addressing: {d}")
        return cls(
            line_id=line_id,
            from_node=from_node,
            from_port=from_port,
            to_node=to_node,
            to_port=to_port,
            phase_group=d.get("phase_group"),
        )


@dataclass
class ConflictInfo:
    """
    Describes an unresolved geometric/port conflict for Pull or Pencil:
      - kind == 'cross_line' -> 3-button dialog (Connect / Pass Over / Stop Before)
      - kind == 'cross_node' -> 2-button dialog (Connect / Delete)
    Nothing is committed to the graph until apply_conflict_resolution() runs.
    """

    kind: str
    hit_point: Tuple[float, float]
    start_node_id: str
    start_port: str
    target_end: Tuple[float, float]
    blocking_line_id: Optional[str] = None
    blocking_node_id: Optional[str] = None
    existing_line_id: Optional[str] = None
    end_node_id: Optional[str] = None
    split_end_line_id: Optional[str] = None
    action_source: str = "pull"
    extra: Dict[str, object] = field(default_factory=dict)