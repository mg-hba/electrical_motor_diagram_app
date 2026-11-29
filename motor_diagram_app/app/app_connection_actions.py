"""
================================================================================
File: app/app_connection_actions.py
Purpose: Connection handlers (pull/connect/delete/crossing/phase/history/apply/cancel).
================================================================================
"""

import os

from managers.json_manager import json_manager
from ui.conflict_dialog import ConflictDialog
from ui.notifications import show_error


def _real_app(app):
    return getattr(app, "app", None) or app


def _refresh(app):
    from app.app_connection import refresh_connection_ui
    refresh_connection_ui(_real_app(app))


def _apply_conflicts(app, conflicts, action):
    real = _real_app(app)
    widget = real.winding_widget
    for conflict in conflicts:
        widget.connection.apply_conflict_resolution(conflict, action)
    _refresh(real)


def handle_connection_pull(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    step = (
        real.connection_panel.get_pull_step()
        if getattr(real, "connection_panel", None) else 1
    )

    if connection.delete_mode:
        if connection.shrink_selected_lines(step):
            _refresh(real)
        return

    result = connection.pull_selected(step)

    if result is False:
        error = connection.get_last_error()
        if error:
            show_error(error, 3)
        return

    if isinstance(result, list) and result:
        show_conflicts_single(real, result, connection)
        return

    if result:
        _refresh(real)


def show_conflicts_single(app, conflicts, connection):
    real = _real_app(app)
    ConflictDialog(
        on_connect=lambda: _apply_conflicts(real, conflicts, "connect"),
        on_pass_over=lambda: _apply_conflicts(real, conflicts, "pass_over"),
        on_stop_before=lambda: _apply_conflicts(real, conflicts, "stop_before"),
    ).open()


def handle_connection_connect(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    result = widget.connection.connect_selected()
    if result is False:
        error = widget.connection.get_last_error()
        if error:
            show_error(error, 3)
        return
    _refresh(real)


def handle_connection_delete(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    panel = getattr(real, "connection_panel", None)

    if connection.delete_mode:
        connection.set_delete_mode(False)
        connection.set_group_clear_mode(False)
        widget._rebuild_all()
        if panel is not None:
            panel.highlight_delete_mode(False)
            panel.set_group_clear_active(False)
        return

    if connection.selection.has_any():
        if connection.any_pending_delete():
            connection.delete_all_pending()
        else:
            connection.mark_all_selected_as_delete()
        _refresh(real)
        return

    connection.set_delete_mode(True)
    widget._rebuild_all()
    if panel is not None:
        panel.highlight_delete_mode(True)


def handle_connection_crossing(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    panel = getattr(real, "connection_panel", None)
    if len(connection.selection.line_ids) >= 2:
        connection.apply_crossing()
        _refresh(real)
    else:
        new_state = not connection.crossing_mode
        connection.set_crossing_mode(new_state)
        if panel is not None:
            panel.highlight_crossing_mode(new_state)


def _handle_phase(app, group, panel_setter_name):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    panel = getattr(real, "connection_panel", None)

    def _clear_ui_flags():
        connection.set_group_clear_mode(False)
        connection.set_delete_mode(False)
        if panel is not None:
            panel.highlight_delete_mode(False)
            panel.set_group_clear_active(False)
            getattr(panel, panel_setter_name)(False)

    if connection.delete_mode and connection.group_clear_mode:
        if connection.clear_group_from_selection(group):
            _refresh(real)
        _clear_ui_flags()
        return

    if connection.delete_mode:
        connection.set_group_clear_mode(True)
        if panel is not None:
            panel.set_group_clear_active(True)
            getattr(panel, panel_setter_name)(True)

        if connection.selection.has_any():
            if connection.clear_group_from_selection(group):
                _refresh(real)
            _clear_ui_flags()
        return

    if connection.set_group_label(group):
        _refresh(real)
        return

    if group == "R":
        result = connection.set_group_R()
    else:
        result = connection.set_group_U()

    if result:
        _refresh(real)
    else:
        error = connection.get_last_error()
        if error:
            show_error(error, 2)


def handle_connection_phase_start(app):
    _handle_phase(app, "R", "set_R_active")


def handle_connection_phase_end(app):
    _handle_phase(app, "U", "set_U_active")


def handle_connection_clear(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget.connection.toggle_select_all()
    _refresh(real)


def handle_connection_pencil(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    panel = getattr(real, "connection_panel", None)
    new_state = not connection.pencil_mode
    connection.set_pencil_mode(new_state)
    if new_state:
        connection.set_select_box_mode(False)
    if panel is not None:
        panel.highlight_pencil_mode(new_state)
        panel.highlight_select_box_mode(False)


def handle_connection_select_box(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    connection = widget.connection
    panel = getattr(real, "connection_panel", None)
    new_state = not connection.select_box_mode
    connection.set_select_box_mode(new_state)
    if new_state:
        connection.set_pencil_mode(False)
    if panel is not None:
        panel.highlight_select_box_mode(new_state)
        panel.highlight_pencil_mode(False)


def handle_connection_back(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    if widget.connection.undo():
        _refresh(real)


def handle_connection_redo(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    if widget.connection.redo():
        _refresh(real)


def handle_connection_reset(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    if widget.connection.reset_to_initial():
        _refresh(real)


def apply_connection(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget.connection.save_to_json(json_manager)
    from app.app_connection import close_connection_panel
    close_connection_panel(real)
    real._saved_snapshot = None

    filepath = json_manager.current_project_file
    if filepath and os.path.exists(filepath):
        json_manager.load_project_data(filepath)

    from app.app_actions import handle_draw
    handle_draw(real, None)


def cancel_connection(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is not None and getattr(real, "_saved_snapshot", None) is not None:
        widget.connection.restore_from_snapshot(real._saved_snapshot)
        widget._rebuild_all()
    from app.app_connection import close_connection_panel
    close_connection_panel(real)
    real._saved_snapshot = None
