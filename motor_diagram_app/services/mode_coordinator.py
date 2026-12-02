"""
================================================================================
File: app/mode_coordinator.py
Purpose: Coordinates mutually exclusive diagram toggle modes and keeps both
         docked tool_bar tabs and floating toolbox forms synchronized.
Version: 0.1.4
================================================================================
"""

from ui.button_manager import button_manager


def _real_app(app):
    return getattr(app, "app", None) or app


def _iter_views(app, attr_name, legacy_attr=None):
    real = _real_app(app)
    if real is None:
        return []
    views = []
    registered = getattr(real, attr_name, None)
    if isinstance(registered, list):
        views.extend(v for v in registered if v is not None)
    if legacy_attr:
        single = getattr(real, legacy_attr, None)
        if single is not None and single not in views:
            views.append(single)
    return views


def register_zoom_view(app, view):
    real = _real_app(app)
    if real is None or view is None:
        return
    views = getattr(real, "zoom_views", None)
    if not isinstance(views, list):
        views = []
        real.zoom_views = views
    if view not in views:
        views.append(view)
    sync_tool_views(real)


def unregister_zoom_view(app, view):
    real = _real_app(app)
    if real is None:
        return
    views = getattr(real, "zoom_views", None)
    if isinstance(views, list) and view in views:
        views.remove(view)


def register_connection_view(app, view):
    real = _real_app(app)
    if real is None or view is None:
        return
    views = getattr(real, "connection_views", None)
    if not isinstance(views, list):
        views = []
        real.connection_views = views
    if view not in views:
        views.append(view)
    sync_tool_views(real)


def unregister_connection_view(app, view):
    real = _real_app(app)
    if real is None:
        return
    views = getattr(real, "connection_views", None)
    if isinstance(views, list) and view in views:
        views.remove(view)


def register_edit_view(app, view):
    real = _real_app(app)
    if real is None or view is None:
        return
    views = getattr(real, "edit_views", None)
    if not isinstance(views, list):
        views = []
        real.edit_views = views
    if view not in views:
        views.append(view)
    sync_tool_views(real)


def unregister_edit_view(app, view):
    real = _real_app(app)
    if real is None:
        return
    views = getattr(real, "edit_views", None)
    if isinstance(views, list) and view in views:
        views.remove(view)


def deactivate_other_toggles(app, keep=None):
    """Deactivate all mutually exclusive diagram tool toggles except `keep`."""
    real = _real_app(app)
    if real is None:
        return

    widget = getattr(real, "winding_widget", None)
    if widget is None:
        button_manager.deactivate_group("diagram_tools")
        return

    if keep != "zoom_box" and widget.is_zoom_box_active():
        widget.zoom_box_activate(False)

    conn = getattr(widget, "connection", None)
    if conn is not None:
        changed = False
        if keep != "delete" and conn.delete_mode:
            conn.set_delete_mode(False)
            conn.set_group_clear_mode(False)
            changed = True
        if keep != "crossing" and conn.crossing_mode:
            conn.set_crossing_mode(False)
            changed = True
        if keep != "pencil" and conn.pencil_mode:
            conn.set_pencil_mode(False)
            changed = True
        if keep not in ("hand", "select_box") and conn.select_box_mode:
            conn.set_select_box_mode(False)
            changed = True
        if keep not in ("delete", "phase_r", "phase_u") and conn.group_clear_mode:
            conn.set_group_clear_mode(False)
            changed = True
        if changed and hasattr(widget, "_rebuild_all"):
            widget._rebuild_all()

    button_manager.deactivate_group("diagram_tools")
    sync_tool_views(real)


def sync_tool_views(app):
    """Synchronize visual toggle & mode indicators across all docked & floating views."""
    real = _real_app(app)
    if real is None:
        return

    widget = getattr(real, "winding_widget", None)
    zoom_box_active = bool(widget.is_zoom_box_active()) if widget is not None else False
    conn = getattr(widget, "connection", None) if widget is not None else None

    conn_active = bool(getattr(conn, "active", False)) if conn is not None else False
    del_mode = bool(getattr(conn, "delete_mode", False)) if conn is not None else False
    cross_mode = bool(getattr(conn, "crossing_mode", False)) if conn is not None else False
    pencil_mode = bool(getattr(conn, "pencil_mode", False)) if conn is not None else False
    box_mode = bool(getattr(conn, "select_box_mode", False)) if conn is not None else False
    group_clear = bool(getattr(conn, "group_clear_mode", False)) if conn is not None else False
    edit_active = bool(getattr(real, "edit_diagram_panel", None) is not None)

    for zv in _iter_views(real, "zoom_views", "zoom_panel"):
        if hasattr(zv, "highlight_box_mode"):
            zv.highlight_box_mode(zoom_box_active)

    for cv in _iter_views(real, "connection_views", "connection_panel"):
        if hasattr(cv, "set_connection_active"):
            cv.set_connection_active(conn_active)
        if conn_active:
            if hasattr(cv, "highlight_delete_mode"):
                cv.highlight_delete_mode(del_mode)
            if hasattr(cv, "set_group_clear_active") and group_clear:
                cv.set_group_clear_active(True)
            elif hasattr(cv, "set_group_clear_active") and not del_mode:
                cv.set_group_clear_active(False)
            if hasattr(cv, "highlight_crossing_mode"):
                cv.highlight_crossing_mode(cross_mode)
            if hasattr(cv, "highlight_pencil_mode"):
                cv.highlight_pencil_mode(pencil_mode)
            if hasattr(cv, "highlight_select_box_mode"):
                cv.highlight_select_box_mode(box_mode)
            if not group_clear:
                if hasattr(cv, "set_R_active"):
                    cv.set_R_active(False)
                if hasattr(cv, "set_U_active"):
                    cv.set_U_active(False)
            if hasattr(cv, "set_selected_text") and conn is not None:
                cv.set_selected_text(conn.get_selected_names())
            if hasattr(cv, "update_history_buttons") and conn is not None:
                cv.update_history_buttons(conn.can_undo(), conn.can_redo())

    for ev in _iter_views(real, "edit_views", "edit_diagram_panel"):
        if hasattr(ev, "set_edit_active"):
            ev.set_edit_active(edit_active)
