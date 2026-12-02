"""
================================================================================
File: forms/jm_setup_form.py
Purpose: JSON Manager / spinner appearance settings form.
Version: 0.1.4
================================================================================
"""

from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner

from services.json_manager import json_manager
from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme


def build_jm_setup_form(form: FormWindow):
    on_save_callback = form.config.payload.get("on_save_callback")

    state = {
        "bg_color": json_manager.get_spinner_bg_color().copy(),
        "text_color": json_manager.get_spinner_text_color().copy(),
        "spinner_height": json_manager.get_spinner_height(),
        "spinner_font_size": json_manager.get_spinner_font_size(),
    }

    preview_box = BoxLayout(
        orientation="vertical",
        size_hint_y=None,
        height=dp(84),
        padding=[dp(10), dp(6), dp(10), dp(6)],
    )
    with preview_box.canvas.before:
        Color(*Theme.SECTION_BG)
        pbg = RoundedRectangle(pos=preview_box.pos, size=preview_box.size, radius=[dp(6)])
    preview_box.bind(
        pos=lambda i, _v: setattr(pbg, "pos", i.pos),
        size=lambda i, _v: setattr(pbg, "size", i.size),
    )
    preview_box.add_widget(
        Label(
            text="Preview:",
            font_size=Theme.FONT_SMALL,
            bold=True,
            color=Theme.TEXT_SECONDARY,
            size_hint_y=None,
            height=dp(20),
            halign="left",
            valign="middle",
        )
    )
    spinner_preview = Spinner(
        text="1",
        values=("1", "2"),
        font_size=f"{state['spinner_font_size']}sp",
        background_color=state["bg_color"],
        color=state["text_color"],
        size_hint_y=None,
        height=dp(state["spinner_height"]),
    )
    preview_box.add_widget(spinner_preview)
    form.body_container.add_widget(preview_box)

    def _update_preview():
        spinner_preview.background_color = state["bg_color"]
        spinner_preview.color = state["text_color"]

    def _add_color_slider(label, channel, initial, is_bg):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), spacing=dp(6))
        row.add_widget(
            Label(
                text=label,
                font_size=Theme.FONT_TINY,
                color=Theme.TEXT_PRIMARY,
                size_hint_x=0.12,
                halign="right",
                valign="middle",
            )
        )
        slider = Slider(
            min=0,
            max=1,
            value=initial,
            size_hint_x=0.56,
            height=dp(24),
            size_hint_y=None,
        )
        value_lbl = Label(
            text=f"{initial:.2f}",
            font_size=Theme.FONT_TINY_EXTRA,
            color=Theme.TEXT_PRIMARY,
            size_hint_x=0.12,
            halign="center",
            valign="middle",
        )
        minus_btn = button_manager.create_icon_button(
            icon_name="minus",
            text="-",
            style="neutral",
            size=(28, 28),
            on_press=lambda _b: setattr(slider, "value", max(0.0, slider.value - 0.05)),
            scope=form.scope_id,
        )
        plus_btn = button_manager.create_icon_button(
            icon_name="plus",
            text="+",
            style="neutral",
            size=(28, 28),
            on_press=lambda _b: setattr(slider, "value", min(1.0, slider.value + 0.05)),
            scope=form.scope_id,
        )
        row.add_widget(minus_btn)
        row.add_widget(slider)
        row.add_widget(plus_btn)
        row.add_widget(value_lbl)

        idx = {"r": 0, "g": 1, "b": 2, "a": 3}[channel]

        def _on_val(_inst, val):
            value_lbl.text = f"{val:.2f}"
            if is_bg:
                state["bg_color"][idx] = val
            else:
                state["text_color"][idx] = val
            _update_preview()

        slider.bind(value=_on_val)
        form.body_container.add_widget(row)

    form.add_section_title("Background Colors")
    for ch, idx in [("R:", 0), ("G:", 1), ("B:", 2), ("A:", 3)]:
        _add_color_slider(ch, ch[0].lower(), state["bg_color"][idx], True)

    form.add_section_title("Text Colors")
    for ch, idx in [("R:", 0), ("G:", 1), ("B:", 2), ("A:", 3)]:
        _add_color_slider(ch, ch[0].lower(), state["text_color"][idx], False)

    size_box = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(52))
    h_col = BoxLayout(orientation="vertical", size_hint_x=0.5)
    h_col.add_widget(
        Label(
            text="Height:",
            font_size=Theme.FONT_TINY,
            color=Theme.TEXT_PRIMARY,
            size_hint_y=None,
            height=dp(18),
        )
    )
    height_slider = Slider(min=30, max=80, value=state["spinner_height"], size_hint_y=None, height=dp(26))

    def _on_h(_i, v):
        state["spinner_height"] = int(v)
        spinner_preview.height = dp(state["spinner_height"])

    height_slider.bind(value=_on_h)
    h_col.add_widget(height_slider)

    f_col = BoxLayout(orientation="vertical", size_hint_x=0.5)
    f_col.add_widget(
        Label(
            text="Font Size:",
            font_size=Theme.FONT_TINY,
            color=Theme.TEXT_PRIMARY,
            size_hint_y=None,
            height=dp(18),
        )
    )
    font_slider = Slider(min=10, max=30, value=state["spinner_font_size"], size_hint_y=None, height=dp(26))

    def _on_f(_i, v):
        state["spinner_font_size"] = int(v)
        spinner_preview.font_size = f"{state['spinner_font_size']}sp"

    font_slider.bind(value=_on_f)
    f_col.add_widget(font_slider)

    size_box.add_widget(h_col)
    size_box.add_widget(f_col)
    form.body_container.add_widget(size_box)

    def _save(_f):
        json_manager.set_spinner_bg_color(state["bg_color"])
        json_manager.set_spinner_text_color(state["text_color"])
        json_manager.set_spinner_height(state["spinner_height"])
        json_manager.set_spinner_font_size(state["spinner_font_size"])
        if on_save_callback:
            on_save_callback()

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            FormAction(text="Save", icon="save", style="success", on_press=_save),
        ]
    )


def show_jm_setup(on_save_callback=None):
    return form_manager.open_form(
        FormType.JM_SETUP,
        FormConfig(
            title="SETTINGS",
            icon="settings",
            size_preset="default",
            scrollable_body=True,
            auto_dismiss=False,
            payload={"on_save_callback": on_save_callback},
        ),
    )
