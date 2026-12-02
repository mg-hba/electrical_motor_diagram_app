"""
================================================================================
File: forms/import_form.py
Purpose: External file import form.
Version: 0.1.4
================================================================================
"""

import os

from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from services.importers.importer_registry import ImporterRegistry
from services.json_manager import json_manager
from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from ui.notifications import show_error, show_info
from utils.theme import Theme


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


def build_import_form(form: FormWindow):
    on_import = form.config.payload.get("on_import")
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

    selected_bar = BoxLayout(size_hint_y=None, height=dp(28), padding=[dp(8), 0, dp(8), 0])
    with selected_bar.canvas.before:
        Color(*Theme.SECTION_BG)
        sbg = RoundedRectangle(pos=selected_bar.pos, size=selected_bar.size, radius=[dp(4)])
    selected_bar.bind(
        pos=lambda i, _v: setattr(sbg, "pos", i.pos),
        size=lambda i, _v: setattr(sbg, "size", i.size),
    )
    selected_label = Label(
        text="Select a file to import",
        font_size=Theme.FONT_TINY,
        color=Theme.TEXT_SECONDARY,
        halign="center",
        valign="middle",
    )
    selected_label.bind(size=lambda i, v: setattr(i, "text_size", v))
    selected_bar.add_widget(selected_label)

    supported_exts = ", ".join(ImporterRegistry.all_extensions())
    supported_lbl = Label(
        text="Supported: " + supported_exts,
        font_size=Theme.FONT_TINY_EXTRA,
        color=Theme.TEXT_MUTED,
        size_hint_y=None,
        height=dp(18),
    )

    def _refresh():
        button_manager.clear_scope(f"{form.scope_id}:list")
        file_list.clear_widgets()
        try:
            items = os.listdir(state["current_path"])
            dirs = sorted(
                [d for d in items if os.path.isdir(os.path.join(state["current_path"], d))],
                key=str.lower,
            )
            supported = set(ImporterRegistry.all_extensions())
            files = sorted(
                [
                    f
                    for f in items
                    if os.path.isfile(os.path.join(state["current_path"], f))
                    and f.rsplit(".", 1)[-1].lower() in supported
                ],
                key=str.lower,
            )
            for d in dirs:
                file_list.add_widget(
                    button_manager.create_list_button(
                        text=d + "/",
                        icon_name="open_file",
                        style="list_item_dir",
                        height=38,
                        on_press=lambda _b, n=d: _enter_folder(n),
                        scope=f"{form.scope_id}:list",
                    )
                )
            for f in files:
                sel = f == state["selected_file"]
                file_list.add_widget(
                    button_manager.create_list_button(
                        text=f,
                        style="list_item_selected" if sel else "list_item",
                        height=38,
                        on_press=lambda _b, n=f: _select_file(n),
                        scope=f"{form.scope_id}:list",
                    )
                )
            if not dirs and not files:
                file_list.add_widget(
                    Label(
                        text="No supported files in this folder",
                        color=Theme.TEXT_MUTED,
                        size_hint_y=None,
                        height=dp(40),
                    )
                )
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
        _refresh()

    def _enter_folder(name):
        new_p = os.path.join(state["current_path"], name)
        if os.path.isdir(new_p):
            state["current_path"] = new_p
            state["selected_file"] = None
            address_input.text = new_p
            selected_label.text = "Select a file to import"
            _refresh()

    def _go_back(_b=None):
        parent = os.path.dirname(state["current_path"])
        if parent and parent != state["current_path"]:
            state["current_path"] = parent
            state["selected_file"] = None
            address_input.text = parent
            selected_label.text = "Select a file to import"
            _refresh()

    def _go_to_path(_b=None):
        p = address_input.text.strip()
        if os.path.exists(p) and os.path.isdir(p):
            state["current_path"] = p
            state["selected_file"] = None
            selected_label.text = "Select a file to import"
            _refresh()
        else:
            show_error("Path does not exist", 2)

    addr.add_widget(
        button_manager.create_icon_button(
            icon_name="go",
            text="Go",
            style="primary",
            size=(38, 36),
            on_press=_go_to_path,
            name=f"{form.form_id}_go",
            scope=form.scope_id,
        )
    )
    addr.add_widget(
        button_manager.create_icon_button(
            icon_name="back",
            text="Back",
            style="neutral",
            size=(38, 36),
            on_press=_go_back,
            name=f"{form.form_id}_back",
            scope=form.scope_id,
        )
    )

    form.body_container.add_widget(addr)
    form.body_container.add_widget(scroll)
    form.body_container.add_widget(selected_bar)
    form.body_container.add_widget(supported_lbl)

    def _do_import(_f):
        if not state["selected_file"]:
            show_error("Please select a file first", 2)
            return
        ext = state["selected_file"].rsplit(".", 1)[-1].lower()
        importer = ImporterRegistry.get(ext)
        if importer is None:
            show_error("Unsupported format: ." + ext, 2)
            return
        full_path = os.path.join(state["current_path"], state["selected_file"])
        show_info(
            f"Import for .{ext} will be available in a later version.\nFile: {state['selected_file']}",
            4,
            title="COMING SOON",
        )
        if on_import:
            on_import(full_path, importer)

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            FormAction(
                text="Import",
                icon="import",
                style="success",
                close_on_press=False,
                on_press=_do_import,
            ),
        ]
    )
    _refresh()


def show_import_dialog(on_import=None):
    return form_manager.open_form(
        FormType.IMPORT,
        FormConfig(
            title="IMPORT PROJECT",
            icon="import",
            size_preset="large",
            auto_dismiss=False,
            payload={"on_import": on_import},
        ),
    )
