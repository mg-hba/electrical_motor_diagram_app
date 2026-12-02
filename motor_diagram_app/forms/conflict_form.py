"""
================================================================================
File: forms/conflict_form.py
Purpose: Connection conflict resolution form:
         - mode == 'cross_line' (3 buttons: Connect / Pass Over / Stop Before)
         - mode == 'cross_node' (2 buttons: Connect / Delete)
Version: 0.1.5
================================================================================
"""

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from ui.button_manager import button_manager
from ui.form_builder import FormConfig, FormType, FormWindow, form_manager
from utils.constants import (
    CONFLICT_BTN_CONNECT,
    CONFLICT_BTN_DELETE,
    CONFLICT_BTN_PASS_OVER,
    CONFLICT_BTN_STOP_BEFORE,
    CONFLICT_MESSAGE,
    CONFLICT_NODE_MESSAGE,
    CONFLICT_NODE_TITLE,
    CONFLICT_TITLE,
)
from utils.theme import Theme


def build_conflict_form(form: FormWindow):
    p = form.config.payload
    mode = p.get("mode", "cross_line")
    on_connect = p.get("on_connect")
    on_pass_over = p.get("on_pass_over")
    on_stop_before = p.get("on_stop_before")
    on_delete = p.get("on_delete")

    msg_text = CONFLICT_NODE_MESSAGE if mode == "cross_node" else CONFLICT_MESSAGE
    msg = Label(
        text=msg_text,
        font_size=Theme.FONT_BODY,
        color=Theme.TEXT_SECONDARY,
        halign="center",
        valign="middle",
        size_hint_y=None,
        height=dp(36),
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

    if mode == "cross_node":
        actions.add_widget(
            button_manager.create_icon_text_button(
                text=CONFLICT_BTN_DELETE,
                icon_name="delete",
                style="danger",
                height=44,
                icon_size=22,
                on_press=lambda _b: _trigger(on_delete),
                name=f"{form.form_id}_delete",
                scope=form.scope_id,
            )
        )
    else:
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


def show_conflict_dialog(
    on_connect=None,
    on_pass_over=None,
    on_stop_before=None,
    on_delete=None,
    mode="cross_line",
):
    is_node = mode == "cross_node"
    return form_manager.open_form(
        FormType.CONFLICT,
        FormConfig(
            title=CONFLICT_NODE_TITLE if is_node else CONFLICT_TITLE,
            comment="Resolve node crossing conflict" if is_node else "Resolve wire crossing conflict",
            icon="conflict_connect",
            size_preset="conflict",
            min_height_dp=190 if is_node else 240,
            modal=True,
            auto_dismiss=True,
            allow_minimize=False,
            show_version=False,
            payload={
                "mode": mode,
                "on_connect": on_connect,
                "on_pass_over": on_pass_over,
                "on_stop_before": on_stop_before,
                "on_delete": on_delete,
            },
        ),
    )
