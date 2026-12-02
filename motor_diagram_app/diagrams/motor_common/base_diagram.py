"""
================================================================================
File: diagrams/motor_common/base_diagram.py
Purpose: Main BaseMotorDiagram class (coordinator) with world-segment caching
         and fast viewport redraw (no synchronous gc.collect, no double labels).
Version: 0.1.5
================================================================================
"""

from kivy.graphics import (
    Color, Rectangle, InstructionGroup,
    StencilPush, StencilUse, StencilUnUse, StencilPop,
)

from services.debug_logger import debug_logger
from services.json_manager import json_manager
from diagrams.base.diagram_base import (
    DiagramBase, get_speed, get_paper_dimensions, mm_to_px,
)

from diagrams.motor_common.diagram_cutting import (
    wrap_coil_segments, cut_coil_points,
)
from diagrams.motor_common.diagram_edit_mode import (
    enter_edit_mode as _enter_edit_mode,
    exit_edit_mode as _exit_edit_mode,
    apply_edit_shifts as _apply_edit_shifts,
    reset_edit_shifts as _reset_edit_shifts,
    get_edit_diamonds as _get_edit_diamonds,
    draw_edit_diamonds as _draw_edit_diamonds,
    handle_edit_touch_down as _handle_edit_touch_down,
    handle_edit_touch_move as _handle_edit_touch_move,
    handle_edit_touch_up as _handle_edit_touch_up,
)
from diagrams.motor_common.diagram_labels import (
    calculate_slot_numbers as _calculate_slot_numbers,
    get_font_size_for_slot as _get_font_size_for_slot,
    rebuild_slot_labels as _rebuild_slot_labels,
    update_slot_labels as _update_slot_labels,
    ensure_slot_labels_visible as _ensure_slot_labels_visible,
    update_phase_labels as _update_phase_labels,
    get_motor_name_text as _get_motor_name_text,
    update_motor_name_label as _update_motor_name_label,
    update_labels as _update_labels,
    export_diagram_labels as _export_diagram_labels,
)
from diagrams.motor_common.diagram_table import (
    get_table_geometry as _get_table_geometry,
    get_table_data as _get_table_data,
    rebuild_table_labels as _rebuild_table_labels,
    update_table_labels as _update_table_labels,
    draw_table as _draw_table,
    draw_table_lines as _draw_table_lines,
    export_table_text as _export_table_text,
    get_table_font_size as _get_table_font_size,
    get_table_text_color as _get_table_text_color,
    get_table_bg_color as _get_table_bg_color,
)
from diagrams.motor_common.diagram_connection import (
    restore_connections_from_project as _restore_connections_from_project,
    set_connection_mode as _set_connection_mode,
    handle_connection_touch_down as _handle_connection_touch_down,
)

from utils.constants import (
    ENABLE_INFO_TABLE, ENABLE_SLOT_NUMBERS, X_SHIFT,
)


class BaseMotorDiagram(DiagramBase):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.rotated = False
        self.diagram_enabled = False

        self.TABLE_labels = []
        self.TABLE_cells = []
        self.TABLE_last_hash = None
        self.TABLE_last_level = -1
        self._table_data_cache = None

        self.SLOT_labels = []
        self.SLOT_last_level = -1
        self.SLOT_numbers_cache = {}
        self.SLOT_numbers_export_cache = None

        self.PHASE_labels = []
        self.MOTOR_NAME_label = None

        self._diagram_segments_cache = None
        self._diagram_segments_key = None

        self.current_level = self.get_zoom_level()

        self.edit_mode_active = False
        self._canvas_initialized = False
        self.edit_drag_target = None
        self.edit_drag_start_y = None
        self.edit_current_main_shift = 0.0
        self.edit_current_phase_shift = 0.0

        debug_logger.log_draw("INIT", "BaseMotorDiagram initialized", "Base")

    def _get_pattern(self):
        from diagrams.patterns.registry import PatternRegistry
        pattern_id = json_manager.get_last_coil_pattern() or 'lap'
        return PatternRegistry.get(pattern_id)

    def _diagram_shift(self):
        if self.edit_mode_active:
            return self.edit_current_main_shift
        return json_manager.get_main_diagram_shift_y()

    def _phase_diagram_shift(self):
        if self.edit_mode_active:
            return self.edit_current_phase_shift
        return json_manager.get_phase_diagram_shift_y()

    def toggle_rotation(self):
        self.rotated = not self.rotated
        self.auto_fit()

    def clear_diagram(self):
        self.diagram_enabled = False
        self.redraw()

    def _collect_coil_segments(self, out_list, x_start, x_end,
                               color, line_width, y_vals, shift,
                               x_peak_world=None):
        y_offset = self.get_diagram_area_bottom()
        y_shifted = [y + shift + y_offset for y in y_vals]
        segments = self._wrap_coil_segments(x_start, x_end, y_shifted)

        for (segment_start, segment_end, segment_y_vals,
             is_wrapped) in segments:
            x1 = segment_start + X_SHIFT
            x2 = segment_end + X_SHIFT

            if len(segment_y_vals) == 4:
                points = [
                    (x1, segment_y_vals[0]),
                    (x1, segment_y_vals[1]),
                    (x2, segment_y_vals[2]),
                    (x2, segment_y_vals[3]),
                ]
            else:
                if x_peak_world is not None:
                    xc_base = x_peak_world
                    if is_wrapped:
                        xc_base = xc_base - self.MOTOR_all_slots
                    xc = xc_base + X_SHIFT
                else:
                    xc = x1 + (x2 - x1) * 0.5
                points = [
                    (x1, segment_y_vals[0]),
                    (x1, segment_y_vals[1]),
                    (xc, segment_y_vals[2]),
                    (x2, segment_y_vals[3]),
                    (x2, segment_y_vals[4]),
                ]

            cut_points = self._cut_coil_points(points)
            for i in range(len(cut_points) - 1):
                ax1, ay1 = cut_points[i]
                ax2, ay2 = cut_points[i + 1]
                if abs(ax2 - ax1) < 0.001 and abs(ay2 - ay1) < 0.001:
                    continue
                if self.rotated:
                    out_list.append((ay1, ax1, ay2, ax2, color, line_width))
                else:
                    out_list.append((ax1, ay1, ax2, ay2, color, line_width))

    def _draw_coil_segments(self, backends, x_start, x_end,
                            color, line_width, y_vals, shift,
                            x_peak_world=None):
        segs = []
        self._collect_coil_segments(
            segs, x_start, x_end, color, line_width,
            y_vals, shift, x_peak_world
        )
        for ax1, ay1, ax2, ay2, col, lw in segs:
            for backend in backends:
                backend.line(ax1, ay1, ax2, ay2, col, lw)

    def clear_caches(self):
        self.TABLE_last_hash = None
        self.TABLE_last_level = -1
        self._table_data_cache = None
        self.SLOT_last_level = -1
        self.SLOT_numbers_cache = {}
        self.SLOT_numbers_export_cache = None
        self._diagram_segments_cache = None
        self._diagram_segments_key = None

        for label in self.TABLE_labels:
            self.remove_widget(label)
        self.TABLE_labels = []
        self.TABLE_cells = []

        for label in self.SLOT_labels:
            self.remove_widget(label)
        self.SLOT_labels = []

        for label in self.PHASE_labels:
            self.remove_widget(label)
        self.PHASE_labels = []

        if self.MOTOR_NAME_label is not None:
            self.remove_widget(self.MOTOR_NAME_label)
            self.MOTOR_NAME_label = None

    def _wrap_coil_segments(self, coil_start, coil_end, y_values):
        return wrap_coil_segments(self, coil_start, coil_end, y_values)

    def _cut_coil_points(self, points):
        return cut_coil_points(self, points)

    def get_diagram_area_bottom(self):
        return self.GRID_y_min

    def get_diagram_area_top(self):
        return self.GRID_y_max

    def enter_edit_mode(self):
        _enter_edit_mode(self)

    def exit_edit_mode(self):
        _exit_edit_mode(self)

    def apply_edit_shifts(self):
        _apply_edit_shifts(self)

    def reset_edit_shifts(self):
        _reset_edit_shifts(self)

    def _get_edit_diamonds(self):
        return _get_edit_diamonds(self)

    def _draw_edit_diamonds(self):
        return _draw_edit_diamonds(self)

    def handle_edit_touch_down(self, touch):
        return _handle_edit_touch_down(self, touch)

    def handle_edit_touch_move(self, touch):
        return _handle_edit_touch_move(self, touch)

    def handle_edit_touch_up(self, touch):
        return _handle_edit_touch_up(self, touch)

    def _calculate_slot_numbers(self, level, is_export=False):
        return _calculate_slot_numbers(self, level, is_export)

    def _get_font_size_for_slot(self):
        return _get_font_size_for_slot(self)

    def _update_labels(self):
        if ENABLE_SLOT_NUMBERS:
            _update_slot_labels(self)
        if ENABLE_INFO_TABLE:
            _update_table_labels(self)
        _update_phase_labels(self)
        _update_motor_name_label(self)

    def _export_labels(self):
        _export_diagram_labels(self)

    def _rebuild_all(self):
        self._cancel_scheduled_rebuild()
        if self._canvas_initialized and not self._export_mode:
            self._light_redraw()
        else:
            super()._rebuild_all()

    def _rebuild_slot_labels(self):
        _rebuild_slot_labels(self)

    def _update_slot_labels(self):
        _update_slot_labels(self)

    def _ensure_slot_labels_visible(self):
        _ensure_slot_labels_visible(self)

    def _update_motor_name_label(self):
        _update_motor_name_label(self)

    def _get_motor_name_text(self):
        return _get_motor_name_text(self)

    def _update_phase_labels(self):
        _update_phase_labels(self)

    def _get_table_geometry(self):
        return _get_table_geometry(self)

    def _get_table_data(self):
        return _get_table_data(self)

    def _get_table_font_size(self, row_type):
        return _get_table_font_size(self, row_type)

    def _get_table_text_color(self, row_type):
        return _get_table_text_color(row_type)

    def _get_table_bg_color(self, row_type):
        return _get_table_bg_color(row_type)

    def _rebuild_table_labels(self):
        _rebuild_table_labels(self)

    def _update_table_labels(self):
        _update_table_labels(self)

    def draw_table(self):
        _draw_table(self)

    def _draw_table_lines(self):
        _draw_table_lines(self)

    def _export_table_text(self):
        _export_table_text(self)

    def redraw(self):
        self._cancel_scheduled_rebuild()
        self.clear_caches()
        self.canvas.clear()

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self.bg_rect = Rectangle(size=self.size, pos=self.pos)

        for name in self.layers.layers.keys():
            self.layers.set(name, InstructionGroup())

        self._update_cell_size()
        self.zoom_controller.sync()
        self._cached_viewport_bounds = self.get_viewport_world()

        with self.canvas:
            StencilPush()
            self._stencil_rect = Rectangle(pos=self.pos, size=self.size)
            StencilUse()
            for group in self.layers.all():
                self.canvas.add(group)
            StencilUnUse()
            StencilPop()

        self.layer_renderer.draw_paper_border()
        self.layer_renderer.draw_grid()
        self.draw_diagram()
        self.draw_table()
        self.layer_renderer.draw_connections()
        self._update_labels()
        self.layer_renderer.draw_overlay()
        self._draw_edit_diamonds()
        self._canvas_initialized = True

    def _light_redraw(self):
        for name in self.layers.layers.keys():
            existing = self.layers.get(name)
            if existing is not None:
                existing.clear()
            else:
                self.layers.set(name, InstructionGroup())

        if hasattr(self, 'bg_rect') and self.bg_rect is not None:
            self.bg_rect.size = self.size
            self.bg_rect.pos = self.pos

        self._update_cell_size()
        self.zoom_controller.sync()
        self._cached_viewport_bounds = self.get_viewport_world()

        self.layer_renderer.draw_paper_border()
        self.layer_renderer.draw_grid()
        self.draw_diagram()
        self.draw_table()
        self.layer_renderer.draw_connections()
        self._update_labels()
        self.layer_renderer.draw_overlay()
        self._draw_edit_diamonds()

    def get_viewport_world(self):
        from kivy.core.window import Window

        if self.width > 20 and self.height > 20:
            try:
                wx1, wy1 = self.to_window(self.x, self.y)
                wx2, wy2 = self.to_window(self.right, self.top)
            except Exception:
                wx1, wy1, wx2, wy2 = float(self.x), float(self.y), float(self.right), float(self.top)
        else:
            wx1, wy1, wx2, wy2 = 0.0, 0.0, float(Window.width), float(Window.height)

        wx1, wx2 = min(wx1, wx2), max(wx1, wx2)
        wy1, wy2 = min(wy1, wy2), max(wy1, wy2)

        m = 80
        wx1 -= m
        wy1 -= m
        wx2 += m
        wy2 += m

        corners = ((wx1, wy1), (wx2, wy1), (wx1, wy2), (wx2, wy2))
        world = []
        for sx, sy in corners:
            try:
                world.append(self.screen_to_world(sx, sy))
            except Exception:
                pass

        if not world:
            return (self.GRID_x_min, self.GRID_y_min,
                    self.GRID_x_max, self.GRID_y_max)

        xs = [c[0] for c in world]
        ys = [c[1] for c in world]
        return (min(xs), min(ys), max(xs), max(ys))

    def world_rect_visible(self, x1, y1, x2, y2):
        bounds = getattr(self, '_cached_viewport_bounds', None)
        if bounds is None:
            return True
        bx1, by1, bx2, by2 = bounds
        if max(x1, x2) < bx1 or min(x1, x2) > bx2:
            return False
        if max(y1, y2) < by1 or min(y1, y2) > by2:
            return False
        return True

    def restore_connections_from_project(self):
        _restore_connections_from_project(self)

    def reset_zoom_and_focus(self):
        self.SCREEN_offset_x = 0.0
        self.SCREEN_offset_y = 0.0
        self.auto_fit()

    def set_connection_mode(self, active):
        _set_connection_mode(self, active)

    def handle_connection_touch_down(self, touch):
        return _handle_connection_touch_down(self, touch)

    def connection_mode_active(self):
        return self.connection.active


BaseMotorCore = BaseMotorDiagram

__all__ = [
    'BaseMotorDiagram', 'BaseMotorCore',
    'get_speed', 'get_paper_dimensions',
]
