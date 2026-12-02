"""
================================================================================
File: app/connection_service.py
Purpose: Connection mode session lifecycle and wire-connection operations.
Version: 0.1.4
================================================================================
"""

import os
from kivy.clock import Clock

from services.diagram_service import draw_project_diagram
from services.edit_mode_service import set_action_bar_enabled
from services.json_manager import json_manager
from services.mode_coordinator import deactivate_other_toggles, sync_tool_views
from ui.form_builder import FormConfig, FormType, form_manager
from ui.notifications import show_error


def _real_app(app):
    return getattr(app, "app", None) or app


def toggle_connection_mode(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return False
    if getattr(real, "edit_diagram_panel", None) is not None:
        return False
    if getattr(real, "connection_panel", None) is not None:
        close_connection_mode(real)
        return False
    return open_connection_mode(real)


def open_connection_mode(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return False
    if getattr(real, "edit_diagram_panel", None) is not None:
        return False

    deactivate_other_toggles(real)
    real._saved_snapshot = widget.connection.snapshot()

    if not widget.connection.wire_points:
        widget.connection.load_from_json(json_manager)

    widget.connection.set_active(True)

    tool_bar = getattr(real, "tool_bar", None)
    conn_tab = tool_bar.select_tab("connection") if tool_bar is not None else None
    real.connection_panel = conn_tab if conn_tab is not None else True

    set_action_bar_enabled(real, False)

    if getattr(real, "_sync_clock", None) is not None:
        real._sync_clock.cancel()
    real._sync_clock = Clock.schedule_interval(
        lambda _dt: sync_selected_label(real), 0.3
    )
    widget._rebuild_all()
    sync_tool_views(real)
    return True


def close_connection_mode(app):
    real = _real_app(app)
    if getattr(real, "_sync_clock", None) is not None:
        real._sync_clock.cancel()
        real._sync_clock = None

    real.connection_panel = None

    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.connection.set_active(False)
        widget._rebuild_all()

    set_action_bar_enabled(real, True)
    deactivate_other_toggles(real)
    sync_tool_views(real)


def sync_selected_label(app):
    real = _real_app(app)
    if getattr(real, "connection_panel", None) is None:
        return
    sync_tool_views(real)


def refresh_connection_ui(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget._rebuild_all()
    sync_tool_views(real)


def _apply_conflicts(app, conflicts, action):
    real = _real_app(app)
    widget = real.winding_widget
    for conflict in conflicts:
        ok = widget.connection.apply_conflict_resolution(conflict, action)
        if not ok:
            err = widget.connection.get_last_error()
            if err:
                show_error(err, 3)
    refresh_connection_ui(real)


def show_conflict_form(app, conflicts):
    from utils.constants import CONFLICT_NODE_TITLE, CONFLICT_TITLE

    real = _real_app(app)
    has_node_conflict = any(getattr(c, "kind", "") == "cross_node" for c in conflicts)
    mode = "cross_node" if has_node_conflict else "cross_line"
    form_manager.open_form(
        FormType.CONFLICT,
        FormConfig(
            title=CONFLICT_NODE_TITLE if has_node_conflict else CONFLICT_TITLE,
            comment="Resolve node crossing conflict" if has_node_conflict else "Resolve wire crossing conflict",
            icon="conflict_connect",
            size_preset="conflict",
            min_height_dp=190 if has_node_conflict else 240,
            modal=True,
            auto_dismiss=True,
            allow_minimize=False,
            show_version=False,
            payload={
                "mode": mode,
                "on_connect": lambda: _apply_conflicts(real, conflicts, "connect"),
                "on_pass_over": lambda: _apply_conflicts(real, conflicts, "pass_over"),
                "on_stop_before": lambda: _apply_conflicts(real, conflicts, "stop_before"),
                "on_delete": lambda: _apply_conflicts(real, conflicts, "delete"),
            },
        ),
    )


def _resolve_pull_step(app):
    real = _real_app(app)
    for view in list(getattr(real, "connection_views", []) or []):
        if hasattr(view, "get_pull_step"):
            return view.get_pull_step()
    panel = getattr(real, "connection_panel", None)
    if panel is not None and hasattr(panel, "get_pull_step"):
        return panel.get_pull_step()
    return 1


def pull_selected(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    deactivate_other_toggles(real, keep="delete")
    connection = widget.connection
    step = _resolve_pull_step(real)

    if connection.delete_mode:
        if connection.shrink_selected_lines(step):
            refresh_connection_ui(real)
        return

    result = connection.pull_selected(step)

    if result is False:
        error = connection.get_last_error()
        if error:
            show_error(error, 3)
        return

    if isinstance(result, list) and result:
        show_conflict_form(real, result)
        return

    if result:
        refresh_connection_ui(real)


def connect_selected(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    deactivate_other_toggles(real)
    result = widget.connection.connect_selected()
    if result is False:
        error = widget.connection.get_last_error()
        if error:
            show_error(error, 3)
        return
    refresh_connection_ui(real)


def toggle_delete_mode(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection

    if connection.delete_mode:
        connection.set_delete_mode(False)
        connection.set_group_clear_mode(False)
        refresh_connection_ui(real)
        return

    if connection.selection.has_any():
        deactivate_other_toggles(real)
        if connection.any_pending_delete():
            connection.delete_all_pending()
        else:
            connection.mark_all_selected_as_delete()
        refresh_connection_ui(real)
        return

    deactivate_other_toggles(real, keep="delete")
    connection.set_delete_mode(True)
    refresh_connection_ui(real)


def toggle_crossing_mode(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    if len(connection.selection.line_ids) >= 2:
        deactivate_other_toggles(real)
        connection.apply_crossing()
        refresh_connection_ui(real)
    else:
        new_state = not connection.crossing_mode
        if new_state:
            deactivate_other_toggles(real, keep="crossing")
        connection.set_crossing_mode(new_state)
        sync_tool_views(real)


def _handle_phase(app, group, active_setter_name):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection

    def _sync_phase_flags(r_active=False, u_active=False):
        for cv in list(getattr(real, "connection_views", []) or []):
            if hasattr(cv, "set_R_active"):
                cv.set_R_active(r_active)
            if hasattr(cv, "set_U_active"):
                cv.set_U_active(u_active)
        panel = getattr(real, "connection_panel", None)
        if panel is not None and hasattr(panel, "set_R_active"):
            panel.set_R_active(r_active)
            panel.set_U_active(u_active)

    if connection.delete_mode and connection.group_clear_mode:
        if connection.clear_group_from_selection(group):
            refresh_connection_ui(real)
        connection.set_group_clear_mode(False)
        connection.set_delete_mode(False)
        _sync_phase_flags(False, False)
        sync_tool_views(real)
        return

    if connection.delete_mode:
        connection.set_group_clear_mode(True)
        _sync_phase_flags(r_active=(group == "R"), u_active=(group == "U"))
        sync_tool_views(real)

        if connection.selection.has_any():
            if connection.clear_group_from_selection(group):
                refresh_connection_ui(real)
            connection.set_group_clear_mode(False)
            connection.set_delete_mode(False)
            _sync_phase_flags(False, False)
            sync_tool_views(real)
        return

    deactivate_other_toggles(real)
    if connection.set_group_label(group):
        refresh_connection_ui(real)
        return

    result = connection.set_group_R() if group == "R" else connection.set_group_U()
    if result:
        refresh_connection_ui(real)
    else:
        error = connection.get_last_error()
        if error:
            show_error(error, 2)


def phase_start(app):
    _handle_phase(app, "R", "set_R_active")


def phase_end(app):
    _handle_phase(app, "U", "set_U_active")


def toggle_select_all(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    deactivate_other_toggles(real)
    widget.connection.toggle_select_all()
    refresh_connection_ui(real)


def toggle_pencil_mode(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    new_state = not connection.pencil_mode
    if new_state:
        deactivate_other_toggles(real, keep="pencil")
    connection.set_pencil_mode(new_state)
    sync_tool_views(real)


def toggle_select_box_mode(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    new_state = not connection.select_box_mode
    if new_state:
        deactivate_other_toggles(real, keep="hand")
    connection.set_select_box_mode(new_state)
    sync_tool_views(real)


def undo_connection(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    deactivate_other_toggles(real)
    if widget.connection.undo():
        refresh_connection_ui(real)


def redo_connection(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    deactivate_other_toggles(real)
    if widget.connection.redo():
        refresh_connection_ui(real)


def reset_connection(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    deactivate_other_toggles(real)
    if widget.connection.reset_to_initial():
        refresh_connection_ui(real)


def apply_connection(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget.connection.save_to_json(json_manager)
    close_connection_mode(real)
    real._saved_snapshot = None

    filepath = json_manager.current_project_file
    if filepath and os.path.exists(filepath):
        json_manager.load_project_data(filepath)

    draw_project_diagram(real, None)


def cancel_connection(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is not None and getattr(real, "_saved_snapshot", None) is not None:
        widget.connection.restore_from_snapshot(real._saved_snapshot)
        widget._rebuild_all()
    close_connection_mode(real)
    real._saved_snapshot = None
