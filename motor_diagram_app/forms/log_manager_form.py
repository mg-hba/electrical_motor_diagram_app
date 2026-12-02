"""
================================================================================
File: forms/log_manager_form.py
Purpose: Debug logger category settings form.
Version: 0.1.4
================================================================================
"""

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.checkbox import CheckBox
from kivy.uix.label import Label

from services.debug_logger import LogCategory, debug_logger
from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme


def build_log_manager_form(form: FormWindow):
    enabled = debug_logger.get_enabled_categories()
    checkboxes = {}

    intro = Label(
        text="Select log categories to enable:",
        font_size=Theme.FONT_TITLE,
        color=Theme.TEXT_SECONDARY,
        size_hint_y=None,
        height=dp(26),
        halign="left",
        valign="middle",
    )
    intro.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(intro)

    cats = [
        (LogCategory.SYSTEM, "System", "Application core events"),
        (LogCategory.ERROR, "Errors", "Errors and exceptions"),
        (LogCategory.TOUCH, "Touch", "Touch, zoom and pan events"),
        (LogCategory.DRAW, "Drawing", "Grid and coils drawing"),
        (LogCategory.EXPORT, "Export", "Export operations"),
        (LogCategory.CONFIG, "Config", "JSON config read/write"),
        (LogCategory.PAPER, "Paper", "Paper size and orientation"),
        (LogCategory.TABLE, "Table", "Info table drawing"),
        (LogCategory.PERFORMANCE, "Performance", "Redraw time metrics"),
    ]

    for cat, name, desc in cats:
        row = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(46))
        cb = CheckBox(size_hint_x=None, width=dp(32), active=enabled.get(cat.value, True))
        checkboxes[cat.value] = cb
        ll = BoxLayout(orientation="vertical", size_hint_x=1)
        t_lbl = Label(
            text=name,
            font_size=Theme.FONT_TITLE,
            bold=True,
            color=Theme.TEXT_PRIMARY,
            size_hint_y=0.55,
            halign="left",
            valign="middle",
        )
        t_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        d_lbl = Label(
            text=desc,
            font_size=Theme.FONT_TINY,
            color=Theme.TEXT_MUTED,
            size_hint_y=0.45,
            halign="left",
            valign="middle",
        )
        d_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        ll.add_widget(t_lbl)
        ll.add_widget(d_lbl)
        row.add_widget(cb)
        row.add_widget(ll)
        form.body_container.add_widget(row)

    path_lbl = Label(
        text="Log file: " + debug_logger.get_log_file_path(),
        font_size=Theme.FONT_TINY,
        color=Theme.TEXT_MUTED,
        size_hint_y=None,
        height=dp(22),
        halign="left",
        valign="middle",
    )
    path_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(path_lbl)

    form.body_container.add_widget(
        button_manager.create_icon_text_button(
            text="Open Log File",
            icon_name="open_file",
            style="neutral",
            height=40,
            enabled=False,
            scope=form.scope_id,
        )
    )

    def _save(_f):
        for cat_key, cb in checkboxes.items():
            debug_logger.set_category_enabled(cat_key, cb.active)

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            FormAction(text="Save", icon="save", style="success", on_press=_save),
        ]
    )


def show_log_manager():
    return form_manager.open_form(
        FormType.LOG_MANAGER,
        FormConfig(
            title="LOG MANAGER",
            icon="log_manager",
            size_preset="default",
            scrollable_body=True,
            auto_dismiss=False,
        ),
    )
