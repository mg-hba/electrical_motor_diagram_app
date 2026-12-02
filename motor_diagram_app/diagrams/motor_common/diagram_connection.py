"""
================================================================================
File: diagrams/motor_common/diagram_connection.py
Purpose: Restore connections from JSON, connection mode helpers.
Version: 0.1.5
================================================================================
"""

from services.json_manager import json_manager
from diagrams.motor_common.diagram_labels import update_phase_labels


def restore_connections_from_project(diagram):
    if json_manager.project_data is None:
        diagram.connection.clear_for_new_project()
        return
    diagram.connection.load_from_json(json_manager)


def set_connection_mode(diagram, active):
    diagram.connection.set_active(active)
    if active:
        diagram.connection.load_from_json(json_manager)
    diagram._rebuild_all()


def handle_connection_touch_down(diagram, touch):
    if not diagram.connection.active:
        return False
    world_x, world_y_raw = diagram.screen_to_world(*touch.pos)
    shift = getattr(diagram.connection, "shift_y", 0.0)
    world_y = world_y_raw - shift
    result = diagram.connection.handle_touch_down_world(
        world_x, world_y, diagram.SCREEN_scale, diagram.GRID_cell_size_px
    )
    if result:
        diagram.connection.apply_hit(result)
        diagram._rebuild_all()
        update_phase_labels(diagram)
        return True
    return False