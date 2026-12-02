"""
================================================================================
File: diagrams/base/touch_handler.py
Purpose: Central touch dispatcher with frame-coalesced move redraws.
Version: 0.1.5
================================================================================
"""

import time


class TouchHandler:

    def __init__(self, diagram):
        self.diagram = diagram
        self._last_tap_time = 0
        self._last_tap_pos = (0, 0)
        self._double_tap_threshold = 0.35
        self._double_tap_distance = 40

    def on_touch_down(self, touch):
        d = self.diagram
        if not d.collide_point(*touch.pos):
            return False

        if self._is_double_tap(touch):
            if d.connection_mode_active():
                d.connection.clear_selection()
                d._rebuild_all()
            self._last_tap_time = 0
            return True

        d._touch_on_point = False

        if d.edit_mode_active:
            if d.handle_edit_touch_down(touch):
                return True

        zc = d.zoom_controller
        if zc.zoom_box_active:
            zc.zoom_box_start = touch.pos
            zc.zoom_box_current = touch.pos
            d._rebuild_overlay()
            return True

        if d.connection_mode_active():
            wx_raw, wy_raw = d.screen_to_world(*touch.pos)
            shift = getattr(d.connection, 'shift_y', 0.0)
            wx = wx_raw
            wy = wy_raw - shift

            if d.connection.pencil_mode:
                d._pencil_start = (wx, wy)
                d._pencil_current = (wx, wy)
                d._rebuild_overlay()
                return True

            if d.connection.select_box_mode:
                d._box_start = (wx, wy)
                d._box_current = (wx, wy)
                d._rebuild_overlay()
                return True

            hit = d.connection.handle_touch_down_world(
                wx, wy, d.SCREEN_scale, d.GRID_cell_size_px
            )
            if hit is not None:
                _kind, obj = hit
                if getattr(obj, 'is_movable', False):
                    d._drag_target = obj
                    d._drag_start_world = (wx, wy)
                    d._touch_on_point = True
                    return True
                else:
                    d.connection.apply_hit(hit)
                    d._rebuild_all()
                    return True

        d.zoom_controller._touch_on_point = d._touch_on_point
        d.zoom_controller.on_touch_down(touch)
        return True

    def on_touch_move(self, touch):
        d = self.diagram
        zc = d.zoom_controller

        if d.edit_mode_active and d.edit_drag_target is not None:
            d.handle_edit_touch_move(touch)
            return True

        if zc.zoom_box_active and zc.zoom_box_start is not None:
            zc.zoom_box_current = touch.pos
            d._rebuild_overlay()
            return True

        if d._drag_target is not None:
            wx_raw, wy_raw = d.screen_to_world(*touch.pos)
            shift = getattr(d.connection, 'shift_y', 0.0)
            d.connection.move_point(d._drag_target, round(wx_raw),
                                     round(wy_raw - shift))
            d.schedule_rebuild()
            return True

        if d._pencil_start is not None:
            wx_raw, wy_raw = d.screen_to_world(*touch.pos)
            shift = getattr(d.connection, 'shift_y', 0.0)
            d._pencil_current = (wx_raw, wy_raw - shift)
            d.zoom_controller.sync()
            d._rebuild_overlay()
            return True

        if d._box_start is not None:
            wx_raw, wy_raw = d.screen_to_world(*touch.pos)
            shift = getattr(d.connection, 'shift_y', 0.0)
            d._box_current = (wx_raw, wy_raw - shift)
            d.zoom_controller.sync()
            d._rebuild_overlay()
            return True

        if touch in zc.touch_list:
            if zc.on_touch_move(touch):
                d.schedule_rebuild()
            return True
        return False

    def on_touch_up(self, touch):
        d = self.diagram
        zc = d.zoom_controller

        if d.edit_mode_active:
            if d.handle_edit_touch_up(touch):
                return True

        if zc.zoom_box_active and zc.zoom_box_start is not None:
            if zc.zoom_box_current is not None:
                x1, y1 = zc.zoom_box_start
                x2, y2 = zc.zoom_box_current
                zc.apply_zoom_box(x1, y1, x2, y2)
            zc.zoom_box_start = None
            zc.zoom_box_current = None
            d._rebuild_all()
            return True

        if d._drag_target is not None:
            d._drag_target = None
            d._drag_start_world = None
            d._rebuild_all()
            return True

        if d._pencil_start is not None:
            x1, y1 = d._pencil_start
            if d._pencil_current is not None:
                x2, y2 = d._pencil_current
                res = d.connection.draw_pencil_line(x1, y1, x2, y2)
                if isinstance(res, list) and res:
                    from kivy.app import App
                    from services import connection_service
                    connection_service.show_conflict_form(App.get_running_app(), res)
                elif res is None:
                    err = d.connection.get_last_error()
                    if err:
                        from ui.notifications import show_error
                        show_error(err, 3)
            d._pencil_start = None
            d._pencil_current = None
            d._rebuild_all()
            return True

        if d._box_start is not None:
            if d._box_current is not None:
                x1, y1 = d._box_start
                x2, y2 = d._box_current
                if abs(x2 - x1) > 0.5 or abs(y2 - y1) > 0.5:
                    d.connection.apply_box_select(x1, y1, x2, y2)
            d._box_start = None
            d._box_current = None
            d._rebuild_all()
            return True

        if touch in zc.touch_list:
            was_moving = getattr(d, '_rebuild_event', None) is not None
            zc.on_touch_up(touch)
            if was_moving:
                d._rebuild_all()
            return True
        return False

    def _is_double_tap(self, touch):
        now = time.time()
        dt = now - self._last_tap_time
        dx = abs(touch.pos[0] - self._last_tap_pos[0])
        dy = abs(touch.pos[1] - self._last_tap_pos[1])
        is_double = (
            dt < self._double_tap_threshold and
            dx < self._double_tap_distance and
            dy < self._double_tap_distance
        )
        self._last_tap_time = now
        self._last_tap_pos = touch.pos
        return is_double
