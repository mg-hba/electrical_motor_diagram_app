import time

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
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

from main.action_bar import ActionBarSection
from main.comment_bar import CommentBarSection
from main.drow_bar import DrowBarSection, TOOL_BAR_STATE_KEY, VerticalSplitter
from main.tool_bar import ToolBarSection
from ui.form_builder import FormConfig, FormStateStore, FormType, create_form, form_manager
from utils.theme import Theme

ACTION_BAR_BG = (0.76, 0.88, 0.99, 1.0)
DROW_BAR_BG = (0.96, 0.98, 1.00, 1.0)
COMMENT_BAR_BG = (0.97, 0.86, 0.62, 1.0)
TOOL_BAR_BG = (0.88, 0.91, 0.95, 1.0)
BARS_STATE_KEY = "main_body_bars"


class LeftEdgeGripBar(Widget):
    """Thin faint horizontal divider with bold contrasting grip handle aligned to LEFT edge."""

    def __init__(
        self,
        on_drag_y,
        on_drag_start=None,
        on_drag_end=None,
        grip_color=(0.14, 0.26, 0.42, 1.0),
        line_color=(0.72, 0.78, 0.86, 0.85),
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.height = dp(2)
        self._dragging = False
        self._last_y = 0.0
        self._on_drag_start = on_drag_start
        self._on_drag_y = on_drag_y
        self._on_drag_end = on_drag_end

        with self.canvas.after:
            Color(*line_color)
            self._hairline = Line(points=[0, 0, 0, 0], width=dp(1.2))
            Color(*grip_color)
            self._grip = Line(points=[0, 0, 0, 0], width=dp(3.4), cap="round")

        self.bind(pos=self._sync, size=self._sync)

    def _hit_test(self, pos):
        pad_y = dp(12)
        return (self.x <= pos[0] <= self.right) and (self.y - pad_y <= pos[1] <= self.top + pad_y)

    def _sync(self, *_args):
        cy = self.y + self.height * 0.5
        self._hairline.points = [self.x, cy, self.right, cy]
        grip_w = min(dp(48), max(dp(20), self.width * 0.16))
        inset_x = dp(8)
        x1 = self.x + inset_x
        x2 = min(self.right - inset_x, x1 + grip_w)
        self._grip.points = [x1, cy, x2, cy]

    def on_touch_down(self, touch):
        if self._hit_test(touch.pos):
            touch.grab(self)
            self._dragging = True
            self._last_y = touch.y
            if self._on_drag_start:
                self._on_drag_start()
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self and self._dragging:
            dy = touch.y - self._last_y
            self._last_y = touch.y
            if self._on_drag_y:
                self._on_drag_y(dy)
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


class MainPaneWrapper(FloatLayout):
    """Stencil-clipped zero-gap pane wrapper with synchronous child sizing."""

    def __init__(self, bg_color, **kwargs):
        super().__init__(size_hint=(None, None), **kwargs)
        with self.canvas.before:
            StencilPush()
            self._stencil_rect = Rectangle(pos=self.pos, size=self.size)
            StencilUse()
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        with self.canvas.after:
            StencilUnUse()
            StencilPop()

        self.slot = FloatLayout(size_hint=(None, None))
        self.add_widget(self.slot)
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_args):
        self._stencil_rect.pos = self.pos
        self._stencil_rect.size = self.size
        self._bg.pos = self.pos
        self._bg.size = self.size
        self.slot.pos = self.pos
        self.slot.size = self.size
        for child in self.slot.children:
            child.pos = self.slot.pos
            child.size = self.slot.size


class MainBodyStack(FloatLayout):
    """Left full-height tool_bar + right vertical stack (comment_bar -> layout_bar -> action_bar)."""

    MIN_TOOL_W = dp(56)
    MAX_TOOL_RATIO = 0.20
    MIN_ACTION_H = dp(48)
    MAX_ACTION_RATIO = 0.25
    MIN_DROW_H = dp(90)
    MIN_COMMENT_H = dp(CommentBarSection.MIN_LINE_HEIGHT_DP)
    MAX_COMMENT_RATIO = 0.25
    DRAG_REFRESH_INTERVAL = 0.10  # Max 10 FPS during handle drag

    def __init__(self, workspace, form_window, app=None, **kwargs):
        super().__init__(size_hint=(1, 1), **kwargs)
        saved_bars = FormStateStore.load_all().get(BARS_STATE_KEY, {})
        self._act_r = max(0.05, min(self.MAX_ACTION_RATIO, float(saved_bars.get("action_ratio", 0.11))))
        self._com_r = max(0.03, min(self.MAX_COMMENT_RATIO, float(saved_bars.get("comment_ratio", 0.06))))
        self._drow_r = max(0.10, 1.0 - self._act_r - self._com_r)

        saved_tool = FormStateStore.load_all().get(TOOL_BAR_STATE_KEY, {})
        self._tool_ratio = max(0.05, min(self.MAX_TOOL_RATIO, float(saved_tool.get("tool_ratio", 0.14))))

        self._drag_layout_ev = None
        self._last_drag_layout_ts = 0.0

        self.tool_pane = MainPaneWrapper(bg_color=TOOL_BAR_BG)
        self.action_pane = MainPaneWrapper(bg_color=ACTION_BAR_BG)
        self.drow_pane = MainPaneWrapper(bg_color=DROW_BAR_BG)
        self.comment_pane = MainPaneWrapper(bg_color=COMMENT_BAR_BG)

        self.action_section = ActionBarSection(workspace=workspace, parent_form=form_window, app=app)
        self.drow_section = DrowBarSection(app=app, bg_color=DROW_BAR_BG)
        self.comment_section = CommentBarSection(
            text="Ready — Load or create a motor project", bg_color=COMMENT_BAR_BG
        )

        self._tool_context = {
            "app": app,
            "drow_section": self.drow_section,
            "layout_container": self.drow_section.layout_container,
        }
        self.tool_bar = ToolBarSection(context=self._tool_context, bg_color=TOOL_BAR_BG)

        self.tool_bar.size_hint = (None, None)
        self.action_section.size_hint = (None, None)
        self.drow_section.size_hint = (None, None)
        self.comment_section.size_hint = (None, None)

        self.tool_pane.slot.add_widget(self.tool_bar)
        self.action_pane.slot.add_widget(self.action_section)
        self.drow_pane.slot.add_widget(self.drow_section)
        self.comment_pane.slot.add_widget(self.comment_section)

        self.tool_splitter = VerticalSplitter(
            on_drag_start=self._on_grip_drag_start,
            on_drag_x=self._on_tool_drag,
            on_drag_end=self._on_grip_drag_end,
        )
        self.comment_grip = LeftEdgeGripBar(
            on_drag_start=self._on_grip_drag_start,
            on_drag_y=self._on_comment_drag,
            on_drag_end=self._on_grip_drag_end,
        )
        self.action_grip = LeftEdgeGripBar(
            on_drag_start=self._on_grip_drag_start,
            on_drag_y=self._on_action_drag,
            on_drag_end=self._on_grip_drag_end,
        )

        # Keep drow_pane lowest and all divider handles topmost in z-order and touch priority
        self.add_widget(self.drow_pane)
        self.add_widget(self.comment_pane)
        self.add_widget(self.action_pane)
        self.add_widget(self.tool_pane)
        self.add_widget(self.comment_grip)
        self.add_widget(self.action_grip)
        self.add_widget(self.tool_splitter)

        self.bind(pos=self._recompute_layout, size=self._recompute_layout)
        Clock.schedule_once(lambda _dt: self._recompute_layout(), 0)
        Clock.schedule_once(lambda _dt: self._recompute_layout(), 0.1)

    def _get_winding_widget(self):
        return getattr(self.drow_section, "winding_widget", None)

    def _save_ratios(self):
        total_h = max(1.0, float(self.height))
        total_w = max(1.0, float(self.width))
        act_total = self.action_pane.height + float(self.action_grip.height)
        drow_total = self.drow_pane.height + float(self.comment_grip.height)
        self._act_r = min(self.MAX_ACTION_RATIO, act_total / total_h)
        self._com_r = min(self.MAX_COMMENT_RATIO, self.comment_pane.height / total_h)
        self._drow_r = max(0.01, drow_total / total_h)
        self._tool_ratio = max(0.05, min(self.MAX_TOOL_RATIO, self.tool_pane.width / total_w))

        FormStateStore.save_form(
            BARS_STATE_KEY,
            round(float(self._act_r), 6),
            round(float(self._drow_r), 6),
            round(float(self._com_r), 6),
        )
        FormStateStore.save_dict(
            TOOL_BAR_STATE_KEY,
            {"tool_ratio": round(float(self._tool_ratio), 6)},
        )

    def _recompute_layout(self, *_args):
        total_h = float(self.height)
        total_w = float(self.width)
        if total_h <= 1.0 or total_w <= 1.0:
            return

        x, y = float(self.x), float(self.y)

        # Left full-height pane: tool_bar
        sp_w = float(self.tool_splitter.width)
        max_tool_w = max(dp(20), min(total_w * self.MAX_TOOL_RATIO, total_w - sp_w - dp(40)))
        min_tool_w = min(self.MIN_TOOL_W, max_tool_w)
        tool_w = min(max(min_tool_w, total_w * self._tool_ratio), max_tool_w)

        self.tool_pane.pos = (x, y)
        self.tool_pane.size = (tool_w, total_h)
        self.tool_bar.set_workspace_width(total_w)

        self.tool_splitter.pos = (x + tool_w, y)
        self.tool_splitter.size = (sp_w, total_h)

        # Right vertical stack: Top = comment_bar, Middle = layout_bar, Bottom = action_bar
        right_x = x + tool_w + sp_w
        right_w = max(dp(20), total_w - tool_w - sp_w)

        grip_h = float(self.action_grip.height)
        com_grip_h = float(self.comment_grip.height)
        max_act_by_ratio = total_h * self.MAX_ACTION_RATIO
        min_act = min(self.MIN_ACTION_H, max_act_by_ratio)

        max_com_by_ratio = total_h * self.MAX_COMMENT_RATIO
        min_com = min(self.MIN_COMMENT_H, max_com_by_ratio)

        min_drow = min(self.MIN_DROW_H, max(dp(20), total_h - min_act - min_com))

        act_h = min(max(min_act, total_h * self._act_r), max_act_by_ratio)
        com_h = min(max(min_com, total_h * self._com_r), max_com_by_ratio)

        max_act_com = max(min_act + min_com, total_h - min_drow)
        if act_h + com_h > max_act_com:
            overflow = (act_h + com_h) - max_act_com
            reduce_act = min(max(0.0, act_h - min_act), overflow * 0.5)
            act_h -= reduce_act
            overflow -= reduce_act
            reduce_com = min(max(0.0, com_h - min_com), overflow)
            com_h -= reduce_com
            overflow -= reduce_com
            if overflow > 0.0:
                act_h = max(min_act, act_h - overflow)

        drow_h = max(min_drow, total_h - act_h - com_h)
        norm = act_h + drow_h + com_h
        self._act_r = act_h / norm
        self._drow_r = drow_h / norm
        self._com_r = com_h / norm

        # Bottom: action_bar + left-aligned grip above it
        act_body_h = max(dp(20), act_h - grip_h)
        self.action_pane.pos = (right_x, y)
        self.action_pane.size = (right_w, act_body_h)

        self.action_grip.pos = (right_x, y + act_body_h)
        self.action_grip.size = (right_w, grip_h)

        # Middle: layout_bar (drow_section)
        drow_y = y + act_h
        drow_body_h = max(dp(10), drow_h - com_grip_h)
        self.drow_pane.pos = (right_x, drow_y)
        self.drow_pane.size = (right_w, drow_body_h)

        # Grip below comment_bar (left-aligned handle)
        self.comment_grip.pos = (right_x, drow_y + drow_body_h)
        self.comment_grip.size = (right_w, com_grip_h)

        # Top: comment_bar
        self.comment_pane.pos = (right_x, y + total_h - com_h)
        self.comment_pane.size = (right_w, com_h)

    def _on_grip_drag_start(self):
        ww = self._get_winding_widget()
        if ww is not None and hasattr(ww, "set_external_drag"):
            ww.set_external_drag(True)
        self._last_drag_layout_ts = 0.0

    def _flush_drag_layout(self, _dt):
        self._drag_layout_ev = None
        self._last_drag_layout_ts = time.monotonic()
        self._recompute_layout()

    def _schedule_drag_layout(self):
        now = time.monotonic()
        elapsed = now - self._last_drag_layout_ts
        if elapsed >= self.DRAG_REFRESH_INTERVAL:
            if self._drag_layout_ev is not None:
                try:
                    self._drag_layout_ev.cancel()
                except Exception:
                    pass
                self._drag_layout_ev = None
            self._last_drag_layout_ts = now
            self._recompute_layout()
        elif self._drag_layout_ev is None:
            wait = max(0.01, self.DRAG_REFRESH_INTERVAL - elapsed)
            self._drag_layout_ev = Clock.schedule_once(self._flush_drag_layout, wait)

    def _on_grip_drag_end(self):
        if self._drag_layout_ev is not None:
            try:
                self._drag_layout_ev.cancel()
            except Exception:
                pass
            self._drag_layout_ev = None
        self._recompute_layout()
        self._save_ratios()
        ww = self._get_winding_widget()
        if ww is not None and hasattr(ww, "set_external_drag"):
            ww.set_external_drag(False)
        elif hasattr(self.drow_section, "_fit_diagram"):
            self.drow_section._fit_diagram()

    def _on_tool_drag(self, dx):
        total_w = float(self.width)
        if total_w <= 1.0:
            return
        max_tool_w = max(dp(20), min(total_w * self.MAX_TOOL_RATIO, total_w - float(self.tool_splitter.width) - dp(40)))
        min_tool_w = min(self.MIN_TOOL_W, max_tool_w)
        current_w = total_w * self._tool_ratio
        new_tool_w = min(max(current_w + dx, min_tool_w), max_tool_w)
        self._tool_ratio = new_tool_w / total_w
        self._schedule_drag_layout()

    def _on_action_drag(self, dy):
        total_h = float(self.height)
        if total_h <= 1.0:
            return
        max_act_by_ratio = total_h * self.MAX_ACTION_RATIO
        min_act = min(self.MIN_ACTION_H, max_act_by_ratio)
        com_h = total_h * self._com_r
        min_drow = min(self.MIN_DROW_H, max(dp(20), total_h - min_act - com_h))
        max_act_h = max(min_act, min(max_act_by_ratio, total_h - com_h - min_drow))
        current_act_h = total_h * self._act_r
        new_act_h = min(max(current_act_h + dy, min_act), max_act_h)
        self._act_r = new_act_h / total_h
        self._drow_r = max(min_drow / total_h, 1.0 - self._act_r - self._com_r)
        self._schedule_drag_layout()

    def _on_comment_drag(self, dy):
        total_h = float(self.height)
        if total_h <= 1.0:
            return
        max_com_by_ratio = total_h * self.MAX_COMMENT_RATIO
        min_com = min(self.MIN_COMMENT_H, max_com_by_ratio)
        act_h = total_h * self._act_r
        min_drow = min(self.MIN_DROW_H, max(dp(20), total_h - act_h - min_com))
        max_com_h = max(min_com, min(max_com_by_ratio, total_h - act_h - min_drow))
        current_com_h = total_h * self._com_r
        new_com_h = min(max(current_com_h - dy, min_com), max_com_h)
        self._com_r = new_com_h / total_h
        self._drow_r = max(min_drow / total_h, 1.0 - self._act_r - self._com_r)
        self._schedule_drag_layout()


class MainWorkspace(FloatLayout):
    """Root workspace hosting full-screen MainForm and all child FormWindows."""

    def __init__(self, app=None, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.main_form = None
        self.body_stack = None

        with self.canvas.before:
            self._bg_color_instr = Color(*Theme.MAIN_BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg)
        Window.bind(size=self._on_window_resize)
        open_main_form(self, app=self.app)

    def _sync_bg(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _on_window_resize(self, _win, size):
        if self.main_form is not None and self.main_form.fullscreen and not self.main_form._is_minimized:
            self.main_form.pos = (0, 0)
            self.main_form.size = size

    def _build_main_body(self, body_container, form_window):
        stack = MainBodyStack(workspace=self, form_window=form_window, app=self.app)
        self.body_stack = stack
        form_window.action_host = stack.action_section
        body_container.add_widget(stack)

    def _handle_main_closed(self, _win):
        self._bg_color_instr.rgba = (0, 0, 0, 0)
        try:
            from services.debug_logger import debug_logger
            debug_logger.close()
        except Exception:
            pass
        app = self.app or App.get_running_app()
        if app is not None:
            app.stop()


def open_main_form(workspace, app=None):
    def _open_menu():
        target_app = app or workspace.app or App.get_running_app()
        if target_app is not None:
            from forms.form_launcher import open_main_menu
            open_main_menu(target_app)

    cfg = FormConfig(
        title="Motor Winding Diagram",
        comment="No project loaded",
        fullscreen=True,
        show_menu_button=True,
        show_version=True,
        allow_minimize=True,
        on_menu=_open_menu,
    )
    win = create_form(
        form_id="main_form",
        title="Motor Winding Diagram",
        comment="No project loaded",
        parent_container=workspace,
        fullscreen=True,
        body_builder=workspace._build_main_body,
        footer_buttons=[],
        on_close_state=workspace._handle_main_closed,
        on_menu=_open_menu,
        show_menu_button=True,
        config=cfg,
        form_type=FormType.MAIN_FORM,
    )
    workspace.main_form = win
    action_host = getattr(win, "action_host", None)
    form_manager.bind_workspace(workspace, main_form=win, action_host=action_host)
    if Window.width > 1 and Window.height > 1:
        win.pos = (0, 0)
        win.size = Window.size
    return win
