from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

from main.action_bar import ActionBarSection
from main.comment_bar import CommentBarSection
from main.drow_bar import DrowBarSection
from ui.form_builder import FormConfig, FormStateStore, FormType, create_form, form_manager
from utils.theme import DialogTheme, Theme

ACTION_BAR_BG = (0.76, 0.88, 0.99, 1.0)
DROW_BAR_BG = (0.96, 0.98, 1.00, 1.0)
COMMENT_BAR_BG = (0.97, 0.86, 0.62, 1.0)
BARS_STATE_KEY = "main_body_bars"


class CenterGripBar(Widget):
    """Resize bar with center handle line and generous touch hit area."""

    def __init__(self, on_drag_y, on_drag_end=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(12)
        self._dragging = False
        self._last_y = 0.0
        self._on_drag_y = on_drag_y
        self._on_drag_end = on_drag_end

        with self.canvas.before:
            Color(*DialogTheme.FOOTER_BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(*DialogTheme.RESIZE_HANDLE_COLOR)
            self._grip = Rectangle(pos=(0, 0), size=(0, dp(2.5)))

        self.bind(pos=self._sync, size=self._sync)

    def _hit_test(self, pos):
        pad_y = dp(10)
        return (self.x <= pos[0] <= self.right) and (self.y - pad_y <= pos[1] <= self.top + pad_y)

    def _sync(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size
        grip_w = min(dp(56), self.width * 0.25)
        cx = self.x + self.width * 0.5
        cy = self.y + self.height * 0.5 - dp(1.25)
        self._grip.pos = (cx - grip_w * 0.5, cy)
        self._grip.size = (grip_w, dp(2.5))

    def on_touch_down(self, touch):
        if self._hit_test(touch.pos):
            touch.grab(self)
            self._dragging = True
            self._last_y = touch.y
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


class MainPaneWrapper(BoxLayout):
    """Zero-gap pane wrapper with background and optional center-grip resize bar."""

    def __init__(self, bg_color, on_resize_delta=None, on_resize_end=None, show_bottom_handle=True, **kwargs):
        super().__init__(orientation="vertical", size_hint=(1, None), height=dp(36), spacing=0, padding=0, **kwargs)
        self._on_resize_delta = on_resize_delta
        self._on_resize_end = on_resize_end

        with self.canvas.before:
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

        self.slot = BoxLayout(orientation="vertical", size_hint=(1, 1), spacing=0, padding=0)
        self.add_widget(self.slot)

        self.resize_handle = None
        if show_bottom_handle:
            self.resize_handle = CenterGripBar(on_drag_y=self._handle_drag, on_drag_end=self._handle_end)
            self.add_widget(self.resize_handle)

    def _sync(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _handle_drag(self, dy):
        if callable(self._on_resize_delta):
            self._on_resize_delta(dy)

    def _handle_end(self):
        if callable(self._on_resize_end):
            self._on_resize_end()


class MainBodyStack(BoxLayout):
    """Three zero-gap vertical panes inside MainForm: action_bar, layout_bar, comment_bar."""

    MIN_ACTION_H = dp(48)
    MIN_DROW_H = dp(90)
    MIN_COMMENT_H = dp(CommentBarSection.MIN_LINE_HEIGHT_DP)

    def __init__(self, workspace, form_window, app=None, **kwargs):
        super().__init__(orientation="vertical", size_hint=(1, 1), spacing=0, padding=0, **kwargs)
        saved = FormStateStore.load_all().get(BARS_STATE_KEY, {})
        self._act_r = float(saved.get("action_ratio", 0.11))
        self._com_r = float(saved.get("comment_ratio", 0.06))
        self._drow_r = max(0.05, 1.0 - self._act_r - self._com_r)

        self.action_pane = MainPaneWrapper(
            bg_color=ACTION_BAR_BG,
            on_resize_delta=self._on_action_drag,
            on_resize_end=self._save_ratios,
            show_bottom_handle=True,
        )
        self.drow_pane = MainPaneWrapper(
            bg_color=DROW_BAR_BG,
            on_resize_delta=self._on_drow_drag,
            on_resize_end=self._save_ratios,
            show_bottom_handle=True,
        )
        self.comment_pane = MainPaneWrapper(
            bg_color=COMMENT_BAR_BG,
            on_resize_delta=None,
            on_resize_end=None,
            show_bottom_handle=False,
        )

        self.action_section = ActionBarSection(workspace=workspace, parent_form=form_window, app=app)
        self.drow_section = DrowBarSection(app=app, bg_color=DROW_BAR_BG)
        self.comment_section = CommentBarSection(text="Ready — Load or create a motor project", bg_color=COMMENT_BAR_BG)

        self.action_pane.slot.add_widget(self.action_section)
        self.drow_pane.slot.add_widget(self.drow_section)
        self.comment_pane.slot.add_widget(self.comment_section)

        self.add_widget(self.action_pane)
        self.add_widget(self.drow_pane)
        self.add_widget(self.comment_pane)

        self.bind(height=self._recompute_heights)
        Clock.schedule_once(lambda _dt: self._recompute_heights(), 0)
        Clock.schedule_once(lambda _dt: self._recompute_heights(), 0.1)

    def _save_ratios(self):
        total_h = max(1.0, float(self.height))
        self._act_r = self.action_pane.height / total_h
        self._com_r = self.comment_pane.height / total_h
        self._drow_r = max(0.01, self.drow_pane.height / total_h)
        FormStateStore.save_form(
            BARS_STATE_KEY,
            round(float(self._act_r), 6),
            round(float(self._drow_r), 6),
            round(float(self._com_r), 6),
        )

    def _recompute_heights(self, *_args):
        total_h = float(self.height)
        if total_h <= 1.0:
            return

        min_act = min(self.MIN_ACTION_H, total_h * 0.35)
        min_com = min(self.MIN_COMMENT_H, total_h * 0.25)
        min_drow = min(self.MIN_DROW_H, max(dp(20), total_h - min_act - min_com))

        act_h = max(min_act, total_h * self._act_r)
        com_h = max(min_com, total_h * self._com_r)

        max_act_com = max(min_act + min_com, total_h - min_drow)
        if act_h + com_h > max_act_com:
            scale = max_act_com / max(1.0, (act_h + com_h))
            act_h = max(min_act, act_h * scale)
            com_h = max(min_com, com_h * scale)

        drow_h = max(min_drow, total_h - act_h - com_h)
        norm = act_h + drow_h + com_h
        self._act_r = act_h / norm
        self._drow_r = drow_h / norm
        self._com_r = com_h / norm

        self.action_pane.height = act_h
        self.drow_pane.height = drow_h
        self.comment_pane.height = com_h

    def _on_action_drag(self, dy):
        total_h = float(self.height)
        if total_h <= 1.0:
            return
        min_act = min(self.MIN_ACTION_H, total_h * 0.35)
        min_drow = min(self.MIN_DROW_H, max(dp(20), total_h - min_act - self.comment_pane.height))
        max_act_h = max(min_act, total_h - self.comment_pane.height - min_drow)
        new_act_h = min(max(self.action_pane.height - dy, min_act), max_act_h)
        self._act_r = new_act_h / total_h
        self._drow_r = max(min_drow / total_h, 1.0 - self._act_r - self._com_r)
        self._recompute_heights()

    def _on_drow_drag(self, dy):
        total_h = float(self.height)
        if total_h <= 1.0:
            return
        min_com = min(self.MIN_COMMENT_H, total_h * 0.25)
        min_drow = min(self.MIN_DROW_H, max(dp(20), total_h - self.action_pane.height - min_com))
        max_com_h = max(min_com, total_h - self.action_pane.height - min_drow)
        new_com_h = min(max(self.comment_pane.height + dy, min_com), max_com_h)
        self._com_r = new_com_h / total_h
        self._drow_r = max(min_drow / total_h, 1.0 - self._act_r - self._com_r)
        self._recompute_heights()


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
            from managers.debug_logger import debug_logger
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
            from app.app_menu import show_main_menu_for_app
            show_main_menu_for_app(target_app)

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
