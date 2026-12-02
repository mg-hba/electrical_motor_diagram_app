"""
================================================================================
File: forms/open_save_form.py
Purpose: Open / Save project JSON file browser form.
Version: 0.1.4
================================================================================
"""

import json
import os

from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from forms.browser_helpers import (
    add_indented_row,
    find_valid_project_json,
    populate_folder_headers,
)
from services.json_manager import json_manager
from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from ui.notifications import show_confirm, show_error, show_success
from utils.theme import Theme
from version import __version__


def _get_start_path():
    for candidate in (
        json_manager.get_default_directory(),
        json_manager.get_current_directory(),
        "/storage/emulated/0/Documents",
        os.path.expanduser("~/Documents"),
        os.getcwd(),
    ):
        if candidate and os.path.exists(candidate):
            return candidate
    return os.getcwd()


def _default_filename(project_data):
    if not project_data:
        return "motor_project.json"
    name = project_data.get("project_name", "project").strip().replace(" ", "_")
    power = project_data.get("nominal_power", "0").strip()
    try:
        speed = 6000 // int(project_data.get("poles", 0))
    except Exception:
        speed = 0
    return f"{name}_{power}kw_{speed}rpm.json"


def build_open_save_form(form: FormWindow):
    p = form.config.payload
    mode = p.get("mode", "open")
    project_data = p.get("project_data")
    on_complete = p.get("on_complete_callback")

    state = {
        "current_path": _get_start_path(),
        "selected_file": None,
    }

    addr = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
    addr.add_widget(
        Label(
            text="Path:",
            size_hint_x=None,
            width=dp(42),
            font_size=Theme.FONT_SMALL,
            color=Theme.TEXT_PRIMARY,
        )
    )
    address_input = TextInput(
        text=state["current_path"],
        multiline=False,
        font_size=Theme.FONT_SMALL,
        size_hint_x=1,
        background_color=Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
    )
    addr.add_widget(address_input)

    scroll = ScrollView(size_hint_y=1)
    file_list = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
    file_list.bind(minimum_height=file_list.setter("height"))
    scroll.add_widget(file_list)

    nav = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))

    info_bar = BoxLayout(size_hint_y=None, height=dp(26), padding=[dp(8), 0, dp(8), 0])
    with info_bar.canvas.before:
        Color(*Theme.SECTION_BG)
        ibg = RoundedRectangle(pos=info_bar.pos, size=info_bar.size, radius=[dp(4)])
    info_bar.bind(
        pos=lambda i, _v: setattr(ibg, "pos", i.pos),
        size=lambda i, _v: setattr(ibg, "size", i.size),
    )
    selected_label = Label(
        text="Selected: None",
        font_size=Theme.FONT_TINY,
        color=Theme.TEXT_SECONDARY,
        halign="center",
        valign="middle",
    )
    selected_label.bind(size=lambda i, v: setattr(i, "text_size", v))
    info_bar.add_widget(selected_label)

    name_bar = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
    name_bar.add_widget(
        Label(
            text="File Name:",
            font_size=Theme.FONT_SMALL,
            size_hint_x=0.24,
            color=Theme.TEXT_PRIMARY,
            halign="right",
            valign="middle",
        )
    )
    file_name_input = TextInput(
        text="" if mode == "open" else _default_filename(project_data),
        multiline=False,
        font_size=Theme.FONT_BODY,
        size_hint_x=0.76,
        disabled=(mode == "open"),
        background_color=Theme.INPUT_DISABLED_BG if mode == "open" else Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
    )
    name_bar.add_widget(file_name_input)

    def _apply_auto_select(folder_path):
        auto_file = find_valid_project_json(folder_path)
        if auto_file:
            state["selected_file"] = auto_file
            selected_label.text = "Selected: " + auto_file
            file_name_input.text = auto_file
        else:
            state["selected_file"] = None
            selected_label.text = "Selected: None"
            if mode == "open":
                file_name_input.text = ""

    def _navigate_to(target_path, auto_select=False):
        if not target_path or not os.path.isdir(target_path):
            return
        state["current_path"] = target_path
        address_input.text = target_path
        if auto_select:
            _apply_auto_select(target_path)
        else:
            state["selected_file"] = None
            selected_label.text = "Selected: None"
            if mode == "open":
                file_name_input.text = ""
        _refresh()

    def _refresh():
        button_manager.clear_scope(f"{form.scope_id}:list")
        file_list.clear_widgets()
        try:
            content_indent = populate_folder_headers(
                file_list,
                state["current_path"],
                on_navigate_parent=lambda p: _navigate_to(p, auto_select=False),
                on_refresh_current=_refresh,
                scope=f"{form.scope_id}:list",
                row_height=34,
            )

            items = os.listdir(state["current_path"])
            dirs = sorted(
                [d for d in items if os.path.isdir(os.path.join(state["current_path"], d))],
                key=str.lower,
            )
            jsons = sorted(
                [
                    f
                    for f in items
                    if f.endswith(".json") and os.path.isfile(os.path.join(state["current_path"], f))
                ],
                key=str.lower,
            )
            others = sorted(
                [
                    f
                    for f in items
                    if not os.path.isdir(os.path.join(state["current_path"], f))
                    and not f.endswith(".json")
                ],
                key=str.lower,
            )

            for d in dirs:
                btn = button_manager.create_list_button(
                    text=d + "/",
                    icon_name="open_file",
                    style="list_item_dir",
                    height=38,
                    on_press=lambda _b, n=d: _enter_folder(n),
                    scope=f"{form.scope_id}:list",
                )
                add_indented_row(file_list, btn, indent_dp=content_indent, row_height_dp=dp(38))
            for f in jsons:
                sel = f == state["selected_file"]
                btn = button_manager.create_list_button(
                    text=f,
                    style="list_item_selected" if sel else "list_item",
                    height=38,
                    on_press=lambda _b, n=f: _select_file(n),
                    scope=f"{form.scope_id}:list",
                )
                add_indented_row(file_list, btn, indent_dp=content_indent, row_height_dp=dp(38))
            for f in others:
                btn = button_manager.create_list_button(
                    text=f,
                    style="disabled",
                    height=34,
                    font_size=Theme.FONT_TINY,
                    scope=f"{form.scope_id}:list",
                )
                add_indented_row(file_list, btn, indent_dp=content_indent, row_height_dp=dp(34))
        except Exception as exc:
            file_list.add_widget(
                Label(
                    text="Error: " + str(exc),
                    color=Theme.ERROR_TEXT,
                    size_hint_y=None,
                    height=dp(36),
                )
            )

    def _select_file(name):
        state["selected_file"] = name
        selected_label.text = "Selected: " + name
        file_name_input.text = name
        _refresh()

    def _enter_folder(name):
        new_p = os.path.join(state["current_path"], name)
        if os.path.isdir(new_p):
            _navigate_to(new_p, auto_select=True)

    def _go_back(_b=None):
        norm = os.path.normpath(state["current_path"])
        parent = os.path.dirname(norm)
        if parent and parent != norm:
            _navigate_to(parent, auto_select=False)

    def _go_home(_b=None):
        home = _get_start_path()
        _navigate_to(home, auto_select=(mode == "open"))

    def _go_to_path(_b=None):
        p_txt = address_input.text.strip()
        if os.path.exists(p_txt) and os.path.isdir(p_txt):
            _navigate_to(p_txt, auto_select=True)
        else:
            show_error("Path does not exist", 2)

    def _set_default(_b=None):
        p_txt = address_input.text.strip()
        if os.path.exists(p_txt) and os.path.isdir(p_txt):
            json_manager.set_default_directory(p_txt)
            show_success("Default: " + os.path.basename(p_txt), 2)
        else:
            show_error("Invalid path", 2)

    def _create_folder(_b=None):
        def _submit(name, _prompt_form):
            if not name:
                show_error("Enter folder name", 2)
                return False
            try:
                os.makedirs(os.path.join(state["current_path"], name), exist_ok=True)
                _refresh()
                show_success("Folder created: " + name, 2)
                return True
            except Exception as exc:
                show_error("Failed: " + str(exc), 2)
                return False

        form_manager.open_prompt(
            title="NEW FOLDER",
            label="Folder name:",
            confirm_text="Create",
            icon="new_folder",
            on_submit=_submit,
        )

    addr.add_widget(
        button_manager.create_icon_button(
            icon_name="go",
            text="Go",
            style="primary",
            size=(36, 34),
            on_press=_go_to_path,
            scope=form.scope_id,
        )
    )
    addr.add_widget(
        button_manager.create_icon_button(
            icon_name="home",
            text="Home",
            style="neutral",
            size=(36, 34),
            on_press=_go_home,
            scope=form.scope_id,
        )
    )
    addr.add_widget(
        button_manager.create_icon_button(
            icon_name="set_default",
            text="Def",
            style="card_action",
            size=(44, 34),
            on_press=_set_default,
            scope=form.scope_id,
        )
    )

    nav.add_widget(
        button_manager.create_icon_text_button(
            text="Back",
            icon_name="back",
            style="neutral",
            height=36,
            icon_size=18,
            font_size=Theme.FONT_SMALL,
            on_press=_go_back,
            scope=form.scope_id,
        )
    )
    nav.add_widget(
        button_manager.create_icon_text_button(
            text="New Folder",
            icon_name="new_folder",
            style="primary",
            height=36,
            icon_size=18,
            font_size=Theme.FONT_SMALL,
            on_press=_create_folder,
            scope=form.scope_id,
        )
    )

    form.body_container.add_widget(addr)
    form.body_container.add_widget(nav)
    form.body_container.add_widget(scroll)
    form.body_container.add_widget(info_bar)
    form.body_container.add_widget(name_bar)

    def _open_file(f):
        if not state["selected_file"]:
            show_error("Please select a JSON file first", 2)
            return
        full_path = os.path.join(state["current_path"], state["selected_file"])
        data = json_manager.load_project_data(full_path)
        if not data:
            show_error("Failed to load file", 2)
            return
        parent_folder = os.path.dirname(full_path)
        if "active_pattern" not in data:
            data["active_pattern"] = "lap"
        json_manager.project_data = data
        json_manager.ensure_group_structure()
        json_manager.update_project_settings(
            file_path=full_path,
            file_name=state["selected_file"],
            directory=parent_folder,
            paper_size=data.get("paper_size", "A4"),
            orientation=data.get("orientation", "Portrait"),
        )
        json_manager.current_project_file = full_path
        if on_complete:
            on_complete("open", data, full_path)
        show_success("Loaded: " + state["selected_file"], 2)
        f.close_form()

    def _write_project(project_folder, full_path, filename, f):
        try:
            os.makedirs(project_folder, exist_ok=True)
            project_data["file_path"] = full_path
            project_data["directory"] = project_folder
            project_data["version"] = __version__
            for g in ("chained", "concentric"):
                if g not in project_data:
                    project_data[g] = {
                        "winding_type": "two_layer",
                        "coil_pattern": "lap" if g == "chained" else "concentric",
                        "coil_span_chained": 11,
                        "coil_span_concentric": 9,
                        "coils_per_pole_values": [],
                        "wire_points": [],
                    }
                conn_key = f"{g}_connection"
                if conn_key not in project_data[g]:
                    project_data[g][conn_key] = {
                        "nodes": [],
                        "source_ports": {},
                        "lines": [],
                        "phase_endpoints": {},
                    }
            with open(full_path, "w", encoding="utf-8") as fp:
                json.dump(project_data, fp, indent=4, ensure_ascii=False)
            json_manager.update_project_settings(
                file_path=full_path,
                file_name=filename,
                directory=project_folder,
                paper_size=project_data.get("paper_size", "A4"),
                orientation=project_data.get("orientation", "Portrait"),
            )
            json_manager.current_project_file = full_path
            if on_complete:
                on_complete("save", project_data, full_path)
            show_success("Saved: " + filename, 2)
            f.close_form()
        except Exception as exc:
            show_error("Failed to save: " + str(exc), 2)

    def _save_file(f):
        if not project_data:
            show_error("No project data to save", 2)
            return
        filename = file_name_input.text.strip()
        if not filename:
            show_error("Please enter a file name", 2)
            return
        if not filename.endswith(".json"):
            filename += ".json"
        folder_name = filename[:-5]
        if not folder_name:
            show_error("Invalid file name", 2)
            return
        project_folder = os.path.join(state["current_path"], folder_name)
        full_path = os.path.join(project_folder, filename)

        if os.path.exists(project_folder) or os.path.exists(full_path):
            show_confirm(
                f'Project "{folder_name}" already exists.\nDo you want to overwrite it?',
                on_confirm=lambda: _write_project(project_folder, full_path, filename, f),
                on_cancel=lambda: setattr(file_name_input, "focus", True),
                title="OVERWRITE",
            )
            return
        _write_project(project_folder, full_path, filename, f)

    primary_action = (
        FormAction(
            text="Open",
            icon="open_file",
            style="success",
            close_on_press=False,
            on_press=_open_file,
        )
        if mode == "open"
        else FormAction(
            text="Save",
            icon="save",
            style="primary",
            close_on_press=False,
            on_press=_save_file,
        )
    )
    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            primary_action,
        ]
    )
    if mode == "open":
        _apply_auto_select(state["current_path"])
    _refresh()


def show_open_save_dialog(mode="open", project_data=None, on_complete_callback=None):
    title = "OPEN PROJECT" if mode == "open" else "SAVE PROJECT"
    icon = "open_file" if mode == "open" else "save"
    return form_manager.open_form(
        FormType.OPEN_SAVE,
        FormConfig(
            title=title,
            icon=icon,
            size_preset="large",
            auto_dismiss=False,
            state_key=f"open_save_{mode}",
            payload={
                "mode": mode,
                "project_data": project_data,
                "on_complete_callback": on_complete_callback,
            },
        ),
    )
