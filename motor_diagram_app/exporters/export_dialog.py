import os
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from managers.json_manager import json_manager
from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from ui.notifications import show_error, show_success
from utils.theme import Theme


def _get_start_path():
    for candidate in (
        json_manager.get_current_directory(),
        "/storage/emulated/0/Documents",
        os.path.expanduser("~/Documents"),
        os.getcwd(),
    ):
        if candidate and os.path.exists(candidate):
            return candidate
    return os.getcwd()


def build_export_dialog(form: FormWindow):
    diagram_widget = form.config.payload.get("diagram_widget")
    project_name = json_manager.get_current_project_name()
    default_base = project_name.replace(".json", "") if project_name else "motor_winding"

    state = {
        "current_path": _get_start_path(),
        "format": "svg",
        "dpi": 300,
        "quality": 95,
    }
    all_formats = ["svg", "pdf", "eps", "dxf", "png", "jpg"]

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

    def _refresh():
        button_manager.clear_scope(f"{form.scope_id}:list")
        file_list.clear_widgets()
        try:
            items = os.listdir(state["current_path"])
            dirs = sorted(
                [d for d in items if os.path.isdir(os.path.join(state["current_path"], d))],
                key=str.lower,
            )
            files = sorted(
                [f for f in items if not os.path.isdir(os.path.join(state["current_path"], f))],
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
                file_list.add_widget(
                    button_manager.create_list_button(
                        text=f,
                        style="list_item",
                        height=36,
                        scope=f"{form.scope_id}:list",
                    )
                )
        except Exception as e:
            file_list.add_widget(
                Label(
                    text="Error: " + str(e),
                    color=Theme.ERROR_TEXT,
                    size_hint_y=None,
                    height=dp(36),
                )
            )

    def _enter_folder(name):
        new_p = os.path.join(state["current_path"], name)
        if os.path.isdir(new_p):
            state["current_path"] = new_p
            address_input.text = new_p
            _refresh()

    def _go_back(_b=None):
        parent = os.path.dirname(state["current_path"])
        if parent and parent != state["current_path"]:
            state["current_path"] = parent
            address_input.text = parent
            _refresh()

    def _go_to_path(_b=None):
        p_txt = address_input.text.strip()
        if os.path.exists(p_txt) and os.path.isdir(p_txt):
            state["current_path"] = p_txt
            _refresh()
        else:
            show_error("Path does not exist", 2)

    def _new_folder(_b=None):
        def _submit(name, _prompt_form):
            if not name:
                show_error("Enter folder name", 2)
                return False
            try:
                os.makedirs(os.path.join(state["current_path"], name), exist_ok=True)
                _refresh()
                show_success("Folder created: " + name, 2)
                return True
            except Exception as e:
                show_error("Failed: " + str(e), 2)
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
            size=(38, 36),
            on_press=_go_to_path,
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
            scope=form.scope_id,
        )
    )

    options_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
    options_row.add_widget(
        button_manager.create_icon_text_button(
            text="New Folder",
            icon_name="new_folder",
            style="primary",
            height=38,
            width=136,
            icon_size=18,
            font_size=Theme.FONT_SMALL,
            on_press=_new_folder,
            scope=form.scope_id,
        )
    )
    options_row.add_widget(
        Label(
            text="Format:",
            size_hint_x=None,
            width=dp(56),
            font_size=Theme.FONT_SMALL,
            color=Theme.TEXT_PRIMARY,
        )
    )
    format_spinner = Spinner(
        text=state["format"],
        values=all_formats,
        size_hint_x=1,
        font_size=Theme.FONT_BODY,
    )
    format_spinner.bind(text=lambda _s, txt: state.__setitem__("format", txt))
    options_row.add_widget(format_spinner)
    options_row.add_widget(
        Label(
            text="DPI: 300",
            size_hint_x=None,
            width=dp(62),
            font_size=Theme.FONT_TINY,
            color=Theme.TEXT_SECONDARY,
        )
    )

    form.body_container.add_widget(addr)
    form.body_container.add_widget(scroll)
    form.body_container.add_widget(options_row)

    def _save_as(f):
        fmt = state["format"]
        default_name = f"{default_base}.{fmt}"

        def _submit(filename, prompt_form):
            fname = filename or default_name
            if not fname.endswith("." + fmt):
                fname += "." + fmt
            full = os.path.join(state["current_path"], fname)
            prompt_form.close_form()
            try:
                q = int(state["quality"]) if fmt in ("jpg", "jpeg") else 95
                ok = diagram_widget.save_diagram(full, fmt, dpi=state["dpi"], quality=q)
                if ok:
                    show_success("Saved: " + os.path.basename(full), 2)
                    f.close_form()
                else:
                    show_error("Failed to save file", 3)
            except Exception as e:
                show_error("Failed: " + str(e), 3)
            return False

        form_manager.open_prompt(
            title="SAVE AS",
            label="File name:",
            initial_text=default_name,
            confirm_text="Save",
            icon="save",
            on_submit=_submit,
        )

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            FormAction(
                text="Save",
                icon="save",
                style="success",
                close_on_press=False,
                on_press=_save_as,
            ),
        ]
    )
    _refresh()


class ExportDialog:
    """Compatibility wrapper opening Export form via FormBuilder."""

    def __init__(self, diagram_widget):
        self.diagram_widget = diagram_widget

    def open(self):
        return form_manager.open_form(
            FormType.EXPORT,
            FormConfig(
                title="EXPORT DIAGRAM",
                icon="export",
                size_preset="large",
                auto_dismiss=False,
                payload={"diagram_widget": self.diagram_widget},
            ),
        )
