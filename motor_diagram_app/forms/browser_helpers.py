"""
================================================================================
File: forms/browser_helpers.py
Purpose: Shared hierarchical folder-browser rendering (parent/current folder rows,
         indented folder contents) and valid project JSON auto-detection for
         Open, Save, and Export forms.
Version: 0.1.6
================================================================================
"""

import json
import os
from typing import Optional

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout

from ui.button_manager import button_manager

_PROJECT_SIGNATURE_KEYS = (
    "project_name",
    "all_slots",
    "poles",
    "winding_type",
    "chained",
    "concentric",
)


def is_valid_project_json(filepath: str) -> bool:
    """Return True if filepath is a valid, non-empty motor project JSON object."""
    if not filepath or not filepath.lower().endswith(".json") or not os.path.isfile(filepath):
        return False
    try:
        with open(filepath, "r", encoding="utf-8") as fp:
            data = json.load(fp)
    except Exception:
        return False
    if not isinstance(data, dict) or not data:
        return False
    return any(k in data for k in _PROJECT_SIGNATURE_KEYS)


def find_valid_project_json(folder_path: str) -> Optional[str]:
    """Return auto-selectable valid project JSON filename inside folder_path, or None."""
    if not folder_path or not os.path.isdir(folder_path):
        return None
    try:
        items = sorted(os.listdir(folder_path), key=str.lower)
    except Exception:
        return None

    valid_jsons = [
        name
        for name in items
        if name.lower().endswith(".json")
        and is_valid_project_json(os.path.join(folder_path, name))
    ]
    if not valid_jsons:
        return None

    folder_name = os.path.basename(os.path.normpath(folder_path))
    preferred = f"{folder_name}.json"
    for name in valid_jsons:
        if name.lower() == preferred.lower():
            return name

    if len(valid_jsons) == 1:
        return valid_jsons[0]
    return None


def add_indented_row(file_list, widget, indent_dp: float = 0.0, row_height_dp: Optional[float] = None):
    """Add a browser row widget to file_list with optional left indentation."""
    if indent_dp <= 0:
        file_list.add_widget(widget)
        return widget

    row_h = float(row_height_dp) if row_height_dp is not None else float(getattr(widget, "height", dp(36)))
    wrapper = BoxLayout(
        orientation="horizontal",
        size_hint_y=None,
        height=row_h,
        padding=[dp(indent_dp), 0, 0, 0],
        spacing=0,
    )
    wrapper.add_widget(widget)
    file_list.add_widget(wrapper)
    return wrapper


def populate_folder_headers(
    file_list,
    current_path: str,
    on_navigate_parent,
    on_refresh_current,
    scope: str,
    row_height: int = 34,
) -> float:
    """Render parent [..] row and indented current [.] folder row; return child content indent dp."""
    norm_path = os.path.normpath(current_path) if current_path else ""
    parent = os.path.dirname(norm_path) if norm_path else ""
    has_parent = bool(parent and parent != norm_path)

    if has_parent:
        parent_name = os.path.basename(parent) or parent
        parent_btn = button_manager.create_list_button(
            text=f"[..] {parent_name}/",
            icon_name="back",
            style="neutral",
            height=row_height,
            on_press=lambda _b, p=parent: on_navigate_parent(p),
            scope=scope,
        )
        add_indented_row(file_list, parent_btn, indent_dp=0, row_height_dp=dp(row_height))

    curr_name = os.path.basename(norm_path) or norm_path or "/"
    curr_indent = 14 if has_parent else 0
    curr_btn = button_manager.create_list_button(
        text=f"[.] {curr_name}/",
        icon_name="open_file",
        style="card_action",
        height=row_height,
        on_press=lambda _b: on_refresh_current(),
        scope=scope,
    )
    add_indented_row(file_list, curr_btn, indent_dp=curr_indent, row_height_dp=dp(row_height))

    return 28 if has_parent else 14
