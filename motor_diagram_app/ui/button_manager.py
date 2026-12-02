from kivy.clock import Clock
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import Metrics, dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label

from utils.theme import ButtonTheme, IconPaths


def _px_to_dp(px):
    density = Metrics.density if Metrics.density > 0 else 1.0
    return px / density


class AppButton(ButtonBehavior, BoxLayout):
    """Unified rounded button supporting normal/toggle modes, PNG/SVG icons, and semantic themes."""

    def __init__(
        self,
        text="",
        icon_name="",
        on_press_callback=None,
        style="primary",
        mode="normal",
        is_active=False,
        size=(None, None),
        size_hint=(None, None),
        height_dp=None,
        width_dp=None,
        icon_size_dp=None,
        font_size="13sp",
        align="center",
        padding=(8, 4, 8, 4),
        bold=True,
        radius=None,
        enabled=True,
        scope=None,
        name=None,
        group=None,
        active_style="toggle_on",
        inactive_style="toggle_off",
        **kwargs,
    ):
        w_px, h_px = size
        if h_px is None:
            h_px = dp(height_dp if height_dp is not None else 40)
        if w_px is None and width_dp is not None:
            w_px = dp(width_dp)

        if size_hint == (None, None):
            size_hint = (1, None) if w_px is None else (None, None)

        if icon_size_dp is None:
            h_dp_actual = _px_to_dp(h_px)
            icon_size_dp = max(14, min(26, h_dp_actual * 0.56))

        super().__init__(
            orientation="horizontal",
            size_hint=size_hint,
            size=(w_px if w_px is not None else 0, h_px),
            padding=[dp(p) for p in padding],
            spacing=dp(6),
            **kwargs,
        )

        self.text = text or ""
        self.icon_name = icon_name or ""
        self.base_style = style
        self.style_name = style
        self.mode = mode
        self.is_active = bool(is_active)
        self.align = align
        self.font_size = font_size
        self.bold = bold
        self.icon_size_dp = icon_size_dp
        self._custom_radius = radius
        self._on_press_callback = on_press_callback
        self.button_name = name
        self.scope = scope
        self.group = group
        self.active_style = active_style
        self.inactive_style = inactive_style
        self._custom_bg = None
        self._custom_fg = None

        self._bg_color_instr = None
        self._bg_rect = None
        self._overlay_color_instr = None
        self._overlay_rect = None
        self._border_color_instr = None
        self._border_line = None
        self._text_label = None
        self._icon_widget = None

        self._apply_style_tokens()
        self._build()
        if not enabled:
            self.set_enabled(False)
        else:
            self._update_visuals()

    def _effective_style_key(self):
        if self.disabled:
            return "disabled"
        if self.mode == "toggle":
            return self.active_style if self.is_active else self.inactive_style
        return self.style_name

    def _apply_style_tokens(self):
        tokens = ButtonTheme.get_style(self._effective_style_key())
        self.bg_color = self._custom_bg if self._custom_bg is not None else tokens["bg"]
        self.fg_color = self._custom_fg if self._custom_fg is not None else tokens["fg"]
        self.border_color = tokens["border"]
        self.border_width = tokens["border_width"]
        self.hover_bg = tokens["hover_bg"]
        self.corner_radius = (
            self._custom_radius
            if self._custom_radius is not None
            else tokens.get("radius", 12)
        )

    def _build(self):
        self.clear_widgets()
        self.canvas.before.clear()
        self.canvas.after.clear()

        r = [dp(self.corner_radius)]
        with self.canvas.before:
            self._bg_color_instr = Color(*self.bg_color)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=r)
            self._overlay_color_instr = Color(0, 0, 0, 0)
            self._overlay_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=r)

        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        icon_path = IconPaths.get_icon_path(self.icon_name) if self.icon_name else ""
        has_icon = bool(icon_path)
        has_text = bool(self.text.strip())

        if has_icon and has_text:
            self._add_icon(icon_path)
            self._add_text(flex=True)
        elif has_icon:
            self.add_widget(Label(size_hint=(1, 1), text=""))
            self._add_icon(icon_path)
            self.add_widget(Label(size_hint=(1, 1), text=""))
        elif has_text:
            self._add_text(flex=True)
        elif self.icon_name:
            self._add_fallback_dot()
        else:
            self.add_widget(Label(text=""))

        with self.canvas.after:
            self._border_color_instr = Color(*self.border_color)
            self._border_line = Line(
                rounded_rectangle=(
                    self.x,
                    self.y,
                    self.width,
                    self.height,
                    dp(self.corner_radius),
                ),
                width=max(1.0, float(self.border_width)),
            )

    def _sync_canvas(self, *_args):
        r = [dp(self.corner_radius)]
        if self._bg_rect is not None:
            self._bg_rect.pos = self.pos
            self._bg_rect.size = self.size
            self._bg_rect.radius = r
        if self._overlay_rect is not None:
            self._overlay_rect.pos = self.pos
            self._overlay_rect.size = self.size
            self._overlay_rect.radius = r
        if self._border_line is not None:
            self._border_line.rounded_rectangle = (
                self.x,
                self.y,
                self.width,
                self.height,
                dp(self.corner_radius),
            )

    def _add_icon(self, icon_path):
        size_px = dp(self.icon_size_dp)
        img = Image(
            source=icon_path,
            size_hint=(None, None),
            size=(size_px, size_px),
            pos_hint={"center_y": 0.5},
            allow_stretch=True,
            keep_ratio=True,
        )
        self._icon_widget = img
        self.add_widget(img)

    def _add_fallback_dot(self):
        size_px = dp(self.icon_size_dp)
        fallback = Label(
            text="•",
            font_size="14sp",
            color=self.fg_color,
            size_hint=(1, 1),
            halign="center",
            valign="middle",
        )
        self._icon_widget = fallback
        self.add_widget(fallback)

    def _add_text(self, flex=True):
        halign = "left" if self.align == "left" else "center"
        lbl = Label(
            text=self.text,
            font_size=self.font_size,
            bold=self.bold,
            color=self.fg_color,
            halign=halign,
            valign="middle",
            size_hint_x=1 if flex else None,
            size_hint_y=1,
            shorten=True,
            shorten_from="right",
            max_lines=1,
            markup=False,
        )

        def _update_text_size(inst, *_args):
            inst.text_size = (max(0, inst.width), max(0, inst.height))

        lbl.bind(width=_update_text_size, height=_update_text_size)
        self._text_label = lbl
        self.add_widget(lbl)
        Clock.schedule_once(lambda _dt: _update_text_size(lbl), 0)

    def set_style(self, style_name):
        self._custom_bg = None
        self._custom_fg = None
        self.base_style = style_name
        self.style_name = style_name
        self._apply_style_tokens()
        self._update_visuals()

    def set_active(self, active):
        self.is_active = bool(active)
        self._apply_style_tokens()
        self._update_visuals()

    def set_enabled(self, enabled):
        self.disabled = not bool(enabled)
        self._apply_style_tokens()
        self._update_visuals()

    def on_disabled(self, _instance, _value):
        self._apply_style_tokens()
        self._update_visuals()

    def set_text(self, text):
        self.text = text or ""
        if self._text_label is not None:
            self._text_label.text = self.text

    @property
    def background_color(self):
        return self.bg_color

    @background_color.setter
    def background_color(self, color):
        self._custom_bg = tuple(color) if color is not None else None
        self.bg_color = self._custom_bg or ButtonTheme.get_bg(self._effective_style_key())
        if self._bg_color_instr is not None:
            self._bg_color_instr.rgba = self.bg_color

    def set_bg_color(self, color):
        self.background_color = color

    def set_fg_color(self, color):
        self._custom_fg = tuple(color) if color is not None else None
        self.fg_color = self._custom_fg or ButtonTheme.get_fg(self._effective_style_key())
        if self._text_label is not None:
            self._text_label.color = self.fg_color

    def _update_visuals(self):
        if self._bg_color_instr is not None:
            self._bg_color_instr.rgba = self.bg_color
        if self._border_color_instr is not None and self._border_line is not None:
            if self.border_width > 0:
                self._border_color_instr.rgba = self.border_color
                self._border_line.width = max(1.0, float(self.border_width))
            else:
                self._border_color_instr.rgba = (0, 0, 0, 0)
                self._border_line.width = 1.0
        if self._overlay_color_instr is not None:
            if self.mode == "toggle" and self.is_active:
                self._overlay_color_instr.rgba = (1.0, 0.78, 0.12, 0.20)
            else:
                self._overlay_color_instr.rgba = (0, 0, 0, 0)
        if self._text_label is not None:
            self._text_label.color = self.fg_color

    def on_press(self):
        if self.disabled:
            return
        if self.mode == "normal":
            if self._bg_color_instr is not None:
                self._bg_color_instr.rgba = self.hover_bg
            if self._overlay_color_instr is not None:
                self._overlay_color_instr.rgba = (1.0, 1.0, 1.0, 0.18)
        elif self.mode == "toggle":
            next_active = not self.is_active
            if next_active and self.group:
                button_manager.deactivate_group(self.group, except_button=self)
            self.set_active(next_active)
            if self._on_press_callback:
                self._on_press_callback(self)

    def on_release(self):
        if self.disabled:
            return
        if self.mode == "normal":
            self._update_visuals()
            if self._on_press_callback:
                self._on_press_callback(self)


BorderButton = AppButton


class ButtonManager:
    """Central factory & registry for every button in the application."""

    def __init__(self):
        self._buttons = {}
        self._scopes = {}
        self._groups = {}

    def _register(self, widget, name=None, scope=None, group=None):
        if name:
            self._buttons[name] = widget
            if scope:
                self._scopes.setdefault(scope, set()).add(name)
        grp = group or getattr(widget, "group", None)
        if grp:
            self._groups.setdefault(grp, set()).add(widget)
        return widget

    def unregister(self, name):
        btn = self._buttons.pop(name, None)
        for names in self._scopes.values():
            names.discard(name)
        if btn is not None:
            for members in self._groups.values():
                members.discard(btn)

    def clear_scope(self, scope):
        names = self._scopes.pop(scope, set())
        for name in names:
            btn = self._buttons.pop(name, None)
            if btn is not None:
                for members in self._groups.values():
                    members.discard(btn)

    def deactivate_group(self, group, except_button=None):
        members = self._groups.get(group)
        if not members:
            return
        for btn in list(members):
            if btn is except_button:
                continue
            if getattr(btn, "is_active", False):
                btn.set_active(False)

    def create_button(self, **kwargs):
        name = kwargs.get("name")
        scope = kwargs.get("scope")
        group = kwargs.get("group")
        widget = AppButton(**kwargs)
        return self._register(widget, name=name, scope=scope, group=group)

    def create_icon_button(
        self,
        icon_name,
        on_press=None,
        name=None,
        style="primary",
        size=(38, 32),
        text="",
        scope=None,
        **kwargs,
    ):
        icon_exists = IconPaths.icon_exists(icon_name)
        display_text = "" if icon_exists else text
        w_dp, h_dp = size
        widget = AppButton(
            text=display_text,
            icon_name=icon_name,
            on_press_callback=on_press,
            style=style,
            size=(dp(w_dp), dp(h_dp)),
            size_hint=(None, None),
            height_dp=h_dp,
            width_dp=w_dp,
            icon_size_dp=max(14, min(w_dp, h_dp) - 8),
            padding=(3, 3, 3, 3),
            align="center",
            name=name,
            scope=scope,
            **kwargs,
        )
        return self._register(widget, name=name, scope=scope)

    def create_text_button(
        self,
        text,
        on_press=None,
        name=None,
        style="primary",
        width=None,
        height=40,
        font_size="13sp",
        scope=None,
        **kwargs,
    ):
        size_hint = (None, None) if width is not None else (1, None)
        size = (dp(width), dp(height)) if width is not None else (0, dp(height))
        widget = AppButton(
            text=text,
            icon_name="",
            on_press_callback=on_press,
            style=style,
            size=size,
            size_hint=size_hint,
            height_dp=height,
            width_dp=width,
            font_size=font_size,
            align="center",
            name=name,
            scope=scope,
            **kwargs,
        )
        return self._register(widget, name=name, scope=scope)

    def create_icon_text_button(
        self,
        text,
        icon_name="",
        on_press=None,
        name=None,
        style="primary",
        height=40,
        width=None,
        icon_size=20,
        font_size="13sp",
        align="center",
        mode="normal",
        is_active=False,
        scope=None,
        radius=None,
        group=None,
        active_style="toggle_on",
        inactive_style="toggle_off",
        **kwargs,
    ):
        size_hint = (None, None) if width is not None else (1, None)
        size = (dp(width), dp(height)) if width is not None else (0, dp(height))
        widget = AppButton(
            text=text,
            icon_name=icon_name,
            on_press_callback=on_press,
            style=style,
            mode=mode,
            is_active=is_active,
            size=size,
            size_hint=size_hint,
            height_dp=height,
            width_dp=width,
            icon_size_dp=icon_size,
            font_size=font_size,
            align=align,
            radius=radius,
            name=name,
            scope=scope,
            group=group,
            active_style=active_style,
            inactive_style=inactive_style,
            **kwargs,
        )
        return self._register(widget, name=name, scope=scope, group=group)

    def create_toggle_button(
        self,
        text="",
        icon_name="",
        on_press=None,
        name=None,
        is_active=False,
        height=38,
        width=None,
        icon_size=20,
        font_size="12sp",
        scope=None,
        radius=None,
        group=None,
        **kwargs,
    ):
        return self.create_icon_text_button(
            text=text,
            icon_name=icon_name,
            on_press=on_press,
            name=name,
            style="toggle_on" if is_active else "toggle_off",
            mode="toggle",
            is_active=is_active,
            height=height,
            width=width,
            icon_size=icon_size,
            font_size=font_size,
            scope=scope,
            radius=radius,
            group=group,
            **kwargs,
        )

    def create_list_button(
        self,
        text,
        on_press=None,
        icon_name="",
        style="list_item",
        height=38,
        font_size="13sp",
        name=None,
        scope=None,
        **kwargs,
    ):
        return self.create_icon_text_button(
            text=text,
            icon_name=icon_name,
            on_press=on_press,
            name=name,
            style=style,
            height=height,
            width=None,
            icon_size=18,
            font_size=font_size,
            align="left",
            bold=False,
            scope=scope,
            **kwargs,
        )

    def create_header_button(
        self,
        icon_name="",
        on_press=None,
        style="header_action",
        text="",
        size=(34, 32),
        name=None,
        scope=None,
        radius=10,
    ):
        icon_exists = IconPaths.icon_exists(icon_name)
        display_text = "" if icon_exists else text
        w_dp, h_dp = size
        widget = AppButton(
            text=display_text,
            icon_name=icon_name,
            on_press_callback=on_press,
            style=style,
            size=(dp(w_dp), dp(h_dp)),
            size_hint=(None, None),
            height_dp=h_dp,
            width_dp=w_dp,
            icon_size_dp=max(14, min(w_dp, h_dp) - 8),
            padding=(4, 2, 4, 2),
            align="center",
            radius=radius,
            name=name,
            scope=scope,
        )
        return self._register(widget, name=name, scope=scope)

    def get_button(self, name):
        return self._buttons.get(name)

    def get_all_buttons(self):
        return dict(self._buttons)

    def set_style(self, name, style):
        btn = self._buttons.get(name)
        if btn is not None:
            btn.set_style(style)

    def set_active(self, name, active):
        btn = self._buttons.get(name)
        if btn is not None:
            btn.set_active(active)

    def set_enabled(self, name, enabled):
        btn = self._buttons.get(name)
        if btn is not None:
            btn.set_enabled(enabled)

    def disable_all(self):
        for btn in self._buttons.values():
            btn.set_enabled(False)

    def enable_all(self):
        for btn in self._buttons.values():
            btn.set_enabled(True)


button_manager = ButtonManager()
