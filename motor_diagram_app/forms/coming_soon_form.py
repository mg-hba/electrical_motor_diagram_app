"""
================================================================================
File: forms/coming_soon_form.py
Purpose: Placeholder feature notification form.
Version: 0.1.4
================================================================================
"""

from kivy.metrics import dp
from kivy.uix.label import Label

from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme


def build_coming_soon_form(form: FormWindow):
    p = form.config.payload
    feature_name = p.get("feature_name", "Feature")
    description = p.get("description", "")

    title_lbl = Label(
        text=feature_name,
        font_size=Theme.FONT_HEADER,
        bold=True,
        color=Theme.TEXT_SECONDARY,
        size_hint_y=None,
        height=dp(32),
        halign="center",
        valign="middle",
    )
    title_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(title_lbl)

    if description:
        desc_lbl = Label(
            text=description,
            font_size=Theme.FONT_BODY,
            color=Theme.TEXT_MUTED,
            halign="center",
            valign="middle",
        )
        desc_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        form.body_container.add_widget(desc_lbl)

    form.set_footer_actions(
        [
            FormAction(text="OK", icon="ok", style="primary"),
        ]
    )


def show_coming_soon(feature_name, description=""):
    return form_manager.open_form(
        FormType.COMING_SOON,
        FormConfig(
            title="COMING SOON",
            icon="info",
            size_preset="notification",
            height_dp=240,
            auto_dismiss=True,
            payload={"feature_name": feature_name, "description": description},
        ),
    )
