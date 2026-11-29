"""
================================================================================
File: app/app_zoom.py
Purpose: Zoom actions wired to docked ZoomTabView inside tool_bar.
================================================================================
"""


def build_zoom_panel(app):
    tool_bar = getattr(app, "tool_bar", None)
    if tool_bar is not None:
        tab_widget = tool_bar.select_tab("zoom")
        if tab_widget is not None:
            app.zoom_panel = tab_widget
            return tab_widget
    return None


def reposition_zoom_panel(app):
    # Zoom panel is docked inside tool_bar in layout_bar.
    pass


def handle_zoom_all(app):
    widget = getattr(app, "winding_widget", None)
    if widget is not None:
        widget.zoom_all()


def handle_zoom_in(app):
    widget = getattr(app, "winding_widget", None)
    if widget is not None:
        widget.zoom_in(widget._get_zoom_anchor())


def handle_zoom_out(app):
    widget = getattr(app, "winding_widget", None)
    if widget is not None:
        widget.zoom_out(widget._get_zoom_anchor())


def handle_zoom_back(app):
    widget = getattr(app, "winding_widget", None)
    if widget is not None:
        widget.zoom_back()


def handle_zoom_redo(app):
    widget = getattr(app, "winding_widget", None)
    if widget is not None:
        widget.zoom_redo()


def handle_zoom_reset(app):
    widget = getattr(app, "winding_widget", None)
    if widget is not None:
        widget.zoom_reset()


def handle_zoom_box(app):
    widget = getattr(app, "winding_widget", None)
    if widget is None:
        return
    active = not widget.is_zoom_box_active()
    widget.zoom_box_activate(active)
    zp = getattr(app, "zoom_panel", None)
    if zp is not None and hasattr(zp, "highlight_box_mode"):
        zp.highlight_box_mode(active)
