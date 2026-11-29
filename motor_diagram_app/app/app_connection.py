"""
================================================================================
File: app/app_connection.py
Purpose: Connection mode open/close + sync wired to docked ConnectionTabView.
================================================================================
"""

from kivy.clock import Clock

from managers.json_manager import json_manager


def _real_app(app):
    return getattr(app, "app", None) or app


def handle_connection_toggle(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    if getattr(real, "edit_diagram_panel", None) is not None:
        return
    if getattr(real, "connection_panel", None) is not None:
        close_connection_panel(real)
    else:
        open_connection_panel(real)


def open_connection_panel(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return

    real._saved_snapshot = widget.connection.snapshot()

    if not widget.connection.wire_points:
        widget.connection.load_from_json(json_manager)

    widget.connection.set_active(True)

    tool_bar = getattr(real, "tool_bar", None)
    conn_tab = tool_bar.select_tab("connection") if tool_bar is not None else None
    real.connection_panel = conn_tab
    if conn_tab is not None and hasattr(conn_tab, "set_connection_active"):
        conn_tab.set_connection_active(True)

    from app.app_edit_diagram import set_buttons_enabled
    set_buttons_enabled(real, False)

    if getattr(real, "_sync_clock", None) is not None:
        real._sync_clock.cancel()
    real._sync_clock = Clock.schedule_interval(
        lambda _dt: sync_selected_label(real), 0.3
    )
    widget._rebuild_all()
    sync_history_buttons(real)


def close_connection_panel(app):
    real = _real_app(app)
    if getattr(real, "_sync_clock", None) is not None:
        real._sync_clock.cancel()
        real._sync_clock = None

    panel = getattr(real, "connection_panel", None)
    if panel is not None and hasattr(panel, "set_connection_active"):
        panel.set_connection_active(False)
    real.connection_panel = None

    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.connection.set_active(False)

    from app.app_edit_diagram import set_buttons_enabled
    set_buttons_enabled(real, True)


def sync_selected_label(app):
    real = _real_app(app)
    panel = getattr(real, "connection_panel", None)
    if panel is None:
        return
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    names = widget.connection.get_selected_names()
    panel.set_selected_text(names)
    sync_history_buttons(real)


def sync_history_buttons(app):
    real = _real_app(app)
    panel = getattr(real, "connection_panel", None)
    if panel is None:
        return
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    panel.update_history_buttons(
        widget.connection.can_undo(),
        widget.connection.can_redo(),
    )


def refresh_connection_ui(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    widget._rebuild_all()
    sync_selected_label(real)
