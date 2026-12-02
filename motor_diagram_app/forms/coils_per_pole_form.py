"""
================================================================================
File: forms/coils_per_pole_form.py
Purpose: Coils per pole configuration form with live parity fill, remaining
         tracking, Apply lock until remaining == 0, JSON save, and redraw.
Version: 0.1.6
================================================================================
"""

import os

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

from services.json_manager import json_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from ui.notifications import show_error, show_success
from utils.constants import (
    COILS_PER_POLE_INPUT_FONT,
    COILS_PER_POLE_INPUT_HEIGHT,
    COILS_PER_POLE_LABEL_FONT,
    COILS_PER_POLE_MAX_SLOTS,
)
from utils.theme import Theme


def _load_initial_values(poles: int, coils_per_phase: int, existing_values):
    vals = []
    if existing_values and isinstance(existing_values, list):
        vals = [int(v) for v in existing_values[:poles]]
    if len(vals) == poles and sum(vals) > 0:
        return vals
    if poles > 0 and coils_per_phase > 0:
        base = coils_per_phase // poles
        rem = coils_per_phase % poles
        if rem == 0:
            return [base] * poles
        odd_val = base + 1
        even_count = poles // 2
        odd_count = poles - even_count
        rem_even = coils_per_phase - odd_val * odd_count
        if even_count > 0 and rem_even >= 0 and rem_even % even_count == 0:
            even_val = rem_even // even_count
            return [odd_val if i % 2 == 0 else even_val for i in range(poles)]
    return [1 if i < poles else 0 for i in range(poles)]


def build_coils_per_pole_form(form: FormWindow):
    p = form.config.payload

    filepath = json_manager.current_project_file
    if filepath and os.path.exists(filepath):
        json_manager.load_project_data(filepath)

    pd = json_manager.project_data or {}
    poles = int(p.get("poles") or pd.get("poles", 4))
    coils_per_phase = int(p.get("coils_per_phase") or 0)
    if coils_per_phase <= 0 and pd:
        try:
            coils_per_phase = int((int(pd.get("all_slots", 0)) / 3) / 2)
        except Exception:
            coils_per_phase = 0

    existing_values = json_manager.get_coils_per_pole_values() or p.get("existing_values") or []
    on_apply_callback = p.get("on_apply_callback")

    info_lbl = Label(
        text=f"Total coils per phase: {coils_per_phase}   |   Poles: {poles}",
        font_size=Theme.FONT_TINY,
        color=Theme.TEXT_SECONDARY,
        size_hint_y=None,
        height=dp(24),
        halign="center",
        valign="middle",
    )
    info_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(info_lbl)

    status_lbl = Label(
        text="",
        font_size=Theme.FONT_TINY,
        bold=True,
        color=Theme.TEXT_PRIMARY,
        size_hint_y=None,
        height=dp(24),
        halign="center",
        valign="middle",
    )
    status_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(status_lbl)

    row = BoxLayout(
        orientation="horizontal",
        spacing=dp(4),
        size_hint_y=None,
        height=dp(COILS_PER_POLE_INPUT_HEIGHT + 22),
    )

    inputs = []
    init_vals = _load_initial_values(poles, coils_per_phase, existing_values)
    state = {"updating": False, "valid": False, "last_error_text": ""}

    def _get_apply_btn():
        if form.footer_bar is None:
            return None
        for child in form.footer_bar.children:
            if getattr(child, "button_name", "") == f"{form.scope_id}_apply_btn":
                return child
        return None

    def _collect_active_values():
        vals = []
        for i in range(poles):
            txt = inputs[i].text.strip()
            if not txt:
                vals.append(None)
            else:
                try:
                    vals.append(max(0, int(txt)))
                except Exception:
                    vals.append(None)
        return vals

    def _validate_and_sync_status(notify_error=False):
        vals = _collect_active_values()
        numeric_vals = [v if v is not None else 0 for v in vals]
        total = sum(numeric_vals)
        remaining = coils_per_phase - total

        even_vals = {vals[i] for i in range(0, poles, 2)}
        odd_vals = {vals[i] for i in range(1, poles, 2)}
        has_blank = any(v is None for v in vals)
        parity_ok = len(even_vals) <= 1 and len(odd_vals) <= 1

        is_valid = (not has_blank) and parity_ok and (remaining == 0)

        err_msg = ""
        if has_blank:
            err_msg = f"Sum: {total} | Remaining: {remaining} (enter valid integer)"
        elif remaining < 0:
            err_msg = f"Sum: {total} | Exceeded by {-remaining} (Remaining: {remaining})"
        elif remaining > 0:
            err_msg = f"Sum: {total} | Remaining: {remaining} (must be 0)"
        elif not parity_ok:
            err_msg = "Alternating poles (odd/even) must have equal values"
        else:
            err_msg = f"Sum: {total} | Remaining: 0 (Ready)"

        state["valid"] = is_valid
        status_lbl.text = err_msg
        status_lbl.color = (
            (0.08, 0.55, 0.22, 1.0)
            if is_valid
            else ((0.80, 0.14, 0.14, 1.0) if remaining != 0 or not parity_ok else Theme.TEXT_SECONDARY)
        )

        apply_btn = _get_apply_btn()
        if apply_btn is not None:
            apply_btn.set_enabled(is_valid)

        if notify_error and not is_valid and err_msg != state["last_error_text"]:
            state["last_error_text"] = err_msg
            show_error(err_msg, 3)

    def _on_input_change(instance, value):
        if state["updating"]:
            return
        try:
            idx = inputs.index(instance)
        except ValueError:
            return
        if idx >= poles:
            return

        state["updating"] = True
        try:
            same_parity = [i for i in range(idx % 2, poles, 2)]
            other_parity = [i for i in range((idx + 1) % 2, poles, 2)]

            for pi in same_parity:
                if pi != idx and pi < len(inputs) and inputs[pi].text != value:
                    inputs[pi].text = value

            clean = value.strip()
            if clean:
                try:
                    entered_val = max(0, int(clean))
                except Exception:
                    entered_val = None
                if entered_val is not None and other_parity:
                    rem = coils_per_phase - entered_val * len(same_parity)
                    if rem >= 0 and rem % len(other_parity) == 0:
                        other_val = str(rem // len(other_parity))
                        for oi in other_parity:
                            if oi < len(inputs) and inputs[oi].text != other_val:
                                inputs[oi].text = other_val
                        state["last_error_text"] = ""
                    else:
                        if rem < 0:
                            show_error(
                                f"Value too large: remaining {rem} cannot split across {len(other_parity)} poles",
                                3,
                            )
                        else:
                            show_error(
                                f"Remaining {rem} is not divisible by {len(other_parity)} poles",
                                3,
                            )
        finally:
            state["updating"] = False

        _validate_and_sync_status(notify_error=False)

    for i in range(COILS_PER_POLE_MAX_SLOTS):
        col = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_x=1.0)
        disabled = i >= poles
        lbl = Label(
            text=f"Pole {i + 1}",
            font_size=COILS_PER_POLE_LABEL_FONT,
            color=Theme.TEXT_MUTED if disabled else Theme.TEXT_SECONDARY,
            size_hint_y=None,
            height=dp(16),
        )
        col.add_widget(lbl)

        init_val = str(init_vals[i]) if i < len(init_vals) else ("1" if i < poles else "")

        inp = TextInput(
            text=init_val,
            multiline=False,
            font_size=COILS_PER_POLE_INPUT_FONT,
            halign="center",
            input_filter="int",
            disabled=disabled,
            background_color=Theme.INPUT_DISABLED_BG if disabled else Theme.INPUT_BG,
            foreground_color=Theme.INPUT_TEXT,
            size_hint_y=None,
            height=dp(COILS_PER_POLE_INPUT_HEIGHT),
        )
        inp.bind(text=_on_input_change)
        col.add_widget(inp)
        inputs.append(inp)
        row.add_widget(col)

    form.body_container.add_widget(row)
    form.body_container.add_widget(BoxLayout(size_hint_y=1))

    def _apply(f):
        values = []
        total = 0
        for i in range(COILS_PER_POLE_MAX_SLOTS):
            if i < poles:
                txt = inputs[i].text.strip()
                try:
                    v = max(0, int(txt)) if txt else 0
                except Exception:
                    v = 0
                values.append(v)
                total += v
            else:
                values.append(0)

        if total != coils_per_phase:
            show_error(f"Sum of coils ({total}) must equal {coils_per_phase}", 4)
            return
        for i in range(0, poles, 2):
            for j in range(0, poles, 2):
                if i != j and values[i] != values[j]:
                    show_error("Even poles must have equal values", 4)
                    return
        for i in range(1, poles, 2):
            for j in range(1, poles, 2):
                if i != j and values[i] != values[j]:
                    show_error("Odd poles must have equal values", 4)
                    return

        json_manager.set_coils_per_pole_values(values)
        if callable(on_apply_callback):
            on_apply_callback()

        app = App.get_running_app()
        if app is not None:
            from services.diagram_service import draw_project_diagram
            Clock.schedule_once(lambda _dt: draw_project_diagram(app, None), 0.05)

        show_success("Coils per pole saved", 2)
        f.close_form()

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            FormAction(
                text="Apply",
                icon="apply",
                style="success",
                close_on_press=False,
                name=f"{form.scope_id}_apply_btn",
                on_press=_apply,
            ),
        ]
    )
    Clock.schedule_once(lambda _dt: _validate_and_sync_status(notify_error=False), 0)


def show_coils_per_pole_dialog(
    poles=4,
    coils_per_phase=0,
    existing_values=None,
    parent_form=None,
    on_apply_callback=None,
):
    return form_manager.open_form(
        FormType.COILS_PER_POLE,
        FormConfig(
            title="COILS PER POLE",
            icon="coils_per_pole",
            size_preset="compact",
            auto_dismiss=False,
            payload={
                "poles": poles,
                "coils_per_phase": coils_per_phase,
                "existing_values": existing_values,
                "on_apply_callback": on_apply_callback,
            },
        ),
        parent_form=parent_form,
    )
