"""
================================================================================
File: forms/main_menu_form.py
Purpose: Main application dropdown/popup menu built via FormBuilder.
Version: 0.1.4
================================================================================
"""

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.label import Label

from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme

MENU_ITEMS = [
    ("New / Open Project", "new_open", "new_open", False),
    ("Diagnose", "settings", "diagnose", False),
    ("SEP", None, None, False),
    ("Project Info", "structure", "project_info", False),
    ("Motor Settings", "settings", "motor_settings", False),
    ("Paper Settings", "span_chained", "paper_settings", False),
    ("Physical Settings", "setup", "physical_settings", False),
    ("SEP", None, None, False),
    ("Zoom Tools", "zoom_in", "zoom_toolbox", False),
    ("Draw Style", "draw_style", "draw_style", False),
    ("Edit Diagram", "edit_diagram", "edit_diagram", False),
    ("Add Pattern", "add_pattern", "add_pattern", False),
    ("Connection Mode", "connection", "connection", False),
    ("SEP", None, None, False),
    ("Export", "export", "export", False),
    ("Import", "import", "import_", False),
    ("SEP", None, None, False),
    ("Settings", "settings", "settings", False),
    ("Log Manager", "log_manager", "log_manager", False),
    ("SEP", None, None, False),
    ("Motor Info", "motor_info", "motor_info", False),
    ("App Info", "info", "app_info", False),
    ("SEP", None, None, False),
    ("Exit", "exit", "exit", True),
]


def build_main_menu_form(form: FormWindow):
    callbacks = form.config.payload.get("callbacks", {})

    def _trigger(action_key):
        cb = callbacks.get(action_key)
        form.close_form()
        if cb:
            Clock.schedule_once(lambda _dt: cb(), 0.05)

    for label_text, icon_name, key, danger in MENU_ITEMS:
        if key is None:
            sep = Label(size_hint_y=None, height=dp(2))
            with sep.canvas.before:
                Color(*Theme.SECTION_DIVIDER_COLOR)
                sep._rect = Rectangle(pos=sep.pos, size=sep.size)
            sep.bind(
                pos=lambda i, _v: setattr(i._rect, "pos", i.pos),
                size=lambda i, _v: setattr(i._rect, "size", i.size),
            )
            form.body_container.add_widget(sep)
            continue

        btn = button_manager.create_icon_text_button(
            text=label_text,
            icon_name=icon_name,
            style="menu_danger" if danger else "menu_item",
            height=38,
            icon_size=20,
            font_size="12sp",
            align="left",
            bold=danger,
            on_press=lambda _b, k=key: _trigger(k),
            name=f"menu_{key}",
            scope=form.scope_id,
        )
        form.body_container.add_widget(btn)

    form.set_footer_actions(
        [
            FormAction(text="Close", icon="close", style="neutral"),
        ]
    )


def show_main_menu(anchor_widget=None, parent_form=None, action_host=None, **callbacks):
    return form_manager.open_form(
        FormType.MAIN_MENU,
        FormConfig(
            title="MENU",
            comment="Project, toolbox windows, export, settings & info",
            icon="menu",
            size_hint=(0.78, 0.84),
            min_height_dp=240,
            auto_dismiss=True,
            scrollable_body=True,
            body_padding=(6, 6, 6, 6),
            body_spacing_dp=3,
            show_version=True,
            allow_duplicate=False,
            state_key="main_menu",
            payload={"anchor_widget": anchor_widget, "callbacks": callbacks},
        ),
        parent_form=parent_form,
        action_host=action_host,
    )
