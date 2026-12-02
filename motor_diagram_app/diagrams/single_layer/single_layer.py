"""
================================================================================
File: diagrams/single_layer/single_layer.py
Purpose: Single Layer 3-phase motor winding diagram + 1-phase sample diagram
         with world-segment cache & viewport culling.
Version: 0.1.6
================================================================================
"""

import math

from diagrams.motor_common import BaseMotorDiagram
from services.json_manager import json_manager

from utils.constants import (
    X_SHIFT,
    MAIN_WINDING_SHIFT_SINGLE,
    PHASE_DIAGRAM_BASE_OFFSET_Y,
    COLOR_MAIN_WINDING,
    COLOR_PHASE_1,
    COLOR_PHASE_2,
    COLOR_PHASE_3,
    LINE_WIDTH_MAIN_DISPLAY,
    LINE_WIDTH_PHASE_1_DISPLAY,
    LINE_WIDTH_PHASE_2_DISPLAY,
    LINE_WIDTH_PHASE_3_DISPLAY,
    EXPORT_LINE_WIDTH_MAIN,
    EXPORT_LINE_WIDTH_PHASE_1,
    EXPORT_LINE_WIDTH_PHASE_2,
    EXPORT_LINE_WIDTH_PHASE_3,
)


class SingleLayerMotorDiagram(BaseMotorDiagram):

    def __init__(self, **kwargs):
        self.all_slots = 24
        self.poles = 2
        self.computed_coil_span_chained = 0
        self.computed_coil_span_concentric = 0
        self.coil_span_chained = 0
        self.coil_span_concentric = 0
        self._custom_coil_span_chained = None
        self._custom_coil_span_concentric = None
        self.custom_coils_per_pole = None
        self._phase_base_y = float(PHASE_DIAGRAM_BASE_OFFSET_Y)
        self._sample_base_y = 11.0
        super().__init__(**kwargs)

    def _compute_spans(self, all_slots, poles):
        slots_per_phase = all_slots / 3
        base_span = (all_slots - slots_per_phase) / poles
        coils_per_phase = slots_per_phase / 2
        coils_per_pole = coils_per_phase / poles
        auto_concentric = base_span + 1
        ref_coils = max(1, math.ceil(coils_per_pole))
        auto_chained = auto_concentric + (ref_coils - 1)
        return auto_chained, auto_concentric

    def _get_reference_coils_per_pole(self, distribution):
        positives = [int(v) for v in (distribution or []) if int(v) > 0]
        if positives:
            return max(positives)
        if self.all_slots > 0 and self.poles > 0:
            coils_per_pole = (self.all_slots / 6.0) / self.poles
            return max(1, math.ceil(coils_per_pole))
        return 1

    def _get_concentric_base_span(self, pattern_id, distribution=None):
        if pattern_id == 'concentric':
            if self._custom_coil_span_concentric is not None:
                return self._custom_coil_span_concentric
            return self.computed_coil_span_concentric
        if self._custom_coil_span_concentric is not None:
            return self._custom_coil_span_concentric
        if self._custom_coil_span_chained is not None:
            ref_coils = self._get_reference_coils_per_pole(distribution)
            return max(1.0, self._custom_coil_span_chained - max(0, ref_coils - 1))
        return self.computed_coil_span_concentric

    def _get_pole_coil_span(self, pattern_id, coils_in_pole, conc_base_span):
        if pattern_id == 'concentric':
            return conc_base_span
        return conc_base_span + max(0, int(coils_in_pole) - 1)

    def _get_active_coil_span(self, pattern_id, distribution=None):
        conc_base = self._get_concentric_base_span(pattern_id, distribution)
        if pattern_id == 'concentric':
            return conc_base
        ref_coils = self._get_reference_coils_per_pole(distribution)
        return self._get_pole_coil_span(pattern_id, ref_coils, conc_base)

    def get_main_diamond_base_y(self):
        return float(self._sample_base_y) + 2.0

    def set_parameters(self, all_slots, poles,
                       coil_span_chained=None, coil_span_concentric=None, **kwargs):
        self.cancel_pending_auto_fit()
        self.all_slots = all_slots
        self.poles = poles

        auto_chained, auto_concentric = self._compute_spans(all_slots, poles)
        self.computed_coil_span_chained = auto_chained
        self.computed_coil_span_concentric = auto_concentric

        self._custom_coil_span_chained = (
            float(coil_span_chained)
            if coil_span_chained is not None and float(coil_span_chained) > 0
            else None
        )
        self._custom_coil_span_concentric = (
            float(coil_span_concentric)
            if coil_span_concentric is not None and float(coil_span_concentric) > 0
            else None
        )

        self.coil_span_chained = (
            self._custom_coil_span_chained
            if self._custom_coil_span_chained is not None
            else auto_chained
        )
        self.coil_span_concentric = (
            self._custom_coil_span_concentric
            if self._custom_coil_span_concentric is not None
            else auto_concentric
        )

        pattern_id = json_manager.get_last_coil_pattern() or 'lap'
        dist_result = self._compute_coils_distribution()
        if dist_result[0] is not None:
            active_span = dist_result[1]
        else:
            active_span = self._get_active_coil_span(pattern_id)

        self.MOTOR_all_slots = all_slots
        self.MOTOR_coil_span = int(round(active_span))
        self.MOTOR_poles = poles

        self.connection.shift_y = self._diagram_shift()

        self._rebuild_grid_bounds()
        self._emit_wire_points()
        self.restore_connections_from_project()
        self.diagram_enabled = True
        self.zoom_controller.auto_fit()
        self.redraw()

    def load_custom_values(self):
        project_data = json_manager.project_data
        if not project_data:
            self.custom_coils_per_pole = None
            return
        values = project_data.get('coils_per_pole_values', None)
        if values and isinstance(values, list):
            filtered = [int(v) for v in values[:int(self.poles)]]
            if sum(filtered) > 0:
                self.custom_coils_per_pole = filtered
                return
        self.custom_coils_per_pole = None

    def _compute_coils_distribution(self):
        pattern = self._get_pattern()
        slots_per_phase = self.all_slots / 3
        coils_per_phase = slots_per_phase / 2
        coils_per_pole = coils_per_phase / self.poles

        self.load_custom_values()
        if self.custom_coils_per_pole:
            distribution = list(self.custom_coils_per_pole)
        else:
            coils_per_pole_int = int(coils_per_pole)
            if coils_per_pole_int < 1:
                return None, None, None
            distribution = [coils_per_pole_int] * int(self.poles)
        coil_span = self._get_active_coil_span(pattern.pattern_id, distribution)
        return distribution, coil_span, pattern

    def _get_pole_start(self, pole_index, distribution):
        pole_step = self.all_slots / self.poles
        n_ref = next((int(v) for v in (distribution or []) if int(v) > 0), 1)
        coils_in_pole = (
            int(distribution[pole_index])
            if distribution and pole_index < len(distribution)
            else n_ref
        )
        return 1.0 + pole_index * pole_step + (n_ref - coils_in_pole)

    def _compute_phase_slot_offsets(self):
        if self.all_slots <= 0 or self.poles <= 0:
            return (0.0, 0.0, 0.0)
        electrical_angle_per_slot = (360.0 * self.poles) / (2.0 * self.all_slots)
        if electrical_angle_per_slot <= 0:
            return (0.0, 0.0, 0.0)
        return (
            0.0,
            round(120.0 / electrical_angle_per_slot, 6),
            round(240.0 / electrical_angle_per_slot, 6),
        )

    def _get_raw_y_vals(self, pattern, coil_index, coils_in_pole, coil_span):
        y_vals = pattern.get_y_vals_single_layer(
            coil_index, coils_in_pole, coil_span
        )
        return [y - MAIN_WINDING_SHIFT_SINGLE for y in y_vals]

    def _compute_vertical_layout(self, distribution, conc_base_span, pattern):
        phase_base_y = float(PHASE_DIAGRAM_BASE_OFFSET_Y)
        raw_max_y = 0.0
        for coils_in_pole in (distribution or []):
            if coils_in_pole <= 0:
                continue
            pole_span = self._get_pole_coil_span(
                pattern.pattern_id, coils_in_pole, conc_base_span
            )
            for coil_index in range(coils_in_pole):
                raw_y = self._get_raw_y_vals(
                    pattern, coil_index, coils_in_pole, pole_span
                )
                if raw_y:
                    raw_max_y = max(raw_max_y, max(raw_y))

        phase_top = phase_base_y + raw_max_y
        sample_base_y = float(
            math.ceil(max(phase_top + 2.0, 1.5 * phase_top) - 1e-6)
        )
        self._phase_base_y = phase_base_y
        self._sample_base_y = sample_base_y
        return phase_base_y, sample_base_y

    def _normalize_coil_x(self, coil_start, coil_end, x_peak_world=None):
        all_slots = self.all_slots
        if all_slots <= 0:
            return coil_start, coil_end, x_peak_world
        boundary_high = all_slots + 0.5
        while coil_start > boundary_high:
            coil_start -= all_slots
            coil_end -= all_slots
            if x_peak_world is not None:
                x_peak_world -= all_slots
        while coil_end < 0.5:
            coil_start += all_slots
            coil_end += all_slots
            if x_peak_world is not None:
                x_peak_world += all_slots
        return coil_start, coil_end, x_peak_world

    def _emit_wire_points(self):
        prev_points = json_manager.get_last_wire_points() or []
        result = self._compute_coils_distribution()
        if result[0] is None:
            json_manager.set_last_wire_points([])
            return

        distribution, _active_span, pattern = result
        conc_base_span = self._get_concentric_base_span(pattern.pattern_id, distribution)
        _, sample_base_y = self._compute_vertical_layout(
            distribution, conc_base_span, pattern
        )
        y_offset = self.get_diagram_area_bottom()
        all_slots = self.all_slots
        boundary_high = all_slots + 0.5

        points = []
        seq = 1
        for pole_index in range(int(self.poles)):
            pole_start = self._get_pole_start(pole_index, distribution)
            coils_in_pole = distribution[pole_index]
            if coils_in_pole <= 0:
                continue
            pole_span = self._get_pole_coil_span(
                pattern.pattern_id, coils_in_pole, conc_base_span
            )
            for coil_index in range(coils_in_pole):
                coil_start, coil_end = pattern.get_coil_span_x(
                    pole_start, coil_index, coils_in_pole, pole_span
                )
                raw_y = self._get_raw_y_vals(
                    pattern, coil_index, coils_in_pole, pole_span
                )
                y_vals = [y + sample_base_y for y in raw_y]
                if coil_index == 0:
                    x_start = coil_start + X_SHIFT
                    while x_start > boundary_high:
                        x_start -= all_slots
                    while x_start < 0.5:
                        x_start += all_slots
                    points.append({
                        'id': f'N_s_{seq:03d}',
                        'label': 'P%d_s' % (pole_index + 1),
                        'pole': pole_index,
                        'type': 'start',
                        'x': x_start,
                        'y': y_vals[0] + y_offset,
                    })
                    seq += 1
                if coil_index == coils_in_pole - 1:
                    if pattern.pattern_id == 'concentric':
                        outer_coil_end = (pole_start + (coils_in_pole - 1) + pole_span)
                        x_end = outer_coil_end + X_SHIFT
                    else:
                        x_end = coil_end + X_SHIFT
                    while x_end > boundary_high:
                        x_end -= all_slots
                    while x_end < 0.5:
                        x_end += all_slots
                    points.append({
                        'id': f'N_s_{seq:03d}',
                        'label': 'P%d_e' % (pole_index + 1),
                        'pole': pole_index,
                        'type': 'end',
                        'x': x_end,
                        'y': y_vals[-1] + y_offset,
                    })
                    seq += 1

        if (
            prev_points
            and len(prev_points) == len(points)
            and prev_points[0].get('id') == points[0].get('id')
        ):
            delta_y = float(points[0]['y']) - float(prev_points[0].get('y', points[0]['y']))
            if abs(delta_y) > 1e-4:
                json_manager.shift_connection_y(delta_y)
                self.connection.shift_all_y(delta_y)

        json_manager.set_last_wire_points(points)
        json_manager.update_project_field('wire_points', points)

    def _build_world_segments(self, distribution, conc_base_span, pattern,
                              phase_base_y, sample_base_y,
                              shift_main, shift_phase, export_mode):
        if export_mode:
            lw_main = EXPORT_LINE_WIDTH_MAIN
            lw_p1 = EXPORT_LINE_WIDTH_PHASE_1
            lw_p2 = EXPORT_LINE_WIDTH_PHASE_2
            lw_p3 = EXPORT_LINE_WIDTH_PHASE_3
        else:
            lw_main = LINE_WIDTH_MAIN_DISPLAY
            lw_p1 = LINE_WIDTH_PHASE_1_DISPLAY
            lw_p2 = LINE_WIDTH_PHASE_2_DISPLAY
            lw_p3 = LINE_WIDTH_PHASE_3_DISPLAY

        segs = []

        def collect_winding(phase_offset, base_y, shift_y, color, lw):
            for pole_index in range(int(self.poles)):
                pole_start = self._get_pole_start(pole_index, distribution) + phase_offset
                coils_in_pole = distribution[pole_index]
                if coils_in_pole <= 0:
                    continue
                pole_span = self._get_pole_coil_span(
                    pattern.pattern_id, coils_in_pole, conc_base_span
                )

                x_peak_offset = None
                if (pattern.pattern_id == 'concentric' and
                        hasattr(pattern, 'get_x_peak_offset')):
                    x_peak_offset = pattern.get_x_peak_offset(
                        1, coils_in_pole, pole_span
                    )
                pole_x_peak = (
                    (pole_start + x_peak_offset)
                    if x_peak_offset is not None else None
                )

                for coil_index in range(coils_in_pole):
                    coil_start, coil_end = pattern.get_coil_span_x(
                        pole_start, coil_index, coils_in_pole, pole_span
                    )
                    coil_start, coil_end, x_peak_world = self._normalize_coil_x(
                        coil_start, coil_end, pole_x_peak
                    )
                    raw_y = self._get_raw_y_vals(
                        pattern, coil_index, coils_in_pole, pole_span
                    )
                    y_vals = [y + base_y for y in raw_y]
                    self._collect_coil_segments(
                        segs, coil_start, coil_end,
                        color, lw,
                        y_vals, shift_y, x_peak_world
                    )

        collect_winding(0.0, sample_base_y, shift_main, COLOR_MAIN_WINDING, lw_main)

        offset_p1, offset_p2, offset_p3 = self._compute_phase_slot_offsets()
        collect_winding(offset_p1, phase_base_y, shift_phase, COLOR_PHASE_1, lw_p1)
        collect_winding(offset_p2, phase_base_y, shift_phase, COLOR_PHASE_2, lw_p2)
        collect_winding(offset_p3, phase_base_y, shift_phase, COLOR_PHASE_3, lw_p3)
        return segs

    def draw_diagram(self):
        if not self.diagram_enabled or self.all_slots <= 0 or self.poles <= 0:
            return

        result = self._compute_coils_distribution()
        if result[0] is None:
            return

        distribution, active_span, pattern = result
        conc_base_span = self._get_concentric_base_span(pattern.pattern_id, distribution)
        phase_base_y, sample_base_y = self._compute_vertical_layout(
            distribution, conc_base_span, pattern
        )
        shift_main = self._diagram_shift()
        shift_phase = self._phase_diagram_shift()

        key = (
            self.all_slots, self.poles,
            tuple(distribution), active_span, conc_base_span,
            self._custom_coil_span_chained, self._custom_coil_span_concentric,
            pattern.pattern_id, phase_base_y, sample_base_y,
            shift_main, shift_phase,
            self.rotated, self.GRID_y_min, self._export_mode,
        )
        if key != self._diagram_segments_key or self._diagram_segments_cache is None:
            self._diagram_segments_cache = self._build_world_segments(
                distribution, conc_base_span, pattern,
                phase_base_y, sample_base_y,
                shift_main, shift_phase, self._export_mode,
            )
            self._diagram_segments_key = key

        if self._export_mode:
            backend = self.vector_backend
        else:
            from core.rendering.canvas_backend import CanvasBackend
            vp = getattr(self, '_cached_viewport_bounds', None)
            backend = CanvasBackend(
                self.layers.get('static_diagram'),
                self.world_to_screen,
                viewport_world=vp,
            )

        for ax1, ay1, ax2, ay2, col, lw in self._diagram_segments_cache:
            backend.line(ax1, ay1, ax2, ay2, col, lw)
