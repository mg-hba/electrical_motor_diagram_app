"""
================================================================================
File: forms/form_helpers.py
Purpose: Shared UI builders, span/speed logic, validation, and dynamic wire/turns
         helpers for wizard and standalone forms.
Version: 0.1.4
================================================================================
"""

import math
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from services.json_manager import json_manager
from ui.button_manager import button_manager
from utils.constants import (
    FORM_INPUT_FONT,
    FORM_INPUT_HEIGHT,
    FORM_LABEL_FONT,
    FORM_LABEL_HEIGHT,
    FORM_SECTION_PADDING,
    FORM_TITLE_FONT,
)
from utils.theme import Theme


def get_spinner_colors():
    return {
        "bg": json_manager.get_spinner_bg_color(),
        "text": json_manager.get_spinner_text_color(),
        "height": json_manager.get_spinner_height(),
        "font_size": json_manager.get_spinner_font_size(),
    }


def make_section(title_text):
    section = BoxLayout(
        orientation="vertical",
        spacing=dp(0),
        padding=[
            dp(5),
            dp(FORM_SECTION_PADDING),
            dp(5),
            dp(FORM_SECTION_PADDING),
        ],
        size_hint_y=None,
    )
    with section.canvas.before:
        Color(*Theme.SECTION_BG)
        bg = Rectangle(pos=section.pos, size=section.size)
    section.bind(
        pos=lambda i, _v: setattr(bg, "pos", i.pos),
        size=lambda i, _v: setattr(bg, "size", i.size),
    )
    section.add_widget(
        Label(
            text=title_text,
            font_size=FORM_TITLE_FONT,
            bold=True,
            color=Theme.TEXT_SECONDARY,
            size_hint_y=None,
            height=dp(FORM_LABEL_HEIGHT),
            halign="center",
            valign="middle",
        )
    )
    return section


def make_label(text):
    return Label(
        text=text,
        font_size=FORM_LABEL_FONT,
        color=Theme.TEXT_PRIMARY,
        size_hint_y=None,
        height=dp(FORM_LABEL_HEIGHT),
        halign="left",
        valign="middle",
    )


def make_input(hint="", input_filter=None, disabled=False):
    kwargs = {
        "text": "",
        "multiline": False,
        "font_size": FORM_INPUT_FONT,
        "background_color": Theme.INPUT_BG if not disabled else Theme.INPUT_DISABLED_BG,
        "foreground_color": Theme.INPUT_TEXT,
        "size_hint_y": None,
        "height": dp(FORM_INPUT_HEIGHT),
        "hint_text": hint,
        "disabled": disabled,
    }
    if input_filter:
        kwargs["input_filter"] = input_filter
    return TextInput(**kwargs)


def make_spinner(text="", values=(), register=None):
    colors = get_spinner_colors()
    sp = Spinner(
        text=text,
        values=values,
        font_size=FORM_INPUT_FONT,
        background_color=colors["bg"],
        color=colors["text"],
        size_hint_y=None,
        height=dp(FORM_INPUT_HEIGHT),
    )
    if register is not None:
        register.append(sp)
    return sp


# ---- Span & Speed helpers ----

def update_speed_display(page, *_args):
    try:
        poles_value = int(page.poles_spinner.text)
        speed = 6000 // poles_value if poles_value > 0 else 0
        page.speed_value_label.text = str(speed)
    except Exception:
        page.speed_value_label.text = "---"


def update_span_state(page):
    is_single = page.layer_spinner.text == "Single Layer"
    if is_single:
        page.chained_span_input.text = ""
        page.concentric_span_input.text = ""
        page.chained_span_input.disabled = True
        page.concentric_span_input.disabled = True
        page.chained_span_input.background_color = Theme.INPUT_DISABLED_BG
        page.concentric_span_input.background_color = Theme.INPUT_DISABLED_BG
        page.chained_span_btn.set_active(False)
        page.concentric_span_btn.set_active(False)
        page.chained_span_btn.set_enabled(False)
        page.concentric_span_btn.set_enabled(False)
    else:
        page.chained_span_btn.set_enabled(True)
        page.concentric_span_btn.set_enabled(True)
        is_chained = page.span_active_type == "chained"
        page.chained_span_input.disabled = not is_chained
        page.chained_span_input.background_color = (
            Theme.INPUT_BG if is_chained else Theme.INPUT_DISABLED_BG
        )
        page.concentric_span_input.disabled = is_chained
        page.concentric_span_input.background_color = (
            Theme.INPUT_DISABLED_BG if is_chained else Theme.INPUT_BG
        )
        page.chained_span_btn.set_active(is_chained)
        page.concentric_span_btn.set_active(not is_chained)


def get_coils_in_pole(page):
    try:
        all_slots = int(page.all_slots_input.text.strip())
        poles = int(page.poles_spinner.text.strip())
    except Exception:
        return 0
    if poles <= 0:
        return 0
    return all_slots / (3 * poles)


def recompute_other_span(page, source):
    if page.layer_spinner.text == "Single Layer":
        return
    coils_per_pole = get_coils_in_pole(page)
    if coils_per_pole <= 0:
        return
    try:
        if source == "chained":
            value_text = page.chained_span_input.text.strip()
            if not value_text:
                return
            chained_value = int(value_text)
            concentric_value = chained_value - coils_per_pole + 1
            page.concentric_span_input.text = str(int(round(concentric_value)))
        else:
            value_text = page.concentric_span_input.text.strip()
            if not value_text:
                return
            concentric_value = int(value_text)
            chained_value = concentric_value + coils_per_pole - 1
            page.chained_span_input.text = str(int(round(chained_value)))
    except Exception:
        pass


# ---- Dynamic Wire / Turns rows ----

def add_wire_item(page, _instance=None, value=None, focus_new=True):
    row = BoxLayout(
        orientation="horizontal",
        spacing=dp(3),
        size_hint_y=None,
        height=dp(FORM_INPUT_HEIGHT + 3),
    )
    input_field = TextInput(
        text=str(value) if value else "",
        multiline=False,
        font_size=FORM_INPUT_FONT,
        size_hint_x=0.78,
        size_hint_y=None,
        height=dp(FORM_INPUT_HEIGHT),
        background_color=Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
        input_filter="float",
        hint_text="mm",
    )
    input_field.bind(text=lambda _i, _v: update_wire_sum(page))
    input_field.bind(on_text_validate=lambda i: on_enter_in_wire(page, i))

    delete_button = button_manager.create_icon_button(
        icon_name="delete",
        text="X",
        style="danger",
        size=(28, FORM_INPUT_HEIGHT),
        on_press=lambda _x, r=row: remove_wire_item(page, r),
        scope="motor_form_rows",
    )

    row.add_widget(input_field)
    row.add_widget(delete_button)
    page.wire_container.add_widget(row)
    page.wire_items.append(row)
    update_wire_sum(page)
    if focus_new:
        Clock.schedule_once(lambda _dt, w=input_field: setattr(w, "focus", True), 0.1)


def remove_wire_item(page, row):
    if row in page.wire_container.children:
        page.wire_container.remove_widget(row)
        if row in page.wire_items:
            page.wire_items.remove(row)
        update_wire_sum(page)
        focus_first_turns(page)


def on_enter_in_wire(page, instance):
    current_index = -1
    current_row = None
    for index, row in enumerate(page.wire_items):
        for child in row.children:
            if child == instance:
                current_index = index
                current_row = row
                break
        if current_index != -1:
            break
    if instance.text.strip():
        next_empty, _ = _get_next_empty(page.wire_items, current_index)
        if next_empty:
            Clock.schedule_once(lambda _dt, w=next_empty: setattr(w, "focus", True), 0.05)
        else:
            add_wire_item(page, focus_new=True)
    else:
        if len(page.wire_items) > 1 and current_row is not None:
            remove_wire_item(page, current_row)
        else:
            focus_first_turns(page)


def calculate_wire_sum(page):
    total_squared = 0.0
    for row in page.wire_items:
        for child in row.children:
            if isinstance(child, TextInput):
                try:
                    value = float(child.text.strip())
                    total_squared += value * value
                except Exception:
                    pass
    return round(math.sqrt(total_squared), 3)


def focus_first_turns(page):
    if not getattr(page, "turns_items", None):
        return
    for child in page.turns_items[0].children:
        if isinstance(child, TextInput):
            Clock.schedule_once(lambda _dt, w=child: setattr(w, "focus", True), 0.05)
            return


def update_wire_sum(page):
    if hasattr(page, "wire_sum_input") and page.wire_sum_input:
        page.wire_sum_input.text = f"{calculate_wire_sum(page)} mm"


def add_turns_item(page, _instance=None, value=None, focus_new=True):
    row = BoxLayout(
        orientation="horizontal",
        spacing=dp(3),
        size_hint_y=None,
        height=dp(FORM_INPUT_HEIGHT + 3),
    )
    input_field = TextInput(
        text=str(value) if value else "",
        multiline=False,
        font_size=FORM_INPUT_FONT,
        size_hint_x=0.78,
        size_hint_y=None,
        height=dp(FORM_INPUT_HEIGHT),
        background_color=Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
        input_filter="int",
        hint_text="turns",
    )
    input_field.bind(text=lambda _i, _v: update_turns_sum(page))
    input_field.bind(on_text_validate=lambda i: on_enter_in_turns(page, i))

    delete_button = button_manager.create_icon_button(
        icon_name="delete",
        text="X",
        style="danger",
        size=(28, FORM_INPUT_HEIGHT),
        on_press=lambda _x, r=row: remove_turns_item(page, r),
        scope="motor_form_rows",
    )

    row.add_widget(input_field)
    row.add_widget(delete_button)
    page.turns_container.add_widget(row)
    page.turns_items.append(row)
    update_turns_sum(page)
    if focus_new:
        Clock.schedule_once(lambda _dt, w=input_field: setattr(w, "focus", True), 0.1)


def remove_turns_item(page, row):
    if row in page.turns_container.children:
        page.turns_container.remove_widget(row)
        if row in page.turns_items:
            page.turns_items.remove(row)
        update_turns_sum(page)


def on_enter_in_turns(page, instance):
    current_index = -1
    current_row = None
    for index, row in enumerate(page.turns_items):
        for child in row.children:
            if child == instance:
                current_index = index
                current_row = row
                break
        if current_index != -1:
            break
    if instance.text.strip():
        next_empty, _ = _get_next_empty(page.turns_items, current_index)
        if next_empty:
            Clock.schedule_once(lambda _dt, w=next_empty: setattr(w, "focus", True), 0.05)
        else:
            add_turns_item(page, focus_new=True)
    else:
        if len(page.turns_items) > 1 and current_row is not None:
            remove_turns_item(page, current_row)


def _get_next_empty(items, start_index):
    for index, row in enumerate(items):
        if index <= start_index:
            continue
        for child in row.children:
            if isinstance(child, TextInput) and not child.text.strip():
                return child, index
    return None, -1


def calculate_turns_sum(page):
    total = 0
    for row in page.turns_items:
        for child in row.children:
            if isinstance(child, TextInput):
                try:
                    total += int(child.text.strip())
                except Exception:
                    pass
    return total


def update_turns_sum(page):
    if hasattr(page, "turns_sum_input") and page.turns_sum_input:
        page.turns_sum_input.text = f"{calculate_turns_sum(page)} turns"
