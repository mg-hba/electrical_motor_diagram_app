from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

from main.tool_bar import ToolBarSection
from ui.form_builder import FormStateStore

TOOL_BAR_STATE_KEY = "main_tool_bar"


class VerticalSplitter(Widget):
    """Vertical splitter between tool_bar and diagram layout pane with easy touch hit area."""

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


class DrowBarSection(FloatLayout):
    """layout_bar pane: persisted tool_bar palette on the left, live diagram layout on the right."""

    MIN_TOOL_W = dp(56)

    def __init__(self, app=None, bg_color=(0.94, 0.96, 0.98, 1.0), **kwargs):
        super().__init__(size_hint=(1, 1), **kwargs)
        self.app = app
        self._winding_widget = None

        saved = FormStateStore.load_all().get(TOOL_BAR_STATE_KEY, {})
        self._tool_ratio = float(saved.get("tool_ratio", 0.14))

        with self.canvas.before:
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)

        self.layout_container = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            padding=0,
            spacing=0,
        )

        self._tool_context = {
            "app": app,
            "drow_section": self,
            "layout_container": self.layout_container,
        }
        self.tool_bar = ToolBarSection(context=self._tool_context)
        self.splitter = VerticalSplitter(
            on_drag_x=self._on_splitter_drag,
            on_drag_end=self._save_tool_ratio,
        )

        self.add_widget(self.tool_bar)
        self.add_widget(self.splitter)
        self.add_widget(self.layout_container)

        self.bind(pos=self._layout_drow, size=self._layout_drow)
        Clock.schedule_once(lambda _dt: self._layout_drow(), 0)
        Clock.schedule_once(lambda _dt: self._layout_drow(), 0.1)

    @property
    def winding_widget(self):
        return self._winding_widget

    def set_diagram_widget(self, widget):
        self.layout_container.clear_widgets()
        self._winding_widget = widget
        if widget is not None:
            widget.size_hint = (1, 1)
            self.layout_container.add_widget(widget)
            self._layout_drow()
            Clock.schedule_once(lambda _dt: self._fit_diagram(), 0.05)

    def _fit_diagram(self):
        if self._winding_widget is not None and hasattr(self._winding_widget, "auto_fit"):
            if self._winding_widget.width > 20 and self._winding_widget.height > 20:
                self._winding_widget.auto_fit()

    def _save_tool_ratio(self):
        total_w = float(self.width)
        if total_w <= 1.0:
            return
        self._tool_ratio = max(0.05, min(0.60, self.tool_bar.width / total_w))
        FormStateStore.save_dict(
            TOOL_BAR_STATE_KEY,
            {"tool_ratio": round(float(self._tool_ratio), 6)},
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
        min_w = min(self.MIN_TOOL_W, w * 0.30)
        max_w = max(min_w, w - sp_w - dp(40))
        tool_w = min(max(min_w, w * self._tool_ratio), max_w)

        self.tool_bar.pos = (self.x, self.y)
        self.tool_bar.size = (tool_w, h)

        self.splitter.pos = (self.x + tool_w, self.y)
        self.splitter.size = (sp_w, h)

        layout_x = self.x + tool_w + sp_w
        layout_w = max(dp(20), w - tool_w - sp_w)
        self.layout_container.pos = (layout_x, self.y)
        self.layout_container.size = (layout_w, h)
