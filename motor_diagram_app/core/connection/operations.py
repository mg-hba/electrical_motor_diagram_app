"""
================================================================================
File: core/connection/operations.py
Purpose: Port-based connection operations (Pull, Pencil, Connect, Crossing,
         Move, Shrink, Conflict Resolution) built on ConnectionGraph.
Version: 0.1.5
================================================================================
"""

from typing import List, Optional, Set, Tuple

from core.connection.graph import ConnectionGraph
from core.connection.models import (
    ConflictInfo,
    ConnectionNode,
    WireLine,
    point_on_segment_interior,
    points_equal,
    ports_for_segment,
)
from utils.constants import (
    AUTO_SELECT_RADIUS,
    ERROR_DIAGONAL_NOT_ALLOWED,
    ERROR_NO_PARALLEL_PAIR,
    ERROR_OVERLAP,
    ERROR_PENCIL_FLOATING,
    ERROR_PORT_OCCUPIED,
    ERROR_SHORT_CIRCUIT,
    ERROR_SOURCE_PORT_ONLY,
    ERROR_WIRE_POINT_NOT_MOVABLE,
    PENCIL_SNAP_RADIUS,
    PULL_STEP_MAX,
    PULL_STEP_MIN,
    SPLIT_EPSILON,
)


class Operations:

    def __init__(self, graph: ConnectionGraph):
        self.graph = graph
        self._last_error: Optional[str] = None

    def get_last_error(self) -> Optional[str]:
        return self._last_error

    def clear_last_error(self):
        self._last_error = None

    # ------------------------------------------------------------------
    # Pull Down
    # ------------------------------------------------------------------
    def _resolve_pull_target(self, start_node: ConnectionNode) -> Tuple[ConnectionNode, str]:
        """
        Walk down any existing vertical 'b' chain from start_node to the tip node.
        Returns (tip_node, mode):
          - 'extend_tip': tip_node is a dangling user node with only port 't'
                          occupied -> move tip_node downward & stretch its 't' line.
          - 'branch_bottom': tip_node is a source ■ or L/T-corner □ with port 'b'
                             free -> create a new downward line from tip_node's 'b' port.
        """
        curr = start_node
        seen: Set[str] = {curr.node_id}
        while True:
            b_lid = curr.ports.get("b")
            if not b_lid:
                break
            ln = self.graph.line_map.get(b_lid)
            if ln is None:
                break
            nxt_id = ln.other_node(curr.node_id)
            if not nxt_id or nxt_id in seen:
                break
            nxt = self.graph.node_map.get(nxt_id)
            if nxt is None:
                break
            seen.add(nxt_id)
            curr = nxt

        if (
            curr.kind == "node"
            and set(curr.occupied_ports()) == {"t"}
            and not curr.is_phase_start
            and not curr.is_phase_end
        ):
            return curr, "extend_tip"
        return curr, "branch_bottom"

    def pull_selected(
        self,
        selected_node_ids: Set[str],
        selected_line_ids: Set[str],
        step: int = 1,
    ):
        self._last_error = None
        step = max(PULL_STEP_MIN, min(PULL_STEP_MAX, int(step)))

        targets = []
        seen_tip_ids: Set[str] = set()

        def _register_candidate(node: Optional[ConnectionNode]):
            if node is None:
                return
            tip, mode = self._resolve_pull_target(node)
            if tip.node_id in seen_tip_ids:
                return
            if not tip.is_port_free("b") and mode == "branch_bottom":
                return
            seen_tip_ids.add(tip.node_id)
            targets.append((tip, mode))

        for line in list(self.graph.lines):
            if line.line_id not in selected_line_ids:
                continue
            fn = self.graph.node_map.get(line.from_node)
            tn = self.graph.node_map.get(line.to_node)
            if fn is None or tn is None:
                continue
            if line.is_vertical:
                bottom_node = fn if fn.y <= tn.y else tn
                _register_candidate(bottom_node)
            elif line.is_horizontal:
                left_node = fn if fn.x <= tn.x else tn
                _register_candidate(left_node)

        for nid in list(selected_node_ids):
            node = self.graph.node_map.get(nid)
            _register_candidate(node)

        if not targets:
            return False

        made_change = False
        conflicts: List[ConflictInfo] = []

        for tip, mode in targets:
            sx, sy = tip.x, tip.y
            ty = round(sy - step, 4)
            existing_line = None
            top_anchor_id = tip.node_id

            if mode == "extend_tip":
                t_lid = tip.ports.get("t")
                existing_line = self.graph.line_map.get(t_lid) if t_lid else None
                if existing_line is not None:
                    top_anchor_id = existing_line.other_node(tip.node_id) or tip.node_id

            ex_lines = {existing_line.line_id} if existing_line else set()
            obstacles = self.graph.find_path_obstacles(
                sx,
                sy,
                sx,
                ty,
                exclude_node_ids={tip.node_id},
                exclude_line_ids=ex_lines,
            )

            if obstacles:
                obs_kind, obs_obj, hit_pt = obstacles[0]
                if obs_kind == "node":
                    if obs_obj.kind == "source":
                        self._last_error = ERROR_SOURCE_PORT_ONLY
                        continue
                    conflicts.append(
                        ConflictInfo(
                            kind="cross_node",
                            hit_point=hit_pt,
                            start_node_id=top_anchor_id,
                            start_port="b",
                            target_end=(sx, ty),
                            blocking_node_id=obs_obj.node_id,
                            existing_line_id=(existing_line.line_id if existing_line else None),
                            end_node_id=(tip.node_id if existing_line else None),
                            action_source="pull",
                        )
                    )
                else:
                    conflicts.append(
                        ConflictInfo(
                            kind="cross_line",
                            hit_point=hit_pt,
                            start_node_id=top_anchor_id,
                            start_port="b",
                            target_end=(sx, ty),
                            blocking_line_id=obs_obj.line_id,
                            existing_line_id=(existing_line.line_id if existing_line else None),
                            end_node_id=(tip.node_id if existing_line else None),
                            action_source="pull",
                        )
                    )
                continue

            if self.graph.collinear_overlap_exists(sx, sy, sx, ty, exclude_line_ids=ex_lines):
                self._last_error = ERROR_OVERLAP
                continue

            if mode == "extend_tip" and existing_line is not None:
                tip.y = ty
                self.graph.sync_line_coords()
                selected_line_ids.add(existing_line.line_id)
                existing_line.selected = True
                made_change = True
            else:
                new_tip = self.graph.create_node(sx, ty, phase_group=tip.phase_group)
                new_line = self.graph.connect(
                    tip, "b", new_tip, "t", phase_group=tip.phase_group
                )
                if new_line is None:
                    self._last_error = ERROR_PORT_OCCUPIED
                    continue
                self.graph.sync_net_group(seed_line_id=new_line.line_id)
                selected_line_ids.add(new_line.line_id)
                new_line.selected = True
                made_change = True

        self.graph.rebuild_index()
        if conflicts:
            return conflicts
        return made_change

    # ------------------------------------------------------------------
    # Pencil Draw
    # ------------------------------------------------------------------
    def _inspect_snap(self, x: float, y: float, radius: float = PENCIL_SNAP_RADIUS):
        best_node = None
        best_dist = radius
        for n in self.graph.nodes:
            d = ((n.x - x) ** 2 + (n.y - y) ** 2) ** 0.5
            if d <= best_dist:
                best_dist = d
                best_node = n
        if best_node is not None:
            return ("node", best_node, (best_node.x, best_node.y))

        best_line = None
        best_pt = None
        best_line_dist = radius
        for ln in self.graph.lines:
            if ln.is_horizontal:
                xmin, xmax = min(ln.x1, ln.x2), max(ln.x1, ln.x2)
                if xmin + SPLIT_EPSILON < x < xmax - SPLIT_EPSILON:
                    d = abs(y - ln.y1)
                    if d <= best_line_dist:
                        best_line_dist = d
                        best_line = ln
                        best_pt = (round(x, 4), round(ln.y1, 4))
            elif ln.is_vertical:
                ymin, ymax = min(ln.y1, ln.y2), max(ln.y1, ln.y2)
                if ymin + SPLIT_EPSILON < y < ymax - SPLIT_EPSILON:
                    d = abs(x - ln.x1)
                    if d <= best_line_dist:
                        best_line_dist = d
                        best_line = ln
                        best_pt = (round(ln.x1, 4), round(y, 4))

        if best_line is not None and best_pt is not None:
            return ("split_line", best_line, best_pt)

        return ("free", None, (float(x), float(y)))

    def draw_pencil_line(self, x1: float, y1: float, x2: float, y2: float):
        self._last_error = None
        rx1, ry1 = round(x1), round(y1)
        rx2, ry2 = round(x2), round(y2)
        if abs(rx2 - rx1) < SPLIT_EPSILON and abs(ry2 - ry1) < SPLIT_EPSILON:
            return None

        if abs(rx2 - rx1) >= abs(ry2 - ry1):
            ry2 = ry1
        else:
            rx2 = rx1

        k1, obj1, pt1 = self._inspect_snap(rx1, ry1)
        k2, obj2, pt2 = self._inspect_snap(rx2, ry2)

        if k1 == "free" and k2 == "free":
            self._last_error = ERROR_PENCIL_FLOATING
            return None

        ax1, ay1 = pt1
        ax2, ay2 = pt2

        # Orthogonal alignment keeping anchored endpoints intact
        if k1 != "free" and k2 == "free":
            if abs(ax2 - ax1) >= abs(ay2 - ay1):
                ay2 = ay1
            else:
                ax2 = ax1
        elif k2 != "free" and k1 == "free":
            if abs(ax2 - ax1) >= abs(ay2 - ay1):
                ay1 = ay2
            else:
                ax1 = ax2
        else:
            # Both ends snapped: verify orthogonal alignment
            if abs(ax1 - ax2) >= SPLIT_EPSILON and abs(ay1 - ay2) >= SPLIT_EPSILON:
                if abs(ax2 - ax1) >= abs(ay2 - ay1):
                    # Try projecting second end along Y of first, else re-inspect end 2 as free
                    ay2 = ay1
                    k2, obj2 = "free", None
                else:
                    ax2 = ax1
                    k2, obj2 = "free", None

        if points_equal(ax1, ay1, ax2, ay2):
            return None

        # Ensure start is an anchor if end2 is the only anchor (normalize optional, keep travel dir!)
        p_from, p_to = ports_for_segment(ax1, ay1, ax2, ay2)

        if k1 == "node":
            if not obj1.is_port_allowed(p_from):
                self._last_error = ERROR_SOURCE_PORT_ONLY
                return None
            if not obj1.is_port_free(p_from):
                self._last_error = ERROR_PORT_OCCUPIED
                return None

        if k2 == "node":
            if not obj2.is_port_allowed(p_to):
                self._last_error = ERROR_SOURCE_PORT_ONLY
                return None
            if not obj2.is_port_free(p_to):
                self._last_error = ERROR_PORT_OCCUPIED
                return None

        ex_lines: Set[str] = set()
        if k1 == "split_line" and obj1 is not None:
            ex_lines.add(obj1.line_id)
        if k1 == "free" and k2 == "split_line" and obj2 is not None:
            ex_lines.add(obj2.line_id)

        if self.graph.collinear_overlap_exists(ax1, ay1, ax2, ay2):
            self._last_error = ERROR_OVERLAP
            return None

        # Pre-check R+U short circuit
        groups: Set[str] = set()
        if k1 == "node" and obj1.phase_group:
            groups.add(obj1.phase_group)
        elif k1 == "split_line" and obj1.phase_group:
            groups.add(obj1.phase_group)
        if k2 == "node" and obj2.phase_group:
            groups.add(obj2.phase_group)
        elif k2 == "split_line" and obj2.phase_group:
            groups.add(obj2.phase_group)
        if "R" in groups and "U" in groups:
            self._last_error = ERROR_SHORT_CIRCUIT
            return None

        # Scan interior/target obstacles before mutating graph
        ex_nodes = {obj1.node_id} if k1 == "node" else set()
        allow_end = obj2.node_id if k2 == "node" else None
        obstacles = self.graph.find_path_obstacles(
            ax1,
            ay1,
            ax2,
            ay2,
            exclude_node_ids=ex_nodes,
            exclude_line_ids=ex_lines,
            allow_end_node_id=allow_end,
        )

        if obstacles:
            obs_kind, obs_obj, hit_pt = obstacles[0]
            if obs_kind == "node" and obs_obj.kind == "source":
                self._last_error = ERROR_SOURCE_PORT_ONLY
                return None

            extra = {
                "start_kind": k1,
                "start_pt": (ax1, ay1),
                "split_start_line_id": obj1.line_id if k1 == "split_line" else None,
                "end_kind": k2,
                "split_end_line_id": obj2.line_id if k2 == "split_line" else None,
            }
            if obs_kind == "node":
                return [
                    ConflictInfo(
                        kind="cross_node",
                        hit_point=hit_pt,
                        start_node_id=obj1.node_id if k1 == "node" else "",
                        start_port=p_from,
                        target_end=(ax2, ay2),
                        blocking_node_id=obs_obj.node_id,
                        action_source="pencil",
                        extra=extra,
                    )
                ]
            return [
                ConflictInfo(
                    kind="cross_line",
                    hit_point=hit_pt,
                    start_node_id=obj1.node_id if k1 == "node" else "",
                    start_port=p_from,
                    target_end=(ax2, ay2),
                    blocking_line_id=obs_obj.line_id,
                    action_source="pencil",
                    extra=extra,
                )
            ]

        # Commit cleanly
        if k1 == "node":
            n1 = obj1
        elif k1 == "split_line":
            res = self.graph.split_line_at(obj1, ax1, ay1)
            if res is None:
                self._last_error = ERROR_OVERLAP
                return None
            n1 = res[0]
        else:
            n1 = self.graph.create_node(ax1, ay1)

        if k2 == "node":
            n2 = obj2
        elif k2 == "split_line":
            target_l2 = self._resolve_line_at_point(obj2.line_id, ax2, ay2)
            if target_l2 is None:
                n2 = self.graph.create_node(ax2, ay2)
            else:
                res2 = self.graph.split_line_at(target_l2, ax2, ay2)
                if res2 is None:
                    self._last_error = ERROR_OVERLAP
                    return None
                n2 = res2[0]
        else:
            n2 = self.graph.create_node(ax2, ay2)

        fp, tp = ports_for_segment(n1.x, n1.y, n2.x, n2.y)
        new_line = self.graph.connect(n1, fp, n2, tp)
        if new_line is None:
            self._last_error = ERROR_PORT_OCCUPIED
            self.graph.cleanup_nodes()
            return None

        self.graph.sync_net_group(seed_line_id=new_line.line_id)
        self.graph.rebuild_index()
        return new_line

    # ------------------------------------------------------------------
    # Conflict Resolution
    # ------------------------------------------------------------------
    def _resolve_line_at_point(
        self, line_id: Optional[str], px: float, py: float
    ) -> Optional[WireLine]:
        if line_id and line_id in self.graph.line_map:
            return self.graph.line_map[line_id]
        for ln in self.graph.lines:
            if point_on_segment_interior(px, py, ln.x1, ln.y1, ln.x2, ln.y2):
                return ln
        return None

    def _materialise_start_node(self, conflict: ConflictInfo) -> Optional[ConnectionNode]:
        if conflict.start_node_id and conflict.start_node_id in self.graph.node_map:
            return self.graph.node_map[conflict.start_node_id]
        split_lid = conflict.extra.get("split_start_line_id")
        start_pt = conflict.extra.get("start_pt")
        if split_lid and start_pt:
            ln = self._resolve_line_at_point(split_lid, start_pt[0], start_pt[1])
            if ln is not None:
                res = self.graph.split_line_at(ln, start_pt[0], start_pt[1])
                if res is not None:
                    return res[0]
        if start_pt:
            return self.graph.create_node(start_pt[0], start_pt[1])
        return None

    def _detach_existing_pull_line(self, conflict: ConflictInfo):
        if conflict.existing_line_id and conflict.existing_line_id in self.graph.line_map:
            self.graph.remove_line(conflict.existing_line_id)
        if conflict.end_node_id and conflict.end_node_id in self.graph.node_map:
            en = self.graph.node_map[conflict.end_node_id]
            if en.kind == "node" and len(en.occupied_ports()) == 0:
                if en in self.graph.nodes:
                    self.graph.nodes.remove(en)
                self.graph.node_map.pop(en.node_id, None)

    def _would_short_circuit(self, n1: ConnectionNode, target_group: Optional[str], target_node: Optional[ConnectionNode] = None) -> bool:
        _, _ = n1, target_group
        groups: Set[str] = set()
        if n1.phase_group:
            groups.add(n1.phase_group)
        if target_group:
            groups.add(target_group)
        if target_node is not None and target_node.phase_group:
            groups.add(target_node.phase_group)
        return "R" in groups and "U" in groups

    def apply_conflict_resolution(
        self,
        conflict: ConflictInfo,
        action: str,
        phase_endpoints: Optional[dict] = None,
    ) -> bool:
        self._last_error = None
        if conflict is None:
            return False

        if conflict.kind == "cross_node":
            if action == "delete":
                return True
            if action != "connect":
                return False

            block_node = self.graph.node_map.get(conflict.blocking_node_id or "")
            if block_node is None:
                return False
            start_node = self._materialise_start_node(conflict)
            if start_node is None:
                return False

            if self._would_short_circuit(start_node, block_node.phase_group, block_node):
                self._last_error = ERROR_SHORT_CIRCUIT
                self.graph.cleanup_nodes(phase_endpoints)
                return False

            fp, tp = ports_for_segment(start_node.x, start_node.y, block_node.x, block_node.y)
            if not block_node.is_port_allowed(tp):
                self._last_error = ERROR_SOURCE_PORT_ONLY
                return False
            if not block_node.is_port_free(tp):
                self._last_error = ERROR_PORT_OCCUPIED
                return False

            self._detach_existing_pull_line(conflict)
            if not start_node.is_port_free(fp):
                self._last_error = ERROR_PORT_OCCUPIED
                return False

            ln = self.graph.connect(start_node, fp, block_node, tp)
            if ln is None:
                return False
            self.graph.sync_net_group(seed_node_id=block_node.node_id)
            self.graph.cleanup_nodes(phase_endpoints)
            return True

        # conflict.kind == "cross_line"
        hx, hy = conflict.hit_point
        tx, ty = conflict.target_end

        if action == "connect":
            block_line = self._resolve_line_at_point(conflict.blocking_line_id, hx, hy)
            existing_at_hit = self.graph.find_node_at(hx, hy)
            if block_line is None and existing_at_hit is None:
                return False

            start_node = self._materialise_start_node(conflict)
            if start_node is None:
                return False

            other_grp = (
                block_line.phase_group if block_line is not None else existing_at_hit.phase_group
            )
            if self._would_short_circuit(start_node, other_grp, existing_at_hit):
                self._last_error = ERROR_SHORT_CIRCUIT
                self.graph.cleanup_nodes(phase_endpoints)
                return False

            if existing_at_hit is not None:
                mid_node = existing_at_hit
            else:
                res = self.graph.split_line_at(block_line, hx, hy)
                if res is None:
                    self._last_error = ERROR_PORT_OCCUPIED
                    return False
                mid_node = res[0]

            fp, tp = ports_for_segment(start_node.x, start_node.y, mid_node.x, mid_node.y)
            if not mid_node.is_port_allowed(tp):
                self._last_error = ERROR_SOURCE_PORT_ONLY
                return False
            if not mid_node.is_port_free(tp):
                self._last_error = ERROR_PORT_OCCUPIED
                return False

            self._detach_existing_pull_line(conflict)
            if not start_node.is_port_free(fp):
                self._last_error = ERROR_PORT_OCCUPIED
                return False

            ln = self.graph.connect(start_node, fp, mid_node, tp)
            if ln is None:
                return False
            self.graph.sync_net_group(seed_node_id=mid_node.node_id)
            self.graph.cleanup_nodes(phase_endpoints)
            return True

        if action == "pass_over":
            start_node = self._materialise_start_node(conflict)
            if start_node is None:
                return False

            is_v = abs(hx - start_node.x) < SPLIT_EPSILON
            if is_v:
                going_down = hy < start_node.y
                if going_down and ty >= hy - SPLIT_EPSILON:
                    ty = round(hy - 1.0, 4)
                elif (not going_down) and ty <= hy + SPLIT_EPSILON:
                    ty = round(hy + 1.0, 4)
                tx = start_node.x
            else:
                going_right = hx > start_node.x
                if going_right and tx <= hx + SPLIT_EPSILON:
                    tx = round(hx + 1.0, 4)
                elif (not going_right) and tx >= hx - SPLIT_EPSILON:
                    tx = round(hx - 1.0, 4)
                ty = start_node.y

            ex_lines = {conflict.existing_line_id} if conflict.existing_line_id else set()
            if self.graph.collinear_overlap_exists(
                start_node.x, start_node.y, tx, ty, exclude_line_ids=ex_lines
            ):
                self._last_error = ERROR_OVERLAP
                return False

            existing_end = self.graph.find_node_at(tx, ty)
            fp, tp = ports_for_segment(start_node.x, start_node.y, tx, ty)
            if existing_end is not None:
                if not existing_end.is_port_allowed(tp):
                    self._last_error = ERROR_SOURCE_PORT_ONLY
                    return False
                if not existing_end.is_port_free(tp):
                    self._last_error = ERROR_PORT_OCCUPIED
                    return False
                if self._would_short_circuit(start_node, existing_end.phase_group, existing_end):
                    self._last_error = ERROR_SHORT_CIRCUIT
                    return False
                end_node = existing_end
            else:
                end_node = self.graph.create_node(tx, ty, phase_group=start_node.phase_group)

            self._detach_existing_pull_line(conflict)
            if not start_node.is_port_free(fp):
                self._last_error = ERROR_PORT_OCCUPIED
                return False

            ln = self.graph.connect(start_node, fp, end_node, tp)
            if ln is None:
                return False
            self.graph.sync_net_group(seed_node_id=end_node.node_id)
            self.graph.cleanup_nodes(phase_endpoints)
            return True

        if action == "stop_before":
            start_node = self._materialise_start_node(conflict)
            if start_node is None:
                return False

            is_v = abs(hx - start_node.x) < SPLIT_EPSILON
            if is_v:
                going_down = hy < start_node.y
                sx, sy = start_node.x, (round(hy + 1.0, 4) if going_down else round(hy - 1.0, 4))
                if (going_down and sy >= start_node.y - SPLIT_EPSILON) or (
                    (not going_down) and sy <= start_node.y + SPLIT_EPSILON
                ):
                    self._last_error = ERROR_BLOCKED
                    return False
            else:
                going_right = hx > start_node.x
                sx, sy = (round(hx - 1.0, 4) if going_right else round(hx + 1.0, 4)), start_node.y
                if (going_right and sx <= start_node.x + SPLIT_EPSILON) or (
                    (not going_right) and sx >= start_node.x - SPLIT_EPSILON
                ):
                    self._last_error = ERROR_BLOCKED
                    return False

            ex_lines = {conflict.existing_line_id} if conflict.existing_line_id else set()
            if self.graph.collinear_overlap_exists(
                start_node.x, start_node.y, sx, sy, exclude_line_ids=ex_lines
            ):
                self._last_error = ERROR_OVERLAP
                return False

            existing_end = self.graph.find_node_at(sx, sy)
            fp, tp = ports_for_segment(start_node.x, start_node.y, sx, sy)
            if existing_end is not None:
                if not existing_end.is_port_allowed(tp):
                    self._last_error = ERROR_SOURCE_PORT_ONLY
                    return False
                if not existing_end.is_port_free(tp):
                    self._last_error = ERROR_PORT_OCCUPIED
                    return False
                if self._would_short_circuit(start_node, existing_end.phase_group, existing_end):
                    self._last_error = ERROR_SHORT_CIRCUIT
                    return False
                stop_node = existing_end
            else:
                stop_node = self.graph.create_node(sx, sy, phase_group=start_node.phase_group)

            self._detach_existing_pull_line(conflict)
            if not start_node.is_port_free(fp):
                self._last_error = ERROR_PORT_OCCUPIED
                return False

            ln = self.graph.connect(start_node, fp, stop_node, tp)
            if ln is None:
                return False
            self.graph.sync_net_group(seed_node_id=stop_node.node_id)
            self.graph.cleanup_nodes(phase_endpoints)
            return True

        return False

    # ------------------------------------------------------------------
    # Connect Selected Parallel Lines
    # ------------------------------------------------------------------
    def connect_selected(self, selected_line_ids: Set[str]) -> bool:
        self._last_error = None
        selected = [ln for ln in self.graph.lines if ln.line_id in selected_line_ids]
        if len(selected) < 2:
            return False

        vertical_lines = [ln for ln in selected if ln.is_vertical]
        horizontal_lines = [ln for ln in selected if ln.is_horizontal]

        if not vertical_lines and len(horizontal_lines) >= 2:
            auto = self._auto_select_verticals_between_horizontals(horizontal_lines)
            if auto:
                for ln in auto:
                    selected_line_ids.add(ln.line_id)
                    ln.selected = True
                for ln in horizontal_lines:
                    selected_line_ids.discard(ln.line_id)
                    ln.selected = False
                return self.connect_selected(selected_line_ids)
            self._last_error = ERROR_NO_PARALLEL_PAIR
            return False

        if len(vertical_lines) < 2:
            return False

        groups = {ln.phase_group for ln in vertical_lines if ln.phase_group}
        if "R" in groups and "U" in groups:
            self._last_error = ERROR_SHORT_CIRCUIT
            return False

        bottoms = []
        for ln in vertical_lines:
            by = min(ln.y1, ln.y2)
            ty = max(ln.y1, ln.y2)
            bottoms.append((ln, ln.x1, by, ty))

        ref_y = max(b[2] for b in bottoms)

        # Ensure every vertical line actually spans up to/above ref_y
        if any(ty <= ref_y + SPLIT_EPSILON and abs(by - ref_y) > SPLIT_EPSILON for (_ln, _x, by, ty) in bottoms):
            self._last_error = ERROR_NO_PARALLEL_PAIR
            return False

        xs = [b[1] for b in bottoms]
        xmin, xmax = min(xs), max(xs)
        if xmax - xmin <= SPLIT_EPSILON:
            return False

        if self.graph.collinear_overlap_exists(xmin, ref_y, xmax, ref_y):
            self._last_error = ERROR_OVERLAP
            return False

        join_nodes: List[ConnectionNode] = []
        for ln, x, by, _ty in bottoms:
            if abs(by - ref_y) < SPLIT_EPSILON:
                fn = self.graph.node_map.get(ln.from_node)
                tn = self.graph.node_map.get(ln.to_node)
                node_at_y = fn if (fn and abs(fn.y - ref_y) < SPLIT_EPSILON) else tn
                if node_at_y is None or node_at_y.kind == "source":
                    self._last_error = ERROR_SOURCE_PORT_ONLY
                    return False
                join_nodes.append(node_at_y)
            else:
                res = self.graph.split_line_at(ln, x, ref_y)
                if res is None:
                    self._last_error = ERROR_PORT_OCCUPIED
                    return False
                mid, upper, lower = res
                selected_line_ids.discard(ln.line_id)
                selected_line_ids.add(upper.line_id)
                selected_line_ids.add(lower.line_id)
                upper.selected = True
                lower.selected = True
                join_nodes.append(mid)

        # Deduplicate & sort left-to-right
        unique_nodes = {}
        for nd in join_nodes:
            unique_nodes[nd.node_id] = nd
        sorted_nodes = sorted(unique_nodes.values(), key=lambda n: n.x)
        if len(sorted_nodes) < 2:
            return False

        # Verify ports free before wiring
        for idx in range(len(sorted_nodes) - 1):
            a = sorted_nodes[idx]
            b = sorted_nodes[idx + 1]
            if not a.is_port_free("r") or not b.is_port_free("l"):
                self._last_error = ERROR_PORT_OCCUPIED
                return False

        for idx in range(len(sorted_nodes) - 1):
            a = sorted_nodes[idx]
            b = sorted_nodes[idx + 1]
            bar = self.graph.connect(a, "r", b, "l")
            if bar is not None:
                selected_line_ids.add(bar.line_id)
                bar.selected = True

        self.graph.sync_net_group(seed_node_id=sorted_nodes[0].node_id)
        self.graph.cleanup_nodes()
        return True

    def _auto_select_verticals_between_horizontals(self, horizontal_lines: List[WireLine]):
        if len(horizontal_lines) < 2:
            return []
        endpoints = []
        for ln in (horizontal_lines[0], horizontal_lines[1]):
            endpoints.append((ln.x1, ln.y1))
            endpoints.append((ln.x2, ln.y2))

        candidates = []
        for (ax, ay) in endpoints:
            for (bx, by) in endpoints:
                if abs(ax - bx) < SPLIT_EPSILON and abs(ay - by) > SPLIT_EPSILON:
                    lo, hi = min(ay, by), max(ay, by)
                    for ln in self.graph.lines:
                        if not ln.is_vertical or abs(ln.x1 - ax) >= SPLIT_EPSILON:
                            continue
                        ymin, ymax = min(ln.y1, ln.y2), max(ln.y1, ln.y2)
                        if ymin - SPLIT_EPSILON <= lo <= ymax + SPLIT_EPSILON and ymin - SPLIT_EPSILON <= hi <= ymax + SPLIT_EPSILON:
                            candidates.append((abs(ay - by), ln))

        if candidates:
            candidates.sort(key=lambda item: item[0])
            return [candidates[0][1]]

        best_pair = None
        best_dist = AUTO_SELECT_RADIUS
        for (ax, ay) in endpoints:
            for (bx, by) in endpoints:
                if abs(ax - bx) < SPLIT_EPSILON:
                    continue
                d = ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5
                if d < best_dist:
                    best_dist = d
                    best_pair = ((ax, ay), (bx, by))
        if best_pair:
            ax, _ = best_pair[0]
            bx, _ = best_pair[1]
            for ln in self.graph.lines:
                if ln.is_vertical and (abs(ln.x1 - ax) < SPLIT_EPSILON or abs(ln.x1 - bx) < SPLIT_EPSILON):
                    return [ln]
        return []

    # ------------------------------------------------------------------
    # Crossing Mode (Convert H/V intersection to Junction Node □)
    # ------------------------------------------------------------------
    def apply_crossing(self, selected_line_ids: Set[str]) -> bool:
        self._last_error = None
        selected = [ln for ln in self.graph.lines if ln.line_id in selected_line_ids]
        if len(selected) < 2:
            return False

        intersections: List[Tuple[float, float]] = []
        n = len(selected)
        for i in range(n):
            for j in range(i + 1, n):
                pt = self._compute_hv_intersection(selected[i], selected[j])
                if pt is not None:
                    intersections.append(pt)

        if not intersections:
            return False

        # Short-circuit check first
        for x, y in intersections:
            crossing_lines = [
                ln for ln in self.graph.lines
                if point_on_segment_interior(x, y, ln.x1, ln.y1, ln.x2, ln.y2)
            ]
            groups = {ln.phase_group for ln in crossing_lines if ln.phase_group}
            if "R" in groups and "U" in groups:
                self._last_error = ERROR_SHORT_CIRCUIT
                return False

        for x, y in intersections:
            to_split = [
                ln for ln in list(self.graph.lines)
                if point_on_segment_interior(x, y, ln.x1, ln.y1, ln.x2, ln.y2)
            ]
            for ln in to_split:
                if ln.line_id in self.graph.line_map:
                    res = self.graph.split_line_at(ln, x, y)
                    if res is not None:
                        mid = res[0]
                        self.graph.sync_net_group(seed_node_id=mid.node_id)

        self.graph.cleanup_nodes()
        return True

    def _compute_hv_intersection(self, l1: WireLine, l2: WireLine):
        if l1.is_horizontal and l2.is_vertical:
            h, v = l1, l2
        elif l1.is_vertical and l2.is_horizontal:
            h, v = l2, l1
        else:
            return None
        hy = h.y1
        vx = v.x1
        hx1, hx2 = min(h.x1, h.x2), max(h.x1, h.x2)
        vy1, vy2 = min(v.y1, v.y2), max(v.y1, v.y2)
        if (hx1 + SPLIT_EPSILON) < vx < (hx2 - SPLIT_EPSILON) and (vy1 + SPLIT_EPSILON) < hy < (vy2 - SPLIT_EPSILON):
            return (vx, hy)
        return None

    # ------------------------------------------------------------------
    # Move Node (Drag □)
    # ------------------------------------------------------------------
    def move_point(self, target: ConnectionNode, new_x: float, new_y: float) -> bool:
        self._last_error = None
        if not isinstance(target, ConnectionNode) or not target.is_movable:
            self._last_error = ERROR_WIRE_POINT_NOT_MOVABLE
            return False

        nx = round(new_x)
        ny = round(new_y)
        if abs(nx - target.x) < SPLIT_EPSILON and abs(ny - target.y) < SPLIT_EPSILON:
            return True

        attached = self.graph.lines_at_node(target)
        if not attached:
            return False

        # Verify no collision with an existing node
        colliding = self.graph.find_node_at(nx, ny, exclude_ids={target.node_id})
        if colliding is not None:
            self._last_error = ERROR_BLOCKED
            return False

        # Verify every attached line remains orthogonal & same orientation
        attached_ids = {ln.line_id for ln in attached}
        for ln in attached:
            other_id = ln.other_node(target.node_id)
            other = self.graph.node_map.get(other_id) if other_id else None
            if other is None:
                continue
            is_h = abs(ny - other.y) < SPLIT_EPSILON
            is_v = abs(nx - other.x) < SPLIT_EPSILON
            if not is_h and not is_v:
                self._last_error = ERROR_DIAGONAL_NOT_ALLOWED
                return False
            if self.graph.collinear_overlap_exists(other.x, other.y, nx, ny, exclude_line_ids=attached_ids):
                self._last_error = ERROR_OVERLAP
                return False

        target.x = float(nx)
        target.y = float(ny)
        self.graph.sync_line_coords()

        # Drop zero-length collapsed lines if user dragged node onto neighbor (guarded above, extra safety)
        for ln in list(self.graph.lines):
            if ln.length() <= SPLIT_EPSILON:
                self.graph.remove_line(ln.line_id)

        self.graph.cleanup_nodes()
        return True

    # ------------------------------------------------------------------
    # Shrink Vertical Lines (Pull in Delete Mode)
    # ------------------------------------------------------------------
    def shrink_selected_lines(self, selected_line_ids: Set[str], step: int = 1) -> bool:
        self._last_error = None
        step = max(PULL_STEP_MIN, min(PULL_STEP_MAX, int(step)))
        made_change = False

        for ln in list(self.graph.lines):
            if ln.line_id not in selected_line_ids or ln.line_id not in self.graph.line_map:
                continue
            if not ln.is_vertical:
                continue
            fn = self.graph.node_map.get(ln.from_node)
            tn = self.graph.node_map.get(ln.to_node)
            if fn is None or tn is None:
                continue
            top_node, bot_node = (fn, tn) if fn.y >= tn.y else (tn, fn)
            if bot_node.kind != "node" or set(bot_node.occupied_ports()) != {"t"}:
                continue
            if bot_node.is_phase_start or bot_node.is_phase_end:
                continue

            new_bottom = round(bot_node.y + step)
            if new_bottom >= top_node.y - SPLIT_EPSILON:
                new_bottom = round(top_node.y - 1.0, 4)
            if new_bottom <= bot_node.y + SPLIT_EPSILON or new_bottom >= top_node.y - SPLIT_EPSILON:
                continue

            bot_node.y = float(new_bottom)
            self.graph.sync_line_coords()
            made_change = True

        self.graph.cleanup_nodes()
        return made_change