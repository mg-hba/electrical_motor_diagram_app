from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from ui.button_manager import button_manager
from ui.form_builder import FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme

try:
    from utils.constants import (
        CONFLICT_BTN_CONNECT,
        CONFLICT_BTN_PASS_OVER,
        CONFLICT_BTN_STOP_BEFORE,
        CONFLICT_MESSAGE,
        CONFLICT_TITLE,
    )
except Exception:
    CONFLICT_TITLE = "LINE CONFLICT"
    CONFLICT_MESSAGE = "How should the connection handle this crossing?"
    CONFLICT_BTN_CONNECT = "Connect"
    CONFLICT_BTN_PASS_OVER = "Pass Over"
    CONFLICT_BTN_STOP_BEFORE = "Stop Before"


def build_conflict_dialog(form: FormWindow):
    p = form.config.payload
    on_connect = p.get("on_connect")
    on_pass_over = p.get("on_pass_over")
    on_stop_before = p.get("on_stop_before")

    msg = Label(
        text=CONFLICT_MESSAGE,
        font_size=Theme.FONT_BODY,
        color=Theme.TEXT_SECONDARY,
        halign="center",
        valign="middle",
        size_hint_y=None,
        height=dp(32),
    )
    msg.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(msg)

    actions = BoxLayout(orientation="vertical", spacing=dp(8))

    def _trigger(cb):
        form.close_form()
        if cb:
            cb()

    actions.add_widget(
        button_manager.create_icon_text_button(
            text=CONFLICT_BTN_CONNECT,
            icon_name="conflict_connect",
            style="success",
            height=44,
            icon_size=22,
            on_press=lambda _b: _trigger(on_connect),
            name=f"{form.form_id}_connect",
            scope=form.scope_id,
        )
    )
    actions.add_widget(
        button_manager.create_icon_text_button(
            text=CONFLICT_BTN_PASS_OVER,
            icon_name="conflict_pass_over",
            style="primary",
            height=44,
            icon_size=22,
            on_press=lambda _b: _trigger(on_pass_over),
            name=f"{form.form_id}_pass_over",
            scope=form.scope_id,
        )
    )
    actions.add_widget(
        button_manager.create_icon_text_button(
            text=CONFLICT_BTN_STOP_BEFORE,
            icon_name="conflict_stop_before",
            style="warning",
            height=44,
            icon_size=22,
            on_press=lambda _b: _trigger(on_stop_before),
            name=f"{form.form_id}_stop_before",
            scope=form.scope_id,
        )
    )
    form.body_container.add_widget(actions)


class ConflictDialog:
    """Line-crossing conflict dialog built with FormBuilder."""

    def __init__(self, on_connect=None, on_pass_over=None, on_stop_before=None):
        self.payload = {
            "on_connect": on_connect,
            "on_pass_over": on_pass_over,
            "on_stop_before": on_stop_before,
        }

    def open(self):
        return form_manager.open_form(
            FormType.CONFLICT,
            FormConfig(
                title=CONFLICT_TITLE,
                comment="Resolve wire crossing conflict",
                icon="conflict_connect",
                size_preset="conflict",
                min_height_dp=240,
                modal=True,
                auto_dismiss=True,
                allow_minimize=False,
                show_version=False,
                payload=self.payload,
            ),
        )
