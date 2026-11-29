from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

from managers.json_manager import json_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from ui.notifications import show_error, show_success
from utils.constants import (
    COILS_PER_POLE_INPUT_FONT,
    COILS_PER_POLE_INPUT_HEIGHT,
    COILS_PER_POLE_LABEL_FONT,
    COILS_PER_POLE_MAX_SLOTS,
)
from utils.theme import Theme


def build_coils_per_pole_dialog(form: FormWindow):
    p = form.config.payload
    poles = int(p.get("poles", 4))
    coils_per_phase = int(p.get("coils_per_phase", 0))
    existing_values = list(p.get("existing_values") or [])

    info_lbl = Label(
        text=f"Total coils per phase: {coils_per_phase}   |   Poles: {poles}",
        font_size=Theme.FONT_TINY,
        color=Theme.TEXT_SECONDARY,
        size_hint_y=None,
        height=dp(26),
        halign="center",
        valign="middle",
    )
    info_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(info_lbl)

    row = BoxLayout(
        orientation="horizontal",
        spacing=dp(4),
        size_hint_y=None,
        height=dp(COILS_PER_POLE_INPUT_HEIGHT + 22),
    )

    inputs = []

    def _on_input_change(instance, value):
        try:
            idx = inputs.index(instance)
        except ValueError:
            return
        if idx >= poles:
            return
        partners = [i for i in range(idx % 2, poles, 2) if i != idx]
        for pi in partners:
            if pi < len(inputs) and inputs[pi].text != value:
                inputs[pi].text = value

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

        init_val = ""
        if i < len(existing_values) and existing_values[i] > 0:
            init_val = str(existing_values[i])
        elif i < poles:
            init_val = "1"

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
                on_press=_apply,
            ),
        ]
    )


def show_coils_per_pole_dialog(poles=4, coils_per_phase=0, existing_values=None):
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
            },
        ),
    )
