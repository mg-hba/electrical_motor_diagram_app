"""
================================================================================
File: core/connection/__init__.py
Purpose: Unified Port-Based Netlist connection package initializer.
Version: 0.1.5
================================================================================
"""

from core.connection.graph import ConnectionGraph
from core.connection.layer import ConnectionLayer
from core.connection.models import (
    ConflictInfo,
    ConnectionMode,
    ConnectionNode,
    WireLine,
    is_horizontal_coords,
    is_vertical_coords,
    point_in_rect,
    point_on_segment_interior,
    point_to_segment_distance,
    points_equal,
    ports_for_segment,
    segment_contained_in_rect,
    segment_intersects_rect,
)

__all__ = [
    "ConnectionMode",
    "ConnectionNode",
    "WireLine",
    "ConflictInfo",
    "ConnectionGraph",
    "ConnectionLayer",
    "points_equal",
    "point_to_segment_distance",
    "point_on_segment_interior",
    "is_horizontal_coords",
    "is_vertical_coords",
    "point_in_rect",
    "segment_intersects_rect",
    "segment_contained_in_rect",
    "ports_for_segment",
]