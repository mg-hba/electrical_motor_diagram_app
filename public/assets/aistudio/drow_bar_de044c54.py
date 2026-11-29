from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

from main.tool_bar import ToolBarSection
from ui.form_builder import FormStateStore

TOOL_BAR_STATE_KEY = "main_tool_bar"


class VerticalSplitter(Widget):
    """Vertical splitter between tool_bar and A4 sheet with easy touch hit area."""

    def __init__(self, on_drag_x, on_drag_end=None, grip_color=(0.14, 0.26, 0.42, 1.0), **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, 1)
        self.width = dp(10)
        self._dragging = False
        self._last_x = 0.0
        self._on_drag_x = on_drag_x
        self._on_drag_end = on_drag_end

        with self.canvas.before:
            Color(0.80, 0.84, 0.90, 1.0)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(*grip_color)
            self._v_line = Line(points=[0, 0, 0, 0], width=dp(2.0))

        self.bind(pos=self._sync, size=self._sync)

    def _hit_test(self, pos):
        pad_x = dp(12)
        return (self.x - pad_x <= pos[0] <= self.right + pad_x) and (
            self.y <= pos[1] <= self.top
        )

    def _sync(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size
        cx = self.x + self.width * 0.5
        cy = self.y + self.height * 0.5
        half_h = min(dp(28), self.height * 0.25)
        self._v_line.points = [cx, cy - half_h, cx, cy + half_h]

    def on_touch_down(self, touch):
        if self._hit_test(touch.pos):
            touch.grab(self)
            self._dragging = True
            self._last_x = touch.x
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self and self._dragging:
            dx = touch.x - self._last_x
            self._last_x = touch.x
            if self._on_drag_x:
                self._on_drag_x(dx)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self._dragging = False
            if self._on_drag_end:
                self._on_drag_end()
            return True
        return super().on_touch_up(touch)


class A4GridSheet(Widget):
    """A4 grid sheet supporting portrait and landscape orientations for automated drawing."""

    PORTRAIT_RATIO = 210.0 / 297.0
    LANDSCAPE_RATIO = 297.0 / 210.0

    def __init__(self, orientation="portrait", **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.orientation = orientation if orientation in ("portrait", "landscape") else "portrait"
        self._sheet_rect_coords = (0.0, 0.0, 0.0, 0.0)

        with self.canvas.before:
            Color(1.0, 1.0, 1.0, 1.0)
            self._paper_rect = Rectangle(pos=(0, 0), size=(0, 0))
            Color(0.84, 0.88, 0.93, 1.0)
            self._grid_lines = []
            Color(0.20, 0.35, 0.58, 1.0)
            self._border_line = Line(rectangle=(0, 0, 0, 0), width=dp(1.5))

        with self.canvas:
            Color(0.10, 0.34, 0.68, 1.0)
            self._auto_canvas_group = []

    def set_orientation(self, orientation):
        if orientation in ("portrait", "landscape") and orientation != self.orientation:
            self.orientation = orientation
            x, y, w, h = self.x, self.y, self.width, self.height
            if w > 0 and h > 0:
                self.update_sheet_bounds(x, y, w, h)

    def clear_auto_drawings(self):
        for instr in self._auto_canvas_group:
            if instr in self.canvas.children:
                self.canvas.remove(instr)
        self._auto_canvas_group.clear()

    def draw_auto_line(self, p1, p2, color=(0.10, 0.34, 0.68, 1.0), width_dp=2.0):
        with self.canvas:
            c = Color(*color)
            line = Line(points=[p1[0], p1[1], p2[0], p2[1]], width=dp(width_dp))
            self._auto_canvas_group.extend([c, line])
        return line

    def update_sheet_bounds(self, area_x, area_y, area_w, area_h):
        pad = dp(6)
        avail_w = max(dp(32), area_w - pad * 2)
        avail_h = max(dp(32), area_h - pad * 2)
        target_ratio = self.PORTRAIT_RATIO if self.orientation == "portrait" else self.LANDSCAPE_RATIO

        if avail_w / max(1.0, avail_h) > target_ratio:
            sheet_h = avail_h
            sheet_w = sheet_h * target_ratio
        else:
            sheet_w = avail_w
            sheet_h = sheet_w / target_ratio

        sheet_x = area_x + (area_w - sheet_w) * 0.5
        sheet_y = area_y + (area_h - sheet_h) * 0.5

        self.pos = (area_x, area_y)
        self.size = (area_w, area_h)
        self._sheet_rect_coords = (sheet_x, sheet_y, sheet_w, sheet_h)
        self._rebuild_grid(sheet_x, sheet_y, sheet_w, sheet_h)

    def _rebuild_grid(self, x, y, w, h):
        self._paper_rect.pos = (x, y)
        self._paper_rect.size = (w, h)
        self._border_line.rectangle = (x, y, w, h)

        for instr in self._grid_lines:
            if instr in self.canvas.before.children:
                self.canvas.before.remove(instr)
        self._grid_lines.clear()

        step = dp(14)
        if step <= 2 or w <= step or h <= step:
            return

        with self.canvas.before:
            c = Color(0.85, 0.89, 0.94, 1.0)
            self._grid_lines.append(c)
            gx = x + step
            while gx < x + w:
                self._grid_lines.append(Line(points=[gx, y, gx, y + h], width=1))
                gx += step
            gy = y + step
            while gy < y + h:
                self._grid_lines.append(Line(points=[x, gy, x + w, gy], width=1))
                gy += step


class DrowBarSection(FloatLayout):
    """Drawing pane with persisted tool_bar ratio, vertical splitter, and A4 sheet."""

    MIN_TOOL_W = dp(32)

    def __init__(self, bg_color=(0.94, 0.96, 0.98, 1.0), **kwargs):
        super().__init__(size_hint=(1, 1), **kwargs)
        saved = FormStateStore.load_all().get(TOOL_BAR_STATE_KEY, {})
        self._tool_ratio = float(saved.get("tool_ratio", 0.10))
        sheet_orient = saved.get("a4_orientation", "portrait")

        with self.canvas.before:
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)

        self.tool_bar = ToolBarSection()
        self.splitter = VerticalSplitter(
            on_drag_x=self._on_splitter_drag,
            on_drag_end=self._save_tool_ratio,
        )
        self.a4_sheet = A4GridSheet(orientation=sheet_orient)

        self.add_widget(self.tool_bar)
        self.add_widget(self.splitter)
        self.add_widget(self.a4_sheet)

        self.bind(pos=self._layout_drow, size=self._layout_drow)
        Clock.schedule_once(lambda _dt: self._layout_drow(), 0)
        Clock.schedule_once(lambda _dt: self._layout_drow(), 0.1)

    def _save_tool_ratio(self):
        total_w = float(self.width)
        if total_w <= 1.0:
            return
        self._tool_ratio = max(0.02, min(0.60, self.tool_bar.width / total_w))
        FormStateStore.save_dict(
            TOOL_BAR_STATE_KEY,
            {
                "tool_ratio": round(float(self._tool_ratio), 6),
                "a4_orientation": self.a4_sheet.orientation,
            },
        )

    def _on_splitter_drag(self, dx):
        total_w = float(self.width)
        if total_w <= 1.0:
            return
        max_tool_w = max(self.MIN_TOOL_W, total_w * 0.60)
        new_tool_w = min(max(self.tool_bar.width + dx, self.MIN_TOOL_W), max_tool_w)
        self._tool_ratio = new_tool_w / total_w
        self._layout_drow()

    def _layout_drow(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size
        w, h = float(self.width), float(self.height)
        if w <= 1.0 or h <= 1.0:
            return

        sp_w = self.splitter.width
        min_w = min(self.MIN_TOOL_W, w * 0.25)
        max_w = max(min_w, w - sp_w - dp(32))
        tool_w = min(max(min_w, w * self._tool_ratio), max_w)

        self.tool_bar.pos = (self.x, self.y)
        self.tool_bar.size = (tool_w, h)

        self.splitter.pos = (self.x + tool_w, self.y)
        self.splitter.size = (sp_w, h)

        sheet_x = self.x + tool_w + sp_w
        sheet_w = max(dp(20), w - tool_w - sp_w)
        self.a4_sheet.update_sheet_bounds(sheet_x, self.y, sheet_w, h)
