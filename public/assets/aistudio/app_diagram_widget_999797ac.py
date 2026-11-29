"""
================================================================================
File: app/app_diagram_widget.py
Purpose: Create or reuse the winding diagram widget cleanly.
Version: 0.1.5
================================================================================
"""

from diagrams.two_layer.two_layer import TwoLayerMotorDiagram
from diagrams.single_layer.single_layer import SingleLayerMotorDiagram
from managers.json_manager import json_manager


def create_diagram_widget(app):
    winding_type = "two_layer"
    if json_manager.project_data:
        winding_type = json_manager.project_data.get(
            "winding_type", "two_layer"
        )
    if winding_type == "single_layer":
        widget = SingleLayerMotorDiagram(size_hint=(1, 1))
    else:
        widget = TwoLayerMotorDiagram(size_hint=(1, 1))
    app.current_winding_type = winding_type
    return widget


def recreate_diagram_widget(app):
    winding_type = "two_layer"
    if json_manager.project_data:
        winding_type = json_manager.project_data.get(
            "winding_type", "two_layer"
        )

    existing = getattr(app, "winding_widget", None)
    target_cls = (
        SingleLayerMotorDiagram if winding_type == "single_layer"
        else TwoLayerMotorDiagram
    )

    if isinstance(existing, target_cls) and existing.parent is app.main_layout:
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
        try:
            app.main_layout.remove_widget(existing)
        except Exception:
            pass

    app.winding_widget = create_diagram_widget(app)
    app.current_winding_type = winding_type
    app.main_layout.add_widget(app.winding_widget)
    return app.winding_widget
