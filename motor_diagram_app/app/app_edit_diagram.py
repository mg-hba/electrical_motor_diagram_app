"""
================================================================================
File: app/app_edit_diagram.py
Purpose: Edit Diagram mode docked in EditTabView inside tool_bar.
================================================================================
"""

from managers.json_manager import json_manager
from ui.notifications import show_error


def _real_app(app):
    return getattr(app, "app", None) or app


def handle_edit_diagram(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    if not json_manager.project_data:
        show_error("Please load a project first", 3)
        return
    if getattr(real, "connection_panel", None) is not None:
        return
    if getattr(real, "edit_diagram_panel", None) is not None:
        return

    widget.enter_edit_mode()

    tool_bar = getattr(real, "tool_bar", None)
    edit_tab = tool_bar.select_tab("edit") if tool_bar is not None else None
    real.edit_diagram_panel = edit_tab
    if edit_tab is not None and hasattr(edit_tab, "set_edit_active"):
        edit_tab.set_edit_active(True)
    set_buttons_enabled(real, False)


def apply_edit_shifts(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget.apply_edit_shifts()
    close_edit_diagram_panel(real)


def reset_edit_shifts(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget.reset_edit_shifts()


def cancel_edit_shifts(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget.edit_current_main_shift = json_manager.get_main_diagram_shift_y()
    widget.edit_current_phase_shift = json_manager.get_phase_diagram_shift_y()
    widget.exit_edit_mode()
    close_edit_diagram_panel(real)


def close_edit_diagram_panel(app):
    real = _real_app(app)
    panel = getattr(real, "edit_diagram_panel", None)
    if panel is not None and hasattr(panel, "set_edit_active"):
        panel.set_edit_active(False)
    real.edit_diagram_panel = None
    set_buttons_enabled(real, True)


def set_buttons_enabled(app, enabled):
    real = _real_app(app)
    action_bar = getattr(real, "action_bar", None)
    if action_bar is not None and hasattr(action_bar, "set_actions_enabled"):
        action_bar.set_actions_enabled(enabled)
