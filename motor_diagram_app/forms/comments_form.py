"""
================================================================================
File: forms/comments_form.py
Purpose: Project comments editing form.
Version: 0.1.4
================================================================================
"""

from kivy.uix.textinput import TextInput

from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme


def build_comments_form(form: FormWindow):
    p = form.config.payload
    initial_text = p.get("initial_text", "")
    on_apply = p.get("on_apply")

    text_input = TextInput(
        text=initial_text,
        multiline=True,
        font_size=Theme.FONT_TITLE,
        background_color=Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
    )
    form.body_container.add_widget(text_input)

    def _apply(_f):
        if on_apply:
            on_apply(text_input.text)

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            FormAction(text="Apply", icon="apply", style="success", on_press=_apply),
        ]
    )


def show_comments_dialog(initial_text="", on_apply=None):
    return form_manager.open_form(
        FormType.COMMENTS,
        FormConfig(
            title="COMMENTS",
            icon="info",
            size_preset="small",
            auto_dismiss=False,
            payload={"initial_text": initial_text, "on_apply": on_apply},
        ),
    )
