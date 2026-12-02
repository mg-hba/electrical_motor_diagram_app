"""
================================================================================
File: core/connection/layer.py
Purpose: Unified facade for Port-Based Netlist connection system, Undo/Redo,
         clean v0.1.5 JSON I/O, net highlighting, and diagram integration.
Version: 0.1.5
================================================================================
"""

from typing import Dict, List, Optional, Set, Tuple

from core.connection.graph import ConnectionGraph
from core.connection.models import (
    ConflictInfo,
    ConnectionMode,
    ConnectionNode,
    WireLine,
)
from core.connection.operations import Operations
from core.connection.renderer import ConnectionRenderer
from core.connection.selection import (
    HitTester,
    SelectionState,
    box_select,
    compute_tolerance,
)
from utils.constants import (
    ERROR_CANNOT_DELETE_JUNCTION,
    ERROR_SHORT_CIRCUIT,
    ERROR_WIRE_POINT_NOT_DELETABLE,
    ERROR_WIRE_POINT_NOT_MOVABLE,
    UNDO_STACK_SIZE,
)


class _HistoryManager:

    def __init__(self, max_size: int = UNDO_STACK_SIZE):
        self._max_size = max_size
        self._undo_stack: List[dict] = []
        self._redo_stack: List[dict] = []
        self._initial_snapshot: Optional[dict] = None

    def capture_initial(self, snapshot: dict):
        self._initial_snapshot = snapshot
        self._undo_stack.clear()
        self._redo_stack.clear()

    def push(self, before_snapshot: dict, after_snapshot: dict):
        if before_snapshot != after_snapshot:
            self._undo_stack.append(before_snapshot)
            if len(self._undo_stack) > self._max_size:
                self._undo_stack.pop(0)
            self._redo_stack.clear()

    def undo(self, current_snapshot: dict) -> Optional[dict]:
        if not self._undo_stack:
            return None
        self._redo_stack.append(current_snapshot)
        return self._undo_stack.pop()

    def redo(self, current_snapshot: dict) -> Optional[dict]:
        if not self._redo_stack:
            return None
        self._undo_stack.append(current_snapshot)
        return self._redo_stack.pop()

    def reset_to_initial(self, current_snapshot: dict) -> Optional[dict]:
        if self._initial_snapshot is None:
            return None
        self._undo_stack.append(current_snapshot)
        return self._initial_snapshot

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def clear(self):
        self._undo_stack.clear()
        self._redo_stack.clear()
        self._initial_snapshot = None


class ConnectionLayer:

    def __init__(self, view):
        self.view = view

        self.nodes: List[ConnectionNode] = []
        self.lines: List[WireLine] = []
        self.phase_endpoints: Dict[str, str] = {}

        self.active = False
        self._mode = ConnectionMode.SELECT
        self.group_clear_mode = False

        self.selection = SelectionState()
        self.graph = ConnectionGraph(self.nodes, self.lines)
        self._ops = Operations(self.graph)
        self._hit = HitTester(self.graph)
        self.renderer = ConnectionRenderer(self)
        self._history = _HistoryManager()

        self._last_error: Optional[str] = None
        self.shift_y: float = 0.0

    # ------------------------------------------------------------------
    # Compatibility & Mode Properties
    # ------------------------------------------------------------------
    @property
    def wire_points(self) -> List[ConnectionNode]:
        return [n for n in self.nodes if n.kind == "source"]

    @property
    def junctions(self) -> List[ConnectionNode]:
        return [n for n in self.nodes if n.kind == "node"]

    @property
    def delete_mode(self) -> bool:
        return self._mode == ConnectionMode.DELETE

    @property
    def crossing_mode(self) -> bool:
        return self._mode == ConnectionMode.CROSSING

    @property
    def pencil_mode(self) -> bool:
        return self._mode == ConnectionMode.PENCIL

    @property
    def select_box_mode(self) -> bool:
        return self._mode == ConnectionMode.SELECT_BOX

    def get_mode(self) -> ConnectionMode:
        return self._mode

    @property
    def selected_wire_ids(self) -> Set[str]:
        return self.selection.wire_ids

    @property
    def selected_junction_ids(self) -> Set[str]:
        return self.selection.junction_ids

    @property
    def selected_line_ids(self) -> Set[str]:
        return self.selection.line_ids

    @property
    def pending_delete_ids(self) -> Set[str]:
        return self.selection.pending_delete_ids

    def set_active(self, active: bool):
        self.active = bool(active)
        if active:
            self._mode = ConnectionMode.SELECT
            self._history.capture_initial(self.snapshot())
        else:
            self.clear_selection()
            self._mode = ConnectionMode.SELECT
            self.group_clear_mode = False
            self.selection.pending_delete_ids.clear()

    def set_delete_mode(self, active: bool):
        if active:
            self._mode = ConnectionMode.DELETE
        else:
            if self._mode == ConnectionMode.DELETE:
                self._mode = ConnectionMode.SELECT
            self.selection.pending_delete_ids.clear()
            self.clear_selection()

    def set_crossing_mode(self, active: bool):
        if active:
            self._mode = ConnectionMode.CROSSING
            self.selection.pending_delete_ids.clear()
            self.clear_selection()
        else:
            if self._mode == ConnectionMode.CROSSING:
                self._mode = ConnectionMode.SELECT

    def set_pencil_mode(self, active: bool):
        if active:
            self._mode = ConnectionMode.PENCIL
            self.selection.pending_delete_ids.clear()
        else:
            if self._mode == ConnectionMode.PENCIL:
                self._mode = ConnectionMode.SELECT

    def set_select_box_mode(self, active: bool):
        if active:
            self._mode = ConnectionMode.SELECT_BOX
        else:
            if self._mode == ConnectionMode.SELECT_BOX:
                self._mode = ConnectionMode.SELECT

    def set_group_clear_mode(self, active: bool):
        self.group_clear_mode = bool(active)

    def clear_selection(self):
        self.selection.clear()
        for n in self.nodes:
            n.selected = False
        for ln in self.lines:
            ln.selected = False

    def get_selected_names(self) -> List[str]:
        names: List[str] = []
        for n in self.nodes:
            if n.node_id in self.selection.node_ids:
                names.append(n.node_id)
        for ln in self.lines:
            if ln.line_id in self.selection.line_ids:
                names.append(ln.line_id)
        return names

    def get_highlighted_net(self) -> Tuple[Set[str], Set[str]]:
        if not self.selection.has_any():
            return set(), set()
        return self.graph.get_connected_net(
            self.selection.node_ids,
            self.selection.line_ids,
        )

    def get_last_error(self) -> Optional[str]:
        return self._last_error

    def clear_last_error(self):
        self._last_error = None

    # ------------------------------------------------------------------
    # History & Snapshots
    # ------------------------------------------------------------------
    def _push_undo(self, before_snapshot: dict):
        self._history.push(before_snapshot, self.snapshot())

    def undo(self) -> bool:
        snap = self._history.undo(self.snapshot())
        if snap is None:
            return False
        self.restore_from_snapshot(snap)
        return True

    def redo(self) -> bool:
        snap = self._history.redo(self.snapshot())
        if snap is None:
            return False
        self.restore_from_snapshot(snap)
        return True

    def reset_to_initial(self) -> bool:
        snap = self._history.reset_to_initial(self.snapshot())
        if snap is None:
            return False
        self.restore_from_snapshot(snap)
        return True

    def can_undo(self) -> bool:
        return self._history.can_undo()

    def can_redo(self) -> bool:
        return self._history.can_redo()

    def snapshot(self) -> dict:
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "lines": [ln.to_dict() for ln in self.lines],
            "endpoints": dict(self.phase_endpoints),
        }

    def restore_from_snapshot(self, snapshot: dict):
        if not snapshot:
            return
        self.nodes = []
        for entry in snapshot.get("nodes", []):
            try:
                self.nodes.append(ConnectionNode.from_dict(entry))
            except (ValueError, TypeError):
                continue

        self.lines = []
        for entry in snapshot.get("lines", []):
            try:
                self.lines.append(WireLine.from_dict(entry))
            except (ValueError, TypeError):
                continue

        self.phase_endpoints = dict(snapshot.get("endpoints", {}))
        self._apply_endpoint_flags()
        self.selection.clear_all()
        self._reinit()

    def _apply_endpoint_flags(self):
        r_id = self.phase_endpoints.get("R")
        u_id = self.phase_endpoints.get("U")
        for n in self.nodes:
            n.is_phase_start = r_id == n.node_id
            n.is_phase_end = u_id == n.node_id

    def _reinit(self):
        self.graph = ConnectionGraph(self.nodes, self.lines)
        self._ops = Operations(self.graph)
        self._hit = HitTester(self.graph)

    def clear_for_new_project(self):
        self.nodes = []
        self.lines = []
        self.phase_endpoints = {}
        self.selection.clear_all()
        self._history.clear()
        self._reinit()
        self._last_error = None

    def shift_all_y(self, delta_y: float):
        if abs(delta_y) <= 1e-6:
            return
        for n in self.nodes:
            n.y = round(n.y + float(delta_y), 4)
        self.graph.sync_line_coords()

    # ------------------------------------------------------------------
    # Clean v0.1.5 JSON Load / Save
    # ------------------------------------------------------------------
    def load_from_json(self, json_manager):
        raw_sources = json_manager.get_last_wire_points() or []
        saved_nodes_list = json_manager.get_last_nodes() or []
        saved_source_ports = json_manager.get_last_source_ports() or {}
        saved_lines_list = json_manager.get_last_lines() or []
        self.phase_endpoints = dict(json_manager.get_last_phase_endpoints() or {})

        self.nodes = []
        seen_ids: Set[str] = set()

        for entry in raw_sources:
            if not isinstance(entry, dict):
                continue
            nid = str(entry.get("id", "")).strip()
            if not nid or nid in seen_ids:
                continue
            seen_ids.add(nid)
            sp_meta = saved_source_ports.get(nid, {}) if isinstance(saved_source_ports, dict) else {}
            self.nodes.append(
                ConnectionNode(
                    node_id=nid,
                    x=float(entry.get("x", 0.0)),
                    y=float(entry.get("y", 0.0)),
                    kind="source",
                    pole_index=int(entry.get("pole", 0)),
                    wire_type=str(entry.get("type", "")),
                    label=str(entry.get("label", nid)),
                    ports=sp_meta.get("ports") if isinstance(sp_meta, dict) else None,
                    phase_group=sp_meta.get("phase_group") if isinstance(sp_meta, dict) else None,
                )
            )

        for entry in saved_nodes_list:
            if not isinstance(entry, dict):
                continue
            try:
                node = ConnectionNode.from_dict(entry)
            except (ValueError, TypeError):
                continue
            if node.kind == "source" or node.node_id in seen_ids:
                continue
            seen_ids.add(node.node_id)
            self.nodes.append(node)

        self.lines = []
        for entry in saved_lines_list:
            if not isinstance(entry, dict):
                continue
            try:
                self.lines.append(WireLine.from_dict(entry))
            except (ValueError, TypeError):
                continue

        self._apply_endpoint_flags()
        self._reinit()
        self.graph.cleanup_nodes(self.phase_endpoints)

    def save_to_json(self, json_manager):
        user_nodes = [n.to_dict() for n in self.nodes if n.kind == "node"]
        source_ports = {
            n.node_id: {
                "ports": dict(n.ports),
                "phase_group": n.phase_group,
            }
            for n in self.nodes
            if n.kind == "source"
        }
        lines_data = [ln.to_dict() for ln in self.lines]

        json_manager.set_last_nodes(user_nodes)
        json_manager.set_last_source_ports(source_ports)
        json_manager.set_last_lines(lines_data)
        json_manager.set_last_phase_endpoints(dict(self.phase_endpoints))

        json_manager.update_project_field("nodes", user_nodes)
        json_manager.update_project_field("source_ports", source_ports)
        json_manager.update_project_field("lines", lines_data)
        json_manager.update_project_field("phase_endpoints", dict(self.phase_endpoints))

    # ------------------------------------------------------------------
    # Hit Testing & Selection / Delete
    # ------------------------------------------------------------------
    def handle_touch_down_world(self, world_x: float, world_y: float, scale: float, cell_size_px: float = 10.0):
        if not self.active:
            return None
        tolerance = compute_tolerance(scale, cell_size_px)
        return self._hit.hit_any(world_x, world_y, tolerance)

    def apply_hit(self, hit) -> bool:
        if hit is None:
            return False
        kind, obj = hit

        if self.delete_mode:
            return self._apply_delete_hit(kind, obj)

        if kind == "node":
            changed = self.selection.toggle_node(obj.node_id)
            obj.selected = changed
            attached = self.graph.lines_at_node(obj)
            if changed:
                if len(attached) == 1:
                    self.selection.add_line(attached[0].line_id)
                    attached[0].selected = True
            else:
                for ln in attached:
                    self.selection.line_ids.discard(ln.line_id)
                    ln.selected = False
            return True

        if kind == "line":
            changed = self.selection.toggle_line(obj.line_id)
            obj.selected = changed
            return True

        return False

    def _apply_delete_hit(self, kind: str, obj) -> bool:
        if kind == "node":
            if obj.kind == "source":
                self._last_error = ERROR_WIRE_POINT_NOT_DELETABLE
                return False
            self._last_error = ERROR_CANNOT_DELETE_JUNCTION
            return False

        if kind == "line":
            lid = obj.line_id
            if lid in self.selection.pending_delete_ids:
                before = self.snapshot()
                if obj.phase_group:
                    self.graph.clear_entire_group(obj.phase_group, self.phase_endpoints)
                    self._apply_endpoint_flags()
                self.graph.remove_line(lid)
                self.selection.pending_delete_ids.discard(lid)
                self.selection.line_ids.discard(lid)
                self.graph.cleanup_nodes(self.phase_endpoints)
                self._push_undo(before)
            else:
                self.selection.pending_delete_ids.add(lid)
            return True
        return False

    def toggle_select_all(self):
        if self.selection.has_any():
            self.clear_selection()
            return
        for n in self.nodes:
            self.selection.add_node(n.node_id)
            n.selected = True
        for ln in self.lines:
            self.selection.add_line(ln.line_id)
            ln.selected = True

    def mark_all_selected_as_delete(self):
        for ln in self.lines:
            if ln.line_id in self.selection.line_ids:
                self.selection.pending_delete_ids.add(ln.line_id)

    def any_pending_delete(self) -> bool:
        return len(self.selection.pending_delete_ids) > 0

    def delete_all_pending(self):
        before = self.snapshot()
        groups_to_clear = {
            ln.phase_group
            for ln in self.lines
            if ln.line_id in self.selection.pending_delete_ids and ln.phase_group
        }
        for grp in groups_to_clear:
            self.graph.clear_entire_group(grp, self.phase_endpoints)
        self._apply_endpoint_flags()

        for lid in list(self.selection.pending_delete_ids):
            self.graph.remove_line(lid)
            self.selection.line_ids.discard(lid)
            self.selection.pending_delete_ids.discard(lid)

        self.graph.cleanup_nodes(self.phase_endpoints)
        self.clear_selection()
        self._push_undo(before)

    # ------------------------------------------------------------------
    # Graph Mutations
    # ------------------------------------------------------------------
    def pull_selected(self, step: int = 1):
        self._last_error = None
        before = self.snapshot()
        result = self._ops.pull_selected(
            self.selection.node_ids,
            self.selection.line_ids,
            step,
        )
        if result is False:
            self._last_error = self._ops.get_last_error() or "Cannot pull"
            return result
        if result is True:
            self._push_undo(before)
        return result

    def apply_conflict_resolution(self, conflict: ConflictInfo, action: str) -> bool:
        self._last_error = None
        before = self.snapshot()
        ok = self._ops.apply_conflict_resolution(conflict, action, self.phase_endpoints)
        if ok:
            self._apply_endpoint_flags()
            self._push_undo(before)
        else:
            self._last_error = self._ops.get_last_error()
        return ok

    def shrink_selected_lines(self, step: int = 1) -> bool:
        self._last_error = None
        before = self.snapshot()
        ok = self._ops.shrink_selected_lines(self.selection.pending_delete_ids, step)
        if ok:
            self._push_undo(before)
        return ok

    def connect_selected(self) -> bool:
        self._last_error = None
        before = self.snapshot()
        ok = self._ops.connect_selected(self.selection.line_ids)
        if not ok:
            self._last_error = self._ops.get_last_error()
            return False
        self._push_undo(before)
        return True

    def apply_crossing(self) -> bool:
        self._last_error = None
        before = self.snapshot()
        ok = self._ops.apply_crossing(self.selection.line_ids)
        if not ok:
            self._last_error = self._ops.get_last_error()
            return False
        self._push_undo(before)
        return True

    def move_point(self, target: ConnectionNode, new_x: float, new_y: float) -> bool:
        self._last_error = None
        if not isinstance(target, ConnectionNode) or not target.is_movable:
            self._last_error = ERROR_WIRE_POINT_NOT_MOVABLE
            return False
        before = self.snapshot()
        ok = self._ops.move_point(target, new_x, new_y)
        if ok:
            self._push_undo(before)
        else:
            self._last_error = self._ops.get_last_error()
        return ok

    def draw_pencil_line(self, x1: float, y1: float, x2: float, y2: float):
        self._last_error = None
        before = self.snapshot()
        result = self._ops.draw_pencil_line(x1, y1, x2, y2)
        if result is None:
            self._last_error = self._ops.get_last_error() or (
                "A drawn line must connect to an existing point or line"
            )
            return None
        if isinstance(result, list):
            return result
        self._push_undo(before)
        return result

    def apply_box_select(self, x1: float, y1: float, x2: float, y2: float):
        mode = "contain" if x2 >= x1 else "intersect"
        node_ids, line_ids = box_select(self.graph, x1, y1, x2, y2, mode)
        for n in self.nodes:
            if n.node_id in node_ids:
                self.selection.add_node(n.node_id)
                n.selected = True
        for ln in self.lines:
            if ln.line_id in line_ids:
                self.selection.add_line(ln.line_id)
                ln.selected = True

    # ------------------------------------------------------------------
    # R / U Phase Groups & Endpoints
    # ------------------------------------------------------------------
    def _get_seed_from_selection(self) -> Tuple[Optional[str], Optional[str]]:
        for ln in self.lines:
            if ln.line_id in self.selection.line_ids:
                return None, ln.line_id
        for n in self.nodes:
            if n.node_id in self.selection.node_ids:
                return n.node_id, None
        return None, None

    def set_group_R(self) -> bool:
        return self._set_group("R")

    def set_group_U(self) -> bool:
        return self._set_group("U")

    def _set_group(self, group: str) -> bool:
        self._last_error = None
        before = self.snapshot()
        seed_nid, seed_lid = self._get_seed_from_selection()
        if seed_nid is None and seed_lid is None:
            self._last_error = "Select a line or point first"
            return False
        res = self.graph.assign_group_to_net(seed_nid, seed_lid, group)
        if res == "CONFLICT":
            self._last_error = ERROR_SHORT_CIRCUIT
            return False
        if res != "OK":
            self._last_error = "Invalid seed"
            return False
        self.clear_selection()
        self._push_undo(before)
        return True

    def clear_group_from_selection(self, group: str) -> bool:
        self._last_error = None
        if not self.selection.has_any():
            self._last_error = "Select line or point first"
            return False
        before = self.snapshot()
        changed = self.graph.clear_group_from_net(
            self.selection.node_ids,
            self.selection.line_ids,
            group,
            self.phase_endpoints,
        )
        if changed:
            self._apply_endpoint_flags()
            self.clear_selection()
            self._push_undo(before)
        return changed

    def set_group_label(self, group: str) -> bool:
        target = None
        for n in self.nodes:
            if n.node_id in self.selection.node_ids:
                target = n
                break
        if target is None:
            self._last_error = "Select a junction or wire point"
            return False
        if target.phase_group != group:
            self._last_error = "This point is not in group " + group
            return False
        before = self.snapshot()
        self.phase_endpoints[group] = target.node_id
        self._apply_endpoint_flags()
        self.clear_selection()
        self._push_undo(before)
        return True

    # ------------------------------------------------------------------
    # Render
    # ------------------------------------------------------------------
    def draw_static(self, backend):
        self.renderer.draw_static(backend, active=self.active)