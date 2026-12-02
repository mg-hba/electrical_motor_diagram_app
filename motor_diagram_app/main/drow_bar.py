from kivy.clock import Clock
from kivy.graphics import (
    Color,
    Line,
    Rectangle,
    StencilPop,
    StencilPush,
    StencilUnUse,
    StencilUse,
)
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

TOOL_BAR_STATE_KEY = "main_tool_bar"


class _ClippedDiagramContainer(FloatLayout):
    """Stencil-clipped diagram host that syncs its child widget synchronously."""

    def __init__(self, **kwargs):
        super().__init__(size_hint=(None, None), **kwargs)
        with self.canvas.before:
            StencilPush()
            self._stencil_rect = Rectangle(pos=self.pos, size=self.size)
            StencilUse()
        with self.canvas.after:
            StencilUnUse()
            StencilPop()
        self.bind(pos=self._sync_bounds, size=self._sync_bounds)

    def _sync_bounds(self, *_args):
        self._stencil_rect.pos = self.pos
        self._stencil_rect.size = self.size
        for child in self.children:
            child.pos = self.pos
            child.size = self.size


class VerticalSplitter(Widget):
    """Thin faint vertical divider with bold contrasting grip handle aligned at BOTTOM."""

    def __init__(
        self,
        on_drag_x,
        on_drag_start=None,
        on_drag_end=None,
        grip_color=(0.14, 0.26, 0.42, 1.0),
        line_color=(0.72, 0.78, 0.86, 0.85),
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.width = dp(2)
        self._dragging = False
        self._last_x = 0.0
        self._on_drag_start = on_drag_start
        self._on_drag_x = on_drag_x
        self._on_drag_end = on_drag_end

        with self.canvas.after:
            Color(*line_color)
            self._hairline = Line(points=[0, 0, 0, 0], width=dp(1.2))
            Color(*grip_color)
            self._v_handle = Line(points=[0, 0, 0, 0], width=dp(3.4), cap="round")

        self.bind(pos=self._sync, size=self._sync)

    def _hit_test(self, pos):
        pad_x = dp(14)
        return (self.x - pad_x <= pos[0] <= self.right + pad_x) and (
            self.y <= pos[1] <= self.top
        )

    def _sync(self, *_args):
        cx = self.x + self.width * 0.5
        self._hairline.points = [cx, self.y, cx, self.top]
        handle_h = min(dp(44), max(dp(18), self.height * 0.14))
        inset_y = dp(6)
        y1 = self.y + inset_y
        y2 = min(self.top - inset_y, y1 + handle_h)
        self._v_handle.points = [cx, y1, cx, y2]

    def on_touch_down(self, touch):
        if self._hit_test(touch.pos):
            touch.grab(self)
            self._dragging = True
            self._last_x = touch.x
            if self._on_drag_start:
                self._on_drag_start()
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
    """layout_bar pane hosting the clipped diagram layout."""

    def __init__(self, app=None, bg_color=(0.96, 0.98, 1.00, 1.0), **kwargs):
        super().__init__(size_hint=(1, 1), **kwargs)
        self.app = app
        self._winding_widget = None

        with self.canvas.before:
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)

        self.layout_container = _ClippedDiagramContainer()
        self.add_widget(self.layout_container)

        self.bind(pos=self._layout_drow, size=self._layout_drow)
        Clock.schedule_once(lambda _dt: self._layout_drow(), 0)

    @property
    def winding_widget(self):
        return self._winding_widget

    def set_diagram_widget(self, widget):
        self.layout_container.clear_widgets()
        self._winding_widget = widget
        if widget is not None:
            widget.size_hint = (None, None)
            self.layout_container.add_widget(widget)
            self._layout_drow()
            Clock.schedule_once(lambda _dt: self._fit_diagram(), 0.05)

    def _fit_diagram(self):
        if self._winding_widget is not None and hasattr(self._winding_widget, "auto_fit"):
            if self._winding_widget.width > 20 and self._winding_widget.height > 20:
                self._winding_widget.auto_fit()

    def _layout_drow(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self.layout_container.pos = self.pos
        self.layout_container.size = (max(1.0, float(self.width)), max(1.0, float(self.height)))
