from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.metrics import dp

from utils.theme import Theme
from ui.button_manager import button_manager
from ui.dialog_host import DialogHost, DialogConfig, DialogType
from ui.dialog_manager import dialog_manager

try:
    from utils.constants import (
        CONFLICT_TITLE, CONFLICT_MESSAGE,
        CONFLICT_BTN_CONNECT, CONFLICT_BTN_PASS_OVER, CONFLICT_BTN_STOP_BEFORE,
    )
except Exception:
    CONFLICT_TITLE = 'LINE CONFLICT'
    CONFLICT_MESSAGE = 'How should the connection handle this crossing?'
    CONFLICT_BTN_CONNECT = 'Connect'
    CONFLICT_BTN_PASS_OVER = 'Pass Over'
    CONFLICT_BTN_STOP_BEFORE = 'Stop Before'


def build_conflict_dialog(host: DialogHost):
    p = host.config.payload
    on_connect = p.get('on_connect')
    on_pass_over = p.get('on_pass_over')
    on_stop_before = p.get('on_stop_before')

    msg = Label(
        text=CONFLICT_MESSAGE,
        font_size=Theme.FONT_BODY,
        color=Theme.TEXT_SECONDARY,
        halign='center',
        valign='middle',
        size_hint_y=None,
        height=dp(32),
    )
    msg.bind(size=lambda i, v: setattr(i, 'text_size', v))
    host.body_container.add_widget(msg)

    actions = BoxLayout(orientation='vertical', spacing=dp(8))

    def _trigger(cb):
        host.dismiss()
        if cb:
            cb()

    actions.add_widget(button_manager.create_icon_text_button(
        text=CONFLICT_BTN_CONNECT,
        icon_name='conflict_connect',
        style='success',
        height=44,
        icon_size=22,
        on_press=lambda _b: _trigger(on_connect),
        name=f"{host.dialog_id}_connect",
        scope=host.scope_id,
    ))
    actions.add_widget(button_manager.create_icon_text_button(
        text=CONFLICT_BTN_PASS_OVER,
        icon_name='conflict_pass_over',
        style='primary',
        height=44,
        icon_size=22,
        on_press=lambda _b: _trigger(on_pass_over),
        name=f"{host.dialog_id}_pass_over",
        scope=host.scope_id,
    ))
    actions.add_widget(button_manager.create_icon_text_button(
        text=CONFLICT_BTN_STOP_BEFORE,
        icon_name='conflict_stop_before',
        style='warning',
        height=44,
        icon_size=22,
        on_press=lambda _b: _trigger(on_stop_before),
        name=f"{host.dialog_id}_stop_before",
        scope=host.scope_id,
    ))
    host.body_container.add_widget(actions)


class ConflictDialog:
    """Backward-compatible helper opening Conflict via DialogManager."""

    def __init__(self, on_connect=None, on_pass_over=None, on_stop_before=None):
        self.payload = {
            'on_connect': on_connect,
            'on_pass_over': on_pass_over,
            'on_stop_before': on_stop_before,
        }

    def open(self):
        return dialog_manager.open_dialog(
            DialogType.CONFLICT,
            DialogConfig(
                title=CONFLICT_TITLE,
                icon='conflict_connect',
                size_preset='conflict',
                auto_dismiss=True,
                show_version=False,
                payload=self.payload,
            ),
        )
