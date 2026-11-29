"""
================================================================================
File: core/rendering/canvas_backend.py
Purpose: Draws clipped/culled lines, coils & rects to a Kivy InstructionGroup
         with color deduplication so screen coords remain safe even at 100x zoom.
Version: 0.1.5
================================================================================
"""

from kivy.graphics import Color, Line, Rectangle


class CanvasBackend:

    def __init__(self, group, world_to_screen, viewport_world=None):
        self.group = group
        self.world_to_screen = world_to_screen
        self.viewport_world = viewport_world
        self._last_color = None

    def clear(self):
        self._last_color = None

    def is_ready(self):
        return True

    def _set_color(self, color):
        c = tuple(color)
        if c != self._last_color:
            self._last_color = c
            self.group.add(Color(*c))

    def _clip_line(self, x1, y1, x2, y2):
        vp = self.viewport_world
        if vp is None:
            return x1, y1, x2, y2
        vx1, vy1, vx2, vy2 = vp
        dx = x2 - x1
        dy = y2 - y1
        t0 = 0.0
        t1 = 1.0
        for p, q in (
            (-dx, x1 - vx1),
            (dx, vx2 - x1),
            (-dy, y1 - vy1),
            (dy, vy2 - y1),
        ):
            if p == 0.0:
                if q < 0.0:
                    return None
            else:
                r = q / p
                if p < 0.0:
                    if r > t1:
                        return None
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        return None
                    if r < t1:
                        t1 = r
        return (x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy)

    def line(self, x1, y1, x2, y2, color, width=1):
        clipped = self._clip_line(x1, y1, x2, y2)
        if clipped is None:
            return
        cx1, cy1, cx2, cy2 = clipped
        sx1, sy1 = self.world_to_screen(cx1, cy1)
        sx2, sy2 = self.world_to_screen(cx2, cy2)
        self._set_color(color)
        self.group.add(Line(points=[sx1, sy1, sx2, sy2], width=width))

    def coil(self, x_start, x_end, y_vals, color, width=2):
        if len(y_vals) < 4:
            return
        xc = x_start + (x_end - x_start) * 0.5
        if len(y_vals) == 4:
            pts = (
                (x_start, y_vals[0], x_start, y_vals[1]),
                (x_start, y_vals[1], x_end, y_vals[2]),
                (x_end, y_vals[2], x_end, y_vals[3]),
            )
        else:
            pts = (
                (x_start, y_vals[0], x_start, y_vals[1]),
                (x_start, y_vals[1], xc, y_vals[2]),
                (xc, y_vals[2], x_end, y_vals[3]),
                (x_end, y_vals[3], x_end, y_vals[4]),
            )
        for (ax1, ay1, ax2, ay2) in pts:
            self.line(ax1, ay1, ax2, ay2, color, width)

    def rect(self, x, y, w, h, color, filled=True):
        rx1 = min(x, x + w)
        rx2 = max(x, x + w)
        ry1 = min(y, y + h)
        ry2 = max(y, y + h)

        vp = self.viewport_world
        if vp is not None:
            vx1, vy1, vx2, vy2 = vp
            if rx2 < vx1 or rx1 > vx2 or ry2 < vy1 or ry1 > vy2:
                return
            if not filled:
                self.line(rx1, ry1, rx2, ry1, color, 1)
                self.line(rx2, ry1, rx2, ry2, color, 1)
                self.line(rx2, ry2, rx1, ry2, color, 1)
                self.line(rx1, ry2, rx1, ry1, color, 1)
                return
            rx1 = max(rx1, vx1)
            rx2 = min(rx2, vx2)
            ry1 = max(ry1, vy1)
            ry2 = min(ry2, vy2)

        sx, sy = self.world_to_screen(rx1, ry1)
        sx2, sy2 = self.world_to_screen(rx2, ry2)
        self._set_color(color)
        if filled:
            self.group.add(Rectangle(
                pos=(min(sx, sx2), min(sy, sy2)),
                size=(abs(sx2 - sx), abs(sy2 - sy))
            ))
        else:
            pts = [sx, sy, sx2, sy, sx2, sy2, sx, sy2, sx, sy]
            self.group.add(Line(points=pts, width=1))

    def text(self, *args, **kwargs):
        pass

    def image(self, *args, **kwargs):
        pass

    def set_view_state(self, *args, **kwargs):
        pass

    def save(self, *args, **kwargs):
        return False
