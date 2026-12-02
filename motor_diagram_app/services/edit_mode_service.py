"""
================================================================================
File: app/edit_mode_service.py
Purpose: Edit Diagram shift mode service synced with docked tab and toolbox form.
Version: 0.1.4
================================================================================
"""

from services.json_manager import json_manager
from services.mode_coordinator import deactivate_other_toggles, sync_tool_views
from ui.notifications import show_error


def _real_app(app):
    return getattr(app, "app", None) or app


def set_action_bar_enabled(app, enabled: bool):
    real = _real_app(app)
    action_bar = getattr(real, "action_bar", None)
    if action_bar is not None and hasattr(action_bar, "set_actions_enabled"):
        action_bar.set_actions_enabled(enabled)


def enter_edit_mode(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return False
    if not json_manager.project_data:
        show_error("Please load a project first", 3)
        return False
    if getattr(real, "connection_panel", None) is not None:
        return False
    if getattr(real, "edit_diagram_panel", None) is not None:
        return True

    deactivate_other_toggles(real)
    widget.enter_edit_mode()

    tool_bar = getattr(real, "tool_bar", None)
    edit_tab = tool_bar.select_tab("edit") if tool_bar is not None else None
    real.edit_diagram_panel = edit_tab if edit_tab is not None else True
    set_action_bar_enabled(real, False)
    sync_tool_views(real)
    return True


def apply_edit_shifts(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget.apply_edit_shifts()
    close_edit_mode(real)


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
    close_edit_mode(real)


def close_edit_mode(app):
    real = _real_app(app)
    real.edit_diagram_panel = None
    set_action_bar_enabled(real, True)
    sync_tool_views(real)
