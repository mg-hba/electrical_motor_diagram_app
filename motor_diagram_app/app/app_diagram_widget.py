"""
================================================================================
File: app/app_diagram_widget.py
Purpose: Create or reuse the winding diagram widget inside drow_bar.layout_container.
================================================================================
"""

from diagrams.single_layer.single_layer import SingleLayerMotorDiagram
from diagrams.two_layer.two_layer import TwoLayerMotorDiagram
from managers.json_manager import json_manager


def create_diagram_widget(app):
    winding_type = "two_layer"
    if json_manager.project_data:
        winding_type = json_manager.project_data.get("winding_type", "two_layer")
    if winding_type == "single_layer":
        widget = SingleLayerMotorDiagram(size_hint=(1, 1))
    else:
        widget = TwoLayerMotorDiagram(size_hint=(1, 1))
    app.current_winding_type = winding_type
    return widget


def recreate_diagram_widget(app):
    winding_type = "two_layer"
    if json_manager.project_data:
        winding_type = json_manager.project_data.get("winding_type", "two_layer")

    existing = getattr(app, "winding_widget", None)
    drow_bar = getattr(app, "drow_bar", None)
    host_container = drow_bar.layout_container if drow_bar is not None else getattr(app, "root", None)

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
        app.current_winding_type = winding_type
        return existing

    if existing is not None:
        if hasattr(existing, "cancel_pending_auto_fit"):
            existing.cancel_pending_auto_fit()
        if existing.parent is not None:
            try:
                existing.parent.remove_widget(existing)
            except Exception:
                pass

    app.winding_widget = create_diagram_widget(app)
    app.current_winding_type = winding_type
    if drow_bar is not None:
        drow_bar.set_diagram_widget(app.winding_widget)
    elif host_container is not None:
        host_container.add_widget(app.winding_widget)
    return app.winding_widget
