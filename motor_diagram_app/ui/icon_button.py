from kivy.metrics import dp, Metrics

from utils.theme import IconPaths
from ui.button_manager import AppButton, BorderButton, button_manager


def _px_to_dp(val, default_dp):
    if val is None:
        return default_dp
    density = Metrics.density if Metrics.density > 0 else 1.0
    return val / density if val > 60 and density > 1.0 else val


def get_icon_path(icon_name):
    return IconPaths.get_icon_path(icon_name)


def make_icon_button(text, icon_name, on_press,
                     size_hint=(None, None), size=(dp(38), dp(30)),
                     font_size='12sp',
                     bg_color=None,
                     fg_color=None,
                     button_type='primary',
                     name=None,
                     scope=None):
    density = Metrics.density if Metrics.density > 0 else 1.0
    w_dp = size[0] / density
    h_dp = size[1] / density
    btn = button_manager.create_icon_button(
        icon_name=icon_name,
        text=text,
        on_press=on_press,
        name=name,
        style=button_type,
        size=(w_dp, h_dp),
        font_size=font_size,
        scope=scope,
    )
    if size_hint != (None, None):
        btn.size_hint = size_hint
    if bg_color is not None:
        btn.set_bg_color(bg_color)
    if fg_color is not None:
        btn.set_fg_color(fg_color)
    return btn


class IconTextButton(AppButton):
    """Backward-compatible IconTextButton backed by AppButton."""

    def __init__(self, text='', icon_name='', on_press=None,
                 height=dp(38), icon_size=dp(24),
                 font_size='13sp',
                 bg_color=None,
                 fg_color=None,
                 align='center',
                 padding=(8, 4, 8, 4),
                 button_type='primary',
                 width=None,
                 name=None,
                 scope=None,
                 **kwargs):
        density = Metrics.density if Metrics.density > 0 else 1.0
        h_dp = height / density
        icon_dp = (icon_size / density) if icon_size else None

        super().__init__(
            text=text,
            icon_name=icon_name,
            on_press_callback=on_press,
            style=button_type,
            size_hint=(None, None) if width else (1, None),
            size=(dp(width) if width else 0, height),
            height_dp=h_dp,
            width_dp=width,
            icon_size_dp=icon_dp,
            font_size=font_size,
            align=align,
            padding=padding,
            name=name,
            scope=scope,
            **kwargs
        )
        if bg_color is not None:
            self.set_bg_color(bg_color)
        if fg_color is not None:
            self.set_fg_color(fg_color)
        if name:
            button_manager._register(self, name=name, scope=scope)


def make_icon_text_button(text, icon_name, on_press,
                          height=dp(38),
                          icon_size=dp(22),
                          font_size='13sp',
                          bg_color=None,
                          fg_color=None,
                          align='center',
                          button_type='primary',
                          width=None,
                          name=None,
                          scope=None,
                          **kwargs):
    density = Metrics.density if Metrics.density > 0 else 1.0
    h_dp = height / density
    icon_dp = (icon_size / density) if icon_size else 20
    btn = button_manager.create_icon_text_button(
        text=text,
        icon_name=icon_name,
        on_press=on_press,
        name=name,
        style=button_type,
        height=h_dp,
        width=width,
        icon_size=icon_dp,
        font_size=font_size,
        align=align,
        scope=scope,
        **kwargs
    )
    if bg_color is not None:
        btn.set_bg_color(bg_color)
    if fg_color is not None:
        btn.set_fg_color(fg_color)
    return btn


__all__ = [
    'get_icon_path',
    'make_icon_button',
    'make_icon_text_button',
    'IconTextButton',
    'button_manager',
    'AppButton',
    'BorderButton',
]
