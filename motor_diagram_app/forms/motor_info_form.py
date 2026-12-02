"""
================================================================================
File: forms/motor_info_form.py
Purpose: Motor summary information form.
Version: 0.1.4
================================================================================
"""

from kivy.metrics import dp
from kivy.uix.label import Label

from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme


def build_motor_info_form(form: FormWindow):
    p = form.config.payload
    lines = [
        f"Total Slots: {p.get('all_slots', '')}",
        f"Coil Span: {p.get('coil_span', '')}",
        f"Poles: {p.get('poles', '')}",
        f"Speed: {p.get('speed', '')} RPM",
    ]
    for line in lines:
        lbl = Label(
            text=line,
            font_size=Theme.FONT_HEADER,
            color=Theme.TEXT_PRIMARY,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(32),
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        form.body_container.add_widget(lbl)

    form.set_footer_actions(
        [
            FormAction(text="Close", icon="close", style="primary"),
        ]
    )


def show_motor_info(all_slots, coil_span, poles, speed):
    return form_manager.open_form(
        FormType.MOTOR_INFO,
        FormConfig(
            title="MOTOR INFORMATION",
            icon="motor_info",
            size_preset="small",
            height_dp=260,
            min_height_dp=200,
            auto_dismiss=False,
            payload={
                "all_slots": all_slots,
                "coil_span": coil_span,
                "poles": poles,
                "speed": speed,
            },
        ),
    )
