"""
================================================================================
File: core/connection/graph.py
Purpose: Authoritative Port-Based Netlist Graph Engine managing nodes (■ / □),
         ports (t/b/l/r), port-addressed lines, net BFS traversal, R/U phase
         groups, short-circuit detection, splitting, and integrity cleanup.
Version: 0.1.5
================================================================================
"""

from collections import deque
from typing import Dict, Iterable, List, Optional, Set, Tuple

from core.connection.models import (
    ALL_PORTS,
    ConnectionNode,
    WireLine,
    extract_id_number,
    point_on_segment_interior,
    points_equal,
    ports_for_segment,
)
from utils.constants import ERROR_SHORT_CIRCUIT, SPLIT_EPSILON


class ConnectionGraph:
    """Single source of truth for nodes, ports, lines, and connected nets."""

    def __init__(
        self,
        nodes: Optional[List[ConnectionNode]] = None,
        lines: Optional[List[WireLine]] = None,
    ):
        self.nodes: List[ConnectionNode] = nodes if nodes is not None else []
        self.lines: List[WireLine] = lines if lines is not None else []
        self.node_map: Dict[str, ConnectionNode] = {}
        self.line_map: Dict[str, WireLine] = {}
        self._next_node_num = 1
        self._next_line_num = 1
        self.rebuild_index()

    def rebuild_index(self):
        self.node_map = {n.node_id: n for n in self.nodes}
        self.line_map = {ln.line_id: ln for ln in self.lines}

        max_node = 0
        for n in self.nodes:
            if n.kind == "node":
                max_node = max(max_node, extract_id_number(n.node_id))
            n.clear_ports()
        self._next_node_num = max(self._next_node_num, max_node + 1)

        max_line = 0
        valid_lines: List[WireLine] = []
        for ln in self.lines:
            fn = self.node_map.get(ln.from_node)
            tn = self.node_map.get(ln.to_node)
            if fn is None or tn is None:
                continue
            if not fn.is_port_allowed(ln.from_port) or not tn.is_port_allowed(ln.to_port):
                continue
            max_line = max(max_line, extract_id_number(ln.line_id))
            fn.ports[ln.from_port] = ln.line_id
            tn.ports[ln.to_port] = ln.line_id
            ln.x1, ln.y1 = fn.x, fn.y
            ln.x2, ln.y2 = tn.x, tn.y
            valid_lines.append(ln)

        if len(valid_lines) != len(self.lines):
            self.lines[:] = valid_lines
            self.line_map = {ln.line_id: ln for ln in self.lines}
        self._next_line_num = max(self._next_line_num, max_line + 1)

    def sync_line_coords(self):
        for ln in self.lines:
            fn = self.node_map.get(ln.from_node)
            tn = self.node_map.get(ln.to_node)
            if fn is not None:
                ln.x1, ln.y1 = fn.x, fn.y
            if tn is not None:
                ln.x2, ln.y2 = tn.x, tn.y

    def allocate_node_id(self) -> str:
        while True:
            cand = f"N_{self._next_node_num:03d}"
            self._next_node_num += 1
            if cand not in self.node_map:
                return cand

    def allocate_line_id(self) -> str:
        while True:
            cand = f"L_{self._next_line_num:03d}"
            self._next_line_num += 1
            if cand not in self.line_map:
                return cand

    def add_node(self, node: ConnectionNode) -> ConnectionNode:
        if node.node_id not in self.node_map:
            self.nodes.append(node)
            self.node_map[node.node_id] = node
            if node.kind == "node":
                self._next_node_num = max(self._next_node_num, extract_id_number(node.node_id) + 1)
        return node

    def create_node(self, x: float, y: float, phase_group: Optional[str] = None) -> ConnectionNode:
        existing = self.find_node_at(x, y)
        if existing is not None:
            return existing
        node = ConnectionNode(
            node_id=self.allocate_node_id(),
            x=round(float(x), 4),
            y=round(float(y), 4),
            kind="node",
            phase_group=phase_group,
        )
        return self.add_node(node)

    def connect(
        self,
        from_node: ConnectionNode,
        from_port: str,
        to_node: ConnectionNode,
        to_port: str,
        phase_group: Optional[str] = None,
        line_id: Optional[str] = None,
    ) -> Optional[WireLine]:
        if from_node.node_id == to_node.node_id:
            return None
        if not from_node.is_port_free(from_port) or not to_node.is_port_free(to_port):
            return None
        lid = line_id or self.allocate_line_id()
        line = WireLine(
            line_id=lid,
            from_node=from_node.node_id,
            from_port=from_port,
            to_node=to_node.node_id,
            to_port=to_port,
            x1=from_node.x,
            y1=from_node.y,
            x2=to_node.x,
            y2=to_node.y,
            phase_group=phase_group,
        )
        from_node.ports[from_port] = lid
        to_node.ports[to_port] = lid
        self.lines.append(line)
        self.line_map[lid] = line
        self._next_line_num = max(self._next_line_num, extract_id_number(lid) + 1)
        return line

    def remove_line(self, line_id: str):
        ln = self.line_map.pop(line_id, None)
        if ln is None:
            return
        fn = self.node_map.get(ln.from_node)
        tn = self.node_map.get(ln.to_node)
        if fn is not None and fn.ports.get(ln.from_port) == line_id:
            fn.ports[ln.from_port] = None
        if tn is not None and tn.ports.get(ln.to_port) == line_id:
            tn.ports[ln.to_port] = None
        if ln in self.lines:
            self.lines.remove(ln)

    def split_line_at(
        self, line: WireLine, x: float, y: float
    ) -> Optional[Tuple[ConnectionNode, WireLine, WireLine]]:
        """Split orthogonal line cleanly at interior point (x, y) via a node □."""
        fn = self.node_map.get(line.from_node)
        tn = self.node_map.get(line.to_node)
        if fn is None or tn is None:
            return None
        if not point_on_segment_interior(x, y, fn.x, fn.y, tn.x, tn.y):
            return None

        mid = self.create_node(x, y, phase_group=line.phase_group)
        if mid.kind == "source":
            return None

        p_in_from_fn, p_in_to_mid = ports_for_segment(fn.x, fn.y, mid.x, mid.y)
        p_out_from_mid, p_out_to_tn = ports_for_segment(mid.x, mid.y, tn.x, tn.y)

        if not mid.is_port_free(p_in_to_mid) or not mid.is_port_free(p_out_from_mid):
            return None

        saved_group = line.phase_group
        self.remove_line(line.line_id)
        l1 = self.connect(fn, p_in_from_fn, mid, p_in_to_mid, phase_group=saved_group)
        l2 = self.connect(mid, p_out_from_mid, tn, p_out_to_tn, phase_group=saved_group)
        if l1 is None or l2 is None:
            return None
        return mid, l1, l2

    def find_node_at(
        self, x: float, y: float, eps: float = SPLIT_EPSILON, exclude_ids: Optional[Set[str]] = None
    ) -> Optional[ConnectionNode]:
        for n in self.nodes:
            if exclude_ids and n.node_id in exclude_ids:
                continue
            if points_equal(n.x, n.y, x, y, eps):
                return n
        return None

    def find_source_nodes(self) -> List[ConnectionNode]:
        return [n for n in self.nodes if n.kind == "source"]

    def find_user_nodes(self) -> List[ConnectionNode]:
        return [n for n in self.nodes if n.kind == "node"]

    def lines_at_node(self, node: ConnectionNode) -> List[WireLine]:
        out: List[WireLine] = []
        for lid in node.connected_line_ids():
            ln = self.line_map.get(lid)
            if ln is not None:
                out.append(ln)
        return out

    def get_connected_net(
        self,
        seed_node_ids: Optional[Iterable[str]] = None,
        seed_line_ids: Optional[Iterable[str]] = None,
    ) -> Tuple[Set[str], Set[str]]:
        """BFS returning (all_node_ids, all_line_ids) reachable from seeds."""
        visited_nodes: Set[str] = set()
        visited_lines: Set[str] = set()
        q = deque()

        for nid in seed_node_ids or ():
            if nid in self.node_map and nid not in visited_nodes:
                visited_nodes.add(nid)
                q.append(nid)

        for lid in seed_line_ids or ():
            ln = self.line_map.get(lid)
            if ln is None:
                continue
            visited_lines.add(lid)
            for nid in (ln.from_node, ln.to_node):
                if nid in self.node_map and nid not in visited_nodes:
                    visited_nodes.add(nid)
                    q.append(nid)

        while q:
            nid = q.popleft()
            node = self.node_map.get(nid)
            if node is None:
                continue
            for lid in node.connected_line_ids():
                ln = self.line_map.get(lid)
                if ln is None:
                    continue
                visited_lines.add(lid)
                other_id = ln.other_node(nid)
                if other_id and other_id in self.node_map and other_id not in visited_nodes:
                    visited_nodes.add(other_id)
                    q.append(other_id)

        return visited_nodes, visited_lines

    def get_net_groups(self, net_nodes: Set[str], net_lines: Set[str]) -> Set[str]:
        groups: Set[str] = set()
        for nid in net_nodes:
            n = self.node_map.get(nid)
            if n is not None and n.phase_group:
                groups.add(n.phase_group)
        for lid in net_lines:
            ln = self.line_map.get(lid)
            if ln is not None and ln.phase_group:
                groups.add(ln.phase_group)
        return groups

    def has_short_circuit(self, net_nodes: Set[str], net_lines: Set[str]) -> bool:
        groups = self.get_net_groups(net_nodes, net_lines)
        return "R" in groups and "U" in groups

    def assign_group_to_net(
        self, seed_node_id: Optional[str], seed_line_id: Optional[str], group: str
    ) -> str:
        net_nodes, net_lines = self.get_connected_net(
            [seed_node_id] if seed_node_id else (),
            [seed_line_id] if seed_line_id else (),
        )
        if not net_nodes and not net_lines:
            return "INVALID"
        groups = self.get_net_groups(net_nodes, net_lines)
        other = "U" if group == "R" else "R"
        if other in groups:
            return "CONFLICT"
        for nid in net_nodes:
            n = self.node_map.get(nid)
            if n is not None:
                n.phase_group = group
        for lid in net_lines:
            ln = self.line_map.get(lid)
            if ln is not None:
                ln.phase_group = group
        return "OK"

    def clear_group_from_net(
        self,
        seed_node_ids: Iterable[str],
        seed_line_ids: Iterable[str],
        group: str,
        phase_endpoints: Optional[dict] = None,
    ) -> bool:
        net_nodes, net_lines = self.get_connected_net(seed_node_ids, seed_line_ids)
        changed = False
        for nid in net_nodes:
            n = self.node_map.get(nid)
            if n is not None and n.phase_group == group:
                n.phase_group = None
                if group == "R":
                    n.is_phase_start = False
                else:
                    n.is_phase_end = False
                changed = True
        for lid in net_lines:
            ln = self.line_map.get(lid)
            if ln is not None and ln.phase_group == group:
                ln.phase_group = None
                changed = True
        if phase_endpoints is not None and phase_endpoints.get(group) in net_nodes:
            phase_endpoints.pop(group, None)
        return changed

    def clear_entire_group(self, group: str, phase_endpoints: Optional[dict] = None):
        for n in self.nodes:
            if n.phase_group == group:
                n.phase_group = None
                if group == "R":
                    n.is_phase_start = False
                else:
                    n.is_phase_end = False
        for ln in self.lines:
            if ln.phase_group == group:
                ln.phase_group = None
        if phase_endpoints is not None:
            phase_endpoints.pop(group, None)

    def sync_net_group(self, seed_node_id: Optional[str] = None, seed_line_id: Optional[str] = None) -> str:
        net_nodes, net_lines = self.get_connected_net(
            [seed_node_id] if seed_node_id else (),
            [seed_line_id] if seed_line_id else (),
        )
        groups = self.get_net_groups(net_nodes, net_lines)
        if "R" in groups and "U" in groups:
            return "CONFLICT"
        target_group = next(iter(groups)) if groups else None
        if target_group is not None:
            for nid in net_nodes:
                n = self.node_map.get(nid)
                if n is not None:
                    n.phase_group = target_group
            for lid in net_lines:
                ln = self.line_map.get(lid)
                if ln is not None:
                    ln.phase_group = target_group
        return "OK"

    def cleanup_nodes(self, phase_endpoints: Optional[dict] = None):
        """
        1) Remove orphan user □ nodes (0 connected lines).
        2) Merge redundant straight-through 2-port □ nodes (only t+b or only l+r)
           that are not marked as phase_endpoints.
        3) Recompute node/line maps & coordinates cleanly.
        """
        self.rebuild_index()
        protected_ids = set((phase_endpoints or {}).values())

        changed = True
        while changed:
            changed = False
            for node in list(self.nodes):
                if node.kind != "node":
                    continue
                occ = node.occupied_ports()
                if len(occ) == 0:
                    self.nodes.remove(node)
                    self.node_map.pop(node.node_id, None)
                    changed = True
                    continue

                if node.node_id in protected_ids:
                    continue

                if set(occ) == {"t", "b"} or set(occ) == {"l", "r"}:
                    p1, p2 = ("t", "b") if set(occ) == {"t", "b"} else ("l", "r")
                    l1 = self.line_map.get(node.ports[p1])
                    l2 = self.line_map.get(node.ports[p2])
                    if l1 is None or l2 is None or l1.line_id == l2.line_id:
                        continue
                    end1_id = l1.other_node(node.node_id)
                    end2_id = l2.other_node(node.node_id)
                    if not end1_id or not end2_id or end1_id == end2_id:
                        continue
                    n1 = self.node_map.get(end1_id)
                    n2 = self.node_map.get(end2_id)
                    if n1 is None or n2 is None:
                        continue
                    p_n1 = l1.from_port if l1.from_node == n1.node_id else l1.to_port
                    p_n2 = l2.from_port if l2.from_node == n2.node_id else l2.to_port
                    merged_group = l1.phase_group or l2.phase_group
                    self.remove_line(l1.line_id)
                    self.remove_line(l2.line_id)
                    self.connect(n1, p_n1, n2, p_n2, phase_group=merged_group)
                    if node in self.nodes:
                        self.nodes.remove(node)
                        self.node_map.pop(node.node_id, None)
                    changed = True

        self.rebuild_index()

    def collinear_overlap_exists(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        exclude_line_ids: Optional[Set[str]] = None,
    ) -> bool:
        exclude = exclude_line_ids or set()
        if abs(y1 - y2) < SPLIT_EPSILON:
            nmin, nmax = min(x1, x2), max(x1, x2)
            for ln in self.lines:
                if ln.line_id in exclude or not ln.is_horizontal:
                    continue
                if abs(ln.y1 - y1) > SPLIT_EPSILON:
                    continue
                emin, emax = min(ln.x1, ln.x2), max(ln.x1, ln.x2)
                if nmin < emax - SPLIT_EPSILON and nmax > emin + SPLIT_EPSILON:
                    return True
        elif abs(x1 - x2) < SPLIT_EPSILON:
            nmin, nmax = min(y1, y2), max(y1, y2)
            for ln in self.lines:
                if ln.line_id in exclude or not ln.is_vertical:
                    continue
                if abs(ln.x1 - x1) > SPLIT_EPSILON:
                    continue
                emin, emax = min(ln.y1, ln.y2), max(ln.y1, ln.y2)
                if nmin < emax - SPLIT_EPSILON and nmax > emin + SPLIT_EPSILON:
                    return True
        return False

    def find_path_obstacles(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        exclude_node_ids: Optional[Set[str]] = None,
        exclude_line_ids: Optional[Set[str]] = None,
        allow_end_node_id: Optional[str] = None,
    ) -> List[Tuple[str, object, Tuple[float, float]]]:
        """
        Scan path (x1, y1) -> (x2, y2) in travel order and return obstacles:
          ('node', ConnectionNode, (nx, ny))
          ('line', WireLine, (ix, iy))
        Never treats start node (x1, y1) or lines attached to start node at (x1, y1)
        as obstacles.
        """
        ex_nodes = set(exclude_node_ids or ())
        ex_lines = set(exclude_line_ids or ())
        hits: List[Tuple[float, str, object, Tuple[float, float]]] = []

        is_v = abs(x1 - x2) < SPLIT_EPSILON and abs(y1 - y2) >= SPLIT_EPSILON
        is_h = abs(y1 - y2) < SPLIT_EPSILON and abs(x1 - x2) >= SPLIT_EPSILON
        if not (is_v or is_h):
            return []

        if is_v:
            going_down = y2 < y1
            ymin, ymax = min(y1, y2), max(y1, y2)
            for n in self.nodes:
                if n.node_id in ex_nodes or n.node_id == allow_end_node_id:
                    continue
                if abs(n.x - x1) < SPLIT_EPSILON:
                    # Exclude start coordinate y1 itself; include interior AND target endpoint y2
                    in_range = (
                        (ymin - SPLIT_EPSILON <= n.y < y1 - SPLIT_EPSILON)
                        if going_down
                        else (y1 + SPLIT_EPSILON < n.y <= ymax + SPLIT_EPSILON)
                    )
                    if in_range:
                        dist = abs(n.y - y1)
                        hits.append((dist, "node", n, (n.x, n.y)))

            for ln in self.lines:
                if ln.line_id in ex_lines or not ln.is_horizontal:
                    continue
                hx1, hx2 = min(ln.x1, ln.x2), max(ln.x1, ln.x2)
                if hx1 + SPLIT_EPSILON < x1 < hx2 - SPLIT_EPSILON:
                    hy = ln.y1
                    in_range = (
                        (ymin - SPLIT_EPSILON <= hy < y1 - SPLIT_EPSILON)
                        if going_down
                        else (y1 + SPLIT_EPSILON < hy <= ymax + SPLIT_EPSILON)
                    )
                    if in_range:
                        dist = abs(hy - y1)
                        hits.append((dist, "line", ln, (x1, hy)))

        elif is_h:
            going_right = x2 > x1
            xmin, xmax = min(x1, x2), max(x1, x2)
            for n in self.nodes:
                if n.node_id in ex_nodes or n.node_id == allow_end_node_id:
                    continue
                if abs(n.y - y1) < SPLIT_EPSILON:
                    in_range = (
                        (x1 + SPLIT_EPSILON < n.x <= xmax + SPLIT_EPSILON)
                        if going_right
                        else (xmin - SPLIT_EPSILON <= n.x < x1 - SPLIT_EPSILON)
                    )
                    if in_range:
                        dist = abs(n.x - x1)
                        hits.append((dist, "node", n, (n.x, n.y)))

            for ln in self.lines:
                if ln.line_id in ex_lines or not ln.is_vertical:
                    continue
                vy1, vy2 = min(ln.y1, ln.y2), max(ln.y1, ln.y2)
                if vy1 + SPLIT_EPSILON < y1 < vy2 - SPLIT_EPSILON:
                    vx = ln.x1
                    in_range = (
                        (x1 + SPLIT_EPSILON < vx <= xmax + SPLIT_EPSILON)
                        if going_right
                        else (xmin - SPLIT_EPSILON <= vx < x1 - SPLIT_EPSILON)
                    )
                    if in_range:
                        dist = abs(vx - x1)
                        hits.append((dist, "line", ln, (vx, y1)))

        hits.sort(key=lambda item: item[0])
        return [(kind, obj, pt) for (_d, kind, obj, pt) in hits]
