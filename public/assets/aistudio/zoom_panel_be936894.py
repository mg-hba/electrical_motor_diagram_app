from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.core.window import Window

from utils.theme import DialogTheme
from ui.button_manager import button_manager


class FloatingZoomPanel(BoxLayout):

    def __init__(self,
                 on_zoom_all=None,
                 on_zoom_in=None,
                 on_zoom_out=None,
                 on_zoom_back=None,
                 on_zoom_redo=None,
                 on_zoom_reset=None,
                 on_zoom_box=None,
                 **kwargs):
        super().__init__(
            orientation='vertical',
            size_hint=(None, None),
            size=(dp(50), dp(50)),
            **kwargs
        )
        self.scope_id = 'panel:zoom_panel'
        self.pos = (max(dp(4), Window.width - dp(58)), max(dp(4), Window.height - dp(124)))
        self._callbacks = {
            'all': on_zoom_all,
            'in': on_zoom_in,
            'out': on_zoom_out,
            'back': on_zoom_back,
            'redo': on_zoom_redo,
            'reset': on_zoom_reset,
            'box': on_zoom_box,
        }

        self._expanded = False
        self._drag_offset = None
        self._drag_start = None
        self._drag_moved = False
        self._buttons_built = False

        r = dp(DialogTheme.PANEL_RADIUS)
        with self.canvas.before:
            Color(*DialogTheme.PANEL_BG)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
        with self.canvas.after:
            Color(*DialogTheme.PANEL_BORDER_COLOR)
            self._border = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, r),
                width=1.2,
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        self._build_collapsed()

    def _sync_canvas(self, *args):
        r = dp(DialogTheme.PANEL_RADIUS)
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._bg.radius = [r]
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, r)

    def _clear(self):
        button_manager.clear_scope(self.scope_id)
        self.clear_widgets()
        self._buttons_built = False

    def _build_collapsed(self):
        self._clear()
        self.size = (dp(50), dp(50))
        btn = button_manager.create_icon_button(
            icon_name='zoom_in',
            text='Z',
            style='primary',
            size=(50, 50),
            on_press=lambda _b: self._toggle(),
            name='zoom_fab',
            scope=self.scope_id,
        )
        self.add_widget(btn)

    def _build_expanded(self):
        self._clear()
        self.size = (dp(374), dp(74))
        r = dp(DialogTheme.PANEL_RADIUS)

        header = BoxLayout(
            size_hint_y=None,
            height=dp(26),
            spacing=dp(4),
            padding=[dp(8), dp(2), dp(4), dp(2)],
        )
        with header.canvas.before:
            Color(*DialogTheme.PANEL_HEADER_BG)
            hbg = RoundedRectangle(pos=header.pos, size=header.size, radius=[r, r, 0, 0])
        header.bind(
            pos=lambda i, v: setattr(hbg, 'pos', i.pos),
            size=lambda i, v: setattr(hbg, 'size', i.size),
        )

        header.add_widget(Label(
            text='ZOOM', font_size='11sp', bold=True,
            color=DialogTheme.HEADER_TEXT_COLOR,
            size_hint_x=1, halign='center', valign='middle',
        ))
        header.add_widget(button_manager.create_header_button(
            icon_name='close', text='X', style='header_close',
            size=(22, 20), on_press=lambda _b: self._collapse(),
            name='zoom_close', scope=self.scope_id,
        ))
        self.add_widget(header)

        row = BoxLayout(
            size_hint_y=None,
            height=dp(44),
            spacing=dp(4),
            padding=[dp(5), dp(4), dp(5), dp(4)],
        )

        self._all_btn = self._btn('Z_A', 'zoom_all', self._callbacks['all'], 'zoom_all')
        self._in_btn = self._btn('Z_I', 'zoom_in', self._callbacks['in'], 'zoom_in')
        self._out_btn = self._btn('Z_O', 'zoom_out', self._callbacks['out'], 'zoom_out')
        self._back_btn = self._btn('Z_B', 'zoom_back', self._callbacks['back'], 'zoom_back')
        self._redo_btn = self._btn('Z_R', 'zoom_redo', self._callbacks['redo'], 'zoom_redo')
        self._reset_btn = self._btn('RST', 'zoom_reset', self._callbacks['reset'], 'zoom_reset', style='neutral')
        self._box_btn = self._btn('Z_Box', 'zoom_box', self._callbacks['box'], 'zoom_box')

        for b in (
            self._all_btn, self._in_btn, self._out_btn,
            self._back_btn, self._redo_btn, self._reset_btn, self._box_btn
        ):
            row.add_widget(b)

        self.add_widget(row)
        self._buttons_built = True

    def _btn(self, text, icon_name, callback, name, style='primary'):
        return button_manager.create_icon_button(
            icon_name=icon_name,
            text=text,
            style=style,
            size=(48, 34),
            on_press=(lambda _b: callback()) if callback else None,
            name=name,
            scope=self.scope_id,
        )

    def _toggle(self):
        if self._expanded:
            self._collapse()
        else:
            self._expand()

    def _expand(self):
        if self._expanded:
            return
        self._expanded = True
        old_right, old_top = self.right, self.top
        self._build_expanded()
        self.pos = (
            max(dp(4), old_right - self.width),
            max(dp(4), old_top - self.height),
        )

    def _collapse(self):
        if not self._expanded:
            return
        self._expanded = False
        old_right, old_top = self.right, self.top
        self._build_collapsed()
        self.pos = (
            max(dp(4), old_right - self.width),
            max(dp(4), old_top - self.height),
        )

    def highlight_box_mode(self, active):
        if self._buttons_built:
            self._box_btn.set_style('warning' if active else 'primary')

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        self._drag_offset = (touch.x - self.x, touch.y - self.y)
        self._drag_start = touch.pos
        self._drag_moved = False
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self._drag_offset is None:
            return False
        dx = touch.x - self._drag_start[0]
        dy = touch.y - self._drag_start[1]
        if abs(dx) > dp(DialogTheme.DRAG_MIN_MOVE_DP) or abs(dy) > dp(DialogTheme.DRAG_MIN_MOVE_DP):
            self._drag_moved = True
        if self._drag_moved:
            nx = max(dp(2), min(touch.x - self._drag_offset[0], Window.width - self.width - dp(2)))
            ny = max(dp(2), min(touch.y - self._drag_offset[1], Window.height - self.height - dp(2)))
            self.pos = (nx, ny)
            return True
        return False

    def on_touch_up(self, touch):
        if self._drag_offset is not None:
            self._drag_offset = None
            self._drag_start = None
            if self._drag_moved:
                self._drag_moved = False
                return True
        return super().on_touch_up(touch)
