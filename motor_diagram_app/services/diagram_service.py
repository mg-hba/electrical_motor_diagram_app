"""
================================================================================
File: app/diagram_service.py
Purpose: Diagram creation, draw/reset/rotate, zoom operations, and diagnostics.
Version: 0.1.4
================================================================================
"""

from datetime import datetime
import os

from diagrams.single_layer.single_layer import SingleLayerMotorDiagram
from diagrams.two_layer.two_layer import TwoLayerMotorDiagram
from services.json_manager import json_manager
from services.mode_coordinator import deactivate_other_toggles, sync_tool_views
from services.status_service import update_status_bars
from ui.notifications import show_error, show_success


def _real_app(app):
    return getattr(app, "app", None) or app


def create_diagram_widget(app):
    real = _real_app(app)
    winding_type = "two_layer"
    if json_manager.project_data:
        winding_type = json_manager.project_data.get("winding_type", "two_layer")
    if winding_type == "single_layer":
        widget = SingleLayerMotorDiagram(size_hint=(1, 1))
    else:
        widget = TwoLayerMotorDiagram(size_hint=(1, 1))
    real.current_winding_type = winding_type
    return widget


def recreate_diagram_widget(app):
    real = _real_app(app)
    winding_type = "two_layer"
    if json_manager.project_data:
        winding_type = json_manager.project_data.get("winding_type", "two_layer")

    existing = getattr(real, "winding_widget", None)
    drow_bar = getattr(real, "drow_bar", None)
    host_container = (
        drow_bar.layout_container if drow_bar is not None else getattr(real, "root", None)
    )

    target_cls = (
        SingleLayerMotorDiagram if winding_type == "single_layer"
        else TwoLayerMotorDiagram
    )

    if isinstance(existing, target_cls) and host_container is not None and existing.parent is host_container:
        if hasattr(existing, "cancel_pending_auto_fit"):
            existing.cancel_pending_auto_fit()
        existing.clear_caches()
        try:
            existing.refresh_paper_dimensions(fit=False)
        except TypeError:
            existing.refresh_paper_dimensions()
        real.current_winding_type = winding_type
        return existing

    if existing is not None:
        if hasattr(existing, "cancel_pending_auto_fit"):
            existing.cancel_pending_auto_fit()
        if existing.parent is not None:
            try:
                existing.parent.remove_widget(existing)
            except Exception:
                pass

    real.winding_widget = create_diagram_widget(real)
    real.current_winding_type = winding_type
    if drow_bar is not None:
        drow_bar.set_diagram_widget(real.winding_widget)
    elif host_container is not None:
        host_container.add_widget(real.winding_widget)
    return real.winding_widget


def draw_project_diagram(app, _instance=None):
    real = _real_app(app)
    if not json_manager.project_data:
        show_error("Please load a project first", 3)
        return

    filepath = json_manager.current_project_file
    if filepath and os.path.exists(filepath):
        json_manager.load_project_data(filepath)

    project_data = json_manager.project_data
    if not project_data:
        show_error("Please load a project first", 3)
        return

    try:
        all_slots = int(project_data.get("all_slots", 60))
        poles = int(project_data.get("poles", 4))
    except Exception:
        show_error("Invalid motor parameters", 3)
        return

    if all_slots < 6:
        show_error("All slots must be at least 6", 3)
        return
    if poles <= 0 or all_slots % poles != 0:
        show_error(
            f"Slots ({all_slots}) must be divisible by Poles ({poles})",
            3,
        )
        return

    group_name = json_manager.get_active_group_name()
    group_data = project_data.get(group_name, {})
    span_chained = group_data.get("coil_span_chained", 11)
    span_concentric = group_data.get("coil_span_concentric", 9)

    recreate_diagram_widget(real)

    try:
        real.winding_widget.set_parameters(
            all_slots,
            poles,
            coil_span_chained=span_chained,
            coil_span_concentric=span_concentric,
        )
    except Exception as error:
        show_error("Draw error: " + str(error), 3)
        return

    update_status_bars(real)


def reset_diagram(app, _instance=None):
    real = _real_app(app)
    if getattr(real, "connection_panel", None) is not None:
        return
    if getattr(real, "edit_diagram_panel", None) is not None:
        return
    deactivate_other_toggles(real)
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.clear_diagram()
        widget.auto_fit()
    from services.connection_service import close_connection_mode
    close_connection_mode(real)


def rotate_diagram(app, _instance=None):
    real = _real_app(app)
    if getattr(real, "connection_panel", None) is not None:
        return
    if getattr(real, "edit_diagram_panel", None) is not None:
        return
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.toggle_rotation()


def zoom_all(app):
    real = _real_app(app)
    deactivate_other_toggles(real)
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.zoom_all()


def zoom_in(app):
    real = _real_app(app)
    deactivate_other_toggles(real)
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.zoom_in(widget._get_zoom_anchor())


def zoom_out(app):
    real = _real_app(app)
    deactivate_other_toggles(real)
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.zoom_out(widget._get_zoom_anchor())


def zoom_back(app):
    real = _real_app(app)
    deactivate_other_toggles(real)
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.zoom_back()


def zoom_redo(app):
    real = _real_app(app)
    deactivate_other_toggles(real)
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.zoom_redo()


def zoom_reset(app):
    real = _real_app(app)
    deactivate_other_toggles(real)
    widget = getattr(real, "winding_widget", None)
    if widget is not None:
        widget.zoom_reset()


def toggle_zoom_box(app):
    real = _real_app(app)
    widget = getattr(real, "winding_widget", None)
    if widget is None:
        return
    active = not widget.is_zoom_box_active()
    if active:
        deactivate_other_toggles(real, keep="zoom_box")
    widget.zoom_box_activate(active)
    sync_tool_views(real)


def run_coordinate_diagnostic(app):
    real = _real_app(app)
    report_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "diagnose_output.txt",
    )

    lines = [
        "=" * 70,
        f"COORDINATE DIAGNOSTIC — {datetime.now().strftime('%H:%M:%S')}",
        "=" * 70,
    ]

    widget = getattr(real, "winding_widget", None)
    if widget is None:
        lines.append("ERROR: No winding widget")
        _write_report(report_path, lines)
        return

    lines.append("\nDIAGRAM STATE:")
    lines.append(f"  SCREEN_scale:      {widget.SCREEN_scale:.4f}")
    lines.append(f"  SCREEN_offset_x:   {widget.SCREEN_offset_x:.2f}")
    lines.append(f"  SCREEN_offset_y:   {widget.SCREEN_offset_y:.2f}")
    lines.append(f"  GRID_cell_size_px: {widget.GRID_cell_size_px:.4f}")
    lines.append(f"  GRID_x_min/max:    {widget.GRID_x_min} / {widget.GRID_x_max}")
    lines.append(f"  GRID_y_min/max:    {widget.GRID_y_min:.2f} / {widget.GRID_y_max:.2f}")
    lines.append(f"  PAGE_width_px:     {widget.PAGE_width_px}")
    lines.append(f"  PAGE_height_px:    {widget.PAGE_height_px}")

    v = widget.zoom_controller.view
    lines.append("\nVIEW STATE:")
    lines.append(f"  screen_scale:      {v.screen_scale:.4f}")
    lines.append(f"  offset_x:          {v.offset_x:.2f}")
    lines.append(f"  offset_y:          {v.offset_y:.2f}")
    lines.append(f"  cell_size_px:      {v.cell_size_px:.4f}")
    lines.append(f"  grid_x_min:        {v.grid_x_min}")
    lines.append(f"  grid_x_max:        {getattr(v, 'grid_x_max', 'MISSING')}")
    lines.append(f"  grid_y_min:        {v.grid_y_min:.2f}")
    lines.append(f"  grid_y_max:        {getattr(v, 'grid_y_max', 'MISSING')}")
    lines.append("=" * 70)

    _write_report(report_path, lines)
    show_success("Diagnostic saved to diagnose_output.txt", 3)


def _write_report(path, lines):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    except Exception as e:
        print(f"Write failed: {e}")
