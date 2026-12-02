"""
================================================================================
File: core/connection/renderer.py
Purpose: Draw unified source nodes (■ filled), junction/corner nodes (□ hollow),
         and port-addressed lines with R/U colors & stroke-width net highlighting.
Version: 0.1.5
================================================================================
"""

from kivy.graphics import Color, Line, Rectangle

from utils.constants import (
    COLOR_JUNCTION,
    COLOR_JUNCTION_DELETE_PENDING,
    COLOR_JUNCTION_SELECTED,
    COLOR_LINE_BASE,
    COLOR_LINE_DELETE_PENDING,
    COLOR_LINE_SELECTED,
    COLOR_NODE_BASE,
    COLOR_NODE_SELECTED,
    COLOR_PHASE_GROUP_R,
    COLOR_PHASE_GROUP_U,
    COLOR_SELECT_BOX_CONTAIN,
    COLOR_SELECT_BOX_INTERSECT,
    LINE_WIDTH_LINE_BASE,
    LINE_WIDTH_LINE_SELECTED,
    LINE_WIDTH_NET_HIGHLIGHT,
    SIZE_JUNCTION_WORLD,
    SIZE_NODE_WORLD,
)


class ConnectionRenderer:

    def __init__(self, layer):
        self.layer = layer

    def _line_style(self, line, active, selected_lines, pending, net_lines):
        if active and line.line_id in pending:
            return COLOR_LINE_DELETE_PENDING, LINE_WIDTH_LINE_SELECTED
        if active and line.line_id in selected_lines:
            return COLOR_LINE_SELECTED, LINE_WIDTH_LINE_SELECTED

        if line.phase_group == "R":
            color = COLOR_PHASE_GROUP_R
        elif line.phase_group == "U":
            color = COLOR_PHASE_GROUP_U
        else:
            color = COLOR_LINE_BASE

        width = (
            LINE_WIDTH_NET_HIGHLIGHT
            if (active and line.line_id in net_lines)
            else LINE_WIDTH_LINE_BASE
        )
        return color, width

    def _node_color(self, node, active, selected_nodes, pending):
        if active and node.node_id in pending:
            return COLOR_JUNCTION_DELETE_PENDING
        if active and node.node_id in selected_nodes:
            return COLOR_NODE_SELECTED if node.kind == "source" else COLOR_JUNCTION_SELECTED
        if node.phase_group == "R":
            return COLOR_PHASE_GROUP_R
        if node.phase_group == "U":
            return COLOR_PHASE_GROUP_U
        return COLOR_NODE_BASE if node.kind == "source" else COLOR_JUNCTION

    def draw_static(self, backend, active=True):
        graph = self.layer.graph
        selection = self.layer.selection
        pending = selection.pending_delete_ids
        shift = getattr(self.layer, "shift_y", 0.0)

        net_nodes, net_lines = self.layer.get_highlighted_net() if active else (set(), set())

        for line in graph.lines:
            color, width = self._line_style(
                line, active, selection.line_ids, pending, net_lines
            )
            backend.line(
                line.x1,
                line.y1 + shift,
                line.x2,
                line.y2 + shift,
                color,
                width,
            )

        for node in graph.nodes:
            if node.kind == "source":
                if not active:
                    continue
                color = self._node_color(node, active, selection.node_ids, pending)
                s = SIZE_NODE_WORLD
                backend.rect(
                    node.x - s,
                    node.y + shift - s,
                    2.0 * s,
                    2.0 * s,
                    color,
                    filled=True,
                )
            else:
                color = self._node_color(node, active, selection.node_ids, pending)
                stroke_w = 3 if (active and node.node_id in net_nodes) else 2
                self._draw_hollow_square(
                    backend,
                    node.x,
                    node.y + shift,
                    SIZE_JUNCTION_WORLD,
                    color,
                    width=stroke_w,
                )

    def _draw_hollow_square(self, backend, center_x, center_y, size, color, width=2):
        x1, y1 = center_x - size, center_y - size
        x2, y2 = center_x + size, center_y + size
        backend.line(x1, y1, x2, y1, color, width)
        backend.line(x2, y1, x2, y2, color, width)
        backend.line(x2, y2, x1, y2, color, width)
        backend.line(x1, y2, x1, y1, color, width)

    def draw_select_box(self, backend, x1, y1, x2, y2, direction):
        color = (
            COLOR_SELECT_BOX_CONTAIN
            if direction == "left_to_right"
            else COLOR_SELECT_BOX_INTERSECT
        )
        sx1, sy1 = backend.world_to_screen(x1, y1)
        sx2, sy2 = backend.world_to_screen(x2, y2)
        backend.group.add(Color(*color))
        backend.group.add(
            Rectangle(
                pos=(min(sx1, sx2), min(sy1, sy2)),
                size=(abs(sx2 - sx1), abs(sy2 - sy1)),
            )
        )

    def draw_pencil_preview(self, backend, x1, y1, x2, y2):
        sx1, sy1 = backend.world_to_screen(x1, y1)
        sx2, sy2 = backend.world_to_screen(x2, y2)
        backend.group.add(Color(0.9, 0.5, 0.1, 0.8))
        backend.group.add(Line(points=[sx1, sy1, sx2, sy2], width=3))