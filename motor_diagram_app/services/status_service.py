"""
================================================================================
File: app/status_service.py
Purpose: Sync MainForm subtitle and comment_bar with active motor project info.
Version: 0.1.4
================================================================================
"""

from diagrams.base.diagram_base import get_speed
from services.json_manager import json_manager


def update_status_bars(app):
    main_form = getattr(app, "main_form", None)
    comment_bar = getattr(app, "comment_bar", None)

    if not json_manager.project_data:
        summary = "No project loaded — tap Project or Menu to begin"
        if main_form is not None and hasattr(main_form, "set_comment"):
            main_form.set_comment(summary)
        if comment_bar is not None and hasattr(comment_bar, "set_text"):
            comment_bar.set_text(summary)
        return

    project_data = json_manager.project_data
    project_name = project_data.get("project_name", "---")
    nominal_power = project_data.get("nominal_power", "---")
    connection_type = project_data.get("connection_type", "---")
    all_slots = project_data.get("all_slots", "---")
    poles = project_data.get("poles", "---")

    group_name = json_manager.get_active_group_name()
    group_data = project_data.get(group_name, {})
    coil_span = group_data.get("coil_span_chained", "---")

    try:
        speed = get_speed(int(poles))
    except Exception:
        speed = "---"

    header_summary = (
        f"Motor: {project_name} | {nominal_power} kW | Conn: {connection_type}"
    )
    footer_summary = (
        f"Slots: {all_slots} | Poles: {poles} | Span: {coil_span} | Speed: {speed} RPM"
    )

    if main_form is not None and hasattr(main_form, "set_comment"):
        main_form.set_comment(header_summary)
    if comment_bar is not None and hasattr(comment_bar, "set_text"):
        comment_bar.set_text(f"{header_summary}   ||   {footer_summary}")
