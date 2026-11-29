from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.core.window import Window

from utils.theme import DialogTheme
from ui.button_manager import button_manager


def _safe_version_suffix():
    try:
        from version import get_version_suffix
        return get_version_suffix()
    except Exception:
        return ''


class BaseFloatingPanel(BoxLayout):
    """Unified shell for all floating tool panels."""

    def __init__(self,
                 panel_id: str,
                 title: str = 'TOOLS',
                 size_dp=(320, 120),
                 pos=None,
                 resizable: bool = False,
                 min_size_dp=(260, 110),
                 show_version: bool = True,
                 on_close=None,
                 **kwargs):
        super().__init__(
            orientation='vertical',
            size_hint=(None, None),
            size=(dp(size_dp[0]), dp(size_dp[1])),
            spacing=0,
            padding=0,
            **kwargs
        )
        self.panel_id = panel_id
        self.scope_id = f"panel:{panel_id}"
        self.resizable = resizable
        self.min_size_dp = min_size_dp
        self._on_close = on_close

        self._drag_offset = None
        self._resize_mode = False
        self._resize_offset = None

        if pos is not None:
            self.pos = pos
        else:
            self.pos = (dp(8), max(dp(8), Window.height - self.height - dp(72)))

        r = dp(DialogTheme.PANEL_RADIUS)
        with self.canvas.before:
            self._bg_color = Color(*DialogTheme.PANEL_BG)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
        with self.canvas.after:
            self._border_color = Color(*DialogTheme.PANEL_BORDER_COLOR)
            self._border_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, r),
                width=1.2,
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)
        Window.bind(on_resize=self._on_window_resize)

        # Unified header
        self.header = BoxLayout(
            size_hint_y=None,
            height=dp(DialogTheme.PANEL_HEADER_HEIGHT_DP),
            spacing=dp(4),
            padding=[dp(8), dp(3), dp(6), dp(3)],
        )
        with self.header.canvas.before:
            Color(*DialogTheme.PANEL_HEADER_BG)
            self._header_rect = RoundedRectangle(
                pos=self.header.pos, size=self.header.size, radius=[r, r, 0, 0]
            )
        self.header.bind(pos=self._sync_header, size=self._sync_header)

        suffix = _safe_version_suffix() if show_version else ''
        self.title_label = Label(
            text=f"{title}{suffix}",
            font_size='11sp',
            bold=True,
            color=DialogTheme.HEADER_TEXT_COLOR,
            size_hint_x=1,
            halign='center',
            valign='middle',
        )
        self.title_label.bind(size=lambda i, v: setattr(i, 'text_size', v))
        self.header.add_widget(self.title_label)

        close_btn = button_manager.create_header_button(
            icon_name='close',
            text='X',
            style='header_close',
            size=DialogTheme.PANEL_BUTTON_SIZE,
            on_press=lambda _b: self.close_panel(),
            name=f"{panel_id}_close",
            scope=self.scope_id,
        )
        self.header.add_widget(close_btn)
        self.add_widget(self.header)

        self.body = BoxLayout(
            orientation='vertical',
            spacing=dp(4),
            padding=[dp(6), dp(4), dp(6), dp(6)],
            size_hint=(1, 1),
        )
        self.add_widget(self.body)
        self._clamp_on_screen()

    def close_panel(self):
        button_manager.clear_scope(self.scope_id)
        if self._on_close:
            self._on_close()

    def _sync_canvas(self, *args):
        r = dp(DialogTheme.PANEL_RADIUS)
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [r]
        self._border_line.rounded_rectangle = (
            self.x, self.y, self.width, self.height, r
        )

    def _sync_header(self, inst, *args):
        r = dp(DialogTheme.PANEL_RADIUS)
        self._header_rect.pos = inst.pos
        self._header_rect.size = inst.size
        self._header_rect.radius = [r, r, 0, 0]

    def _clamp_on_screen(self):
        w, h = self.size
        min_x, min_y = dp(4), dp(4)
        max_x = max(min_x, Window.width - w - dp(4))
        max_y = max(min_y, Window.height - h - dp(4))
        self.pos = (
            max(min_x, min(self.x, max_x)),
            max(min_y, min(self.y, max_y)),
        )

    def _on_window_resize(self, *args):
        max_w = max(dp(self.min_size_dp[0]), Window.width - dp(12))
        max_h = max(dp(self.min_size_dp[1]), Window.height - dp(12))
        new_w = min(self.width, max_w)
        new_h = min(self.height, max_h)
        if new_w != self.width or new_h != self.height:
            self.size = (new_w, new_h)
        self._clamp_on_screen()

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        if self.resizable:
            hs = dp(DialogTheme.RESIZE_HANDLE_SIZE_DP)
            if touch.x >= self.right - hs and touch.y <= self.y + hs:
                self._resize_mode = True
                self._resize_offset = (touch.x - self.right, touch.y - self.y)
                return True
        if touch.y >= self.top - dp(DialogTheme.PANEL_HEADER_HEIGHT_DP):
            # Let header close button work before starting drag
            if super().on_touch_down(touch):
                return True
            self._drag_offset = (touch.x - self.x, touch.y - self.y)
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self._resize_mode and self._resize_offset:
            dw = touch.x - self._resize_offset[0] - self.right
            dh = touch.y - self._resize_offset[1] - self.y
            min_w = dp(self.min_size_dp[0])
            min_h = dp(self.min_size_dp[1])
            new_w = max(min_w, min(self.width + dw, Window.width - dp(8)))
            new_h = max(min_h, min(self.height + dh, Window.height - dp(8)))
            self.size = (new_w, new_h)
            return True
        if self._drag_offset:
            new_x = touch.x - self._drag_offset[0]
            new_y = touch.y - self._drag_offset[1]
            self.pos = (new_x, new_y)
            self._clamp_on_screen()
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if self._resize_mode or self._drag_offset:
            self._resize_mode = False
            self._drag_offset = None
            self._clamp_on_screen()
            return True
        return super().on_touch_up(touch)
