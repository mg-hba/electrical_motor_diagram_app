import os

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from dialogs.project_setup.base_page import BasePage
from dialogs.project_setup.setup_sections import make_input, make_label, make_section
from managers.json_manager import json_manager
from ui.button_manager import button_manager
from ui.form_builder import FormAction
from utils.constants import PROJECT_SETUP_INPUT_HEIGHT, PROJECT_SETUP_LABEL_HEIGHT
from utils.theme import Theme


class PageSave(BasePage):

    title = "SAVE PROJECT"

    def __init__(self, open_mode=False, **kwargs):
        self.open_mode = open_mode
        if open_mode:
            self.title = "OPEN PROJECT"
        self.current_browse_path = None
        super().__init__(**kwargs)
        self.load_data({})
        self._refresh_file_list()

    def build_content(self):
        self.content.add_widget(self._build_path_section())
        self.content.add_widget(self._build_file_browser_section())
        self.content.add_widget(self._build_info_label())

    def _build_path_section(self):
        section = make_section("PROJECT LOCATION")

        path_row = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint_y=None,
            height=dp(PROJECT_SETUP_INPUT_HEIGHT + PROJECT_SETUP_LABEL_HEIGHT + 4),
        )
        path_row.add_widget(make_label("Path:"))

        path_input_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(4),
            size_hint_y=None,
            height=dp(PROJECT_SETUP_INPUT_HEIGHT),
        )

        self.path_input = make_input("")
        self.path_input.size_hint_x = 1
        self.path_input.bind(on_text_validate=self._on_path_enter)
        path_input_row.add_widget(self.path_input)

        path_input_row.add_widget(
            button_manager.create_icon_button(
                icon_name="go",
                text="Go",
                style="primary",
                size=(34, PROJECT_SETUP_INPUT_HEIGHT),
                on_press=lambda _x: self._go_to_path(),
                scope="page_save",
            )
        )
        path_input_row.add_widget(
            button_manager.create_icon_button(
                icon_name="home",
                text="Home",
                style="primary",
                size=(34, PROJECT_SETUP_INPUT_HEIGHT),
                on_press=lambda _x: self._go_home(),
                scope="page_save",
            )
        )
        path_input_row.add_widget(
            button_manager.create_icon_button(
                icon_name="set_default",
                text="Set Default",
                style="primary",
                size=(34, PROJECT_SETUP_INPUT_HEIGHT),
                on_press=lambda _x: self._set_default(),
                scope="page_save",
            )
        )

        path_row.add_widget(path_input_row)
        section.add_widget(path_row)

        name_row = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint_y=None,
            height=dp(PROJECT_SETUP_INPUT_HEIGHT + PROJECT_SETUP_LABEL_HEIGHT + 4),
        )
        name_row.add_widget(make_label("File Name:"))
        self.filename_input = make_input("project.json")
        name_row.add_widget(self.filename_input)
        section.add_widget(name_row)

        section.height = dp(96)
        return section

    def _build_file_browser_section(self):
        section = make_section("BROWSE FILES")
        scroll = ScrollView(size_hint_y=None, height=dp(180))

        self.file_list = GridLayout(
            cols=1,
            spacing=dp(3),
            size_hint_y=None,
            padding=[dp(2), dp(2), dp(2), dp(2)],
        )
        self.file_list.bind(minimum_height=self.file_list.setter("height"))
        scroll.add_widget(self.file_list)
        section.add_widget(scroll)

        section.height = dp(224)
        return section

    def _build_info_label(self):
        info_text = (
            "Click a folder to navigate, or a .json file to open it."
            if self.open_mode
            else "Navigate to the save location. The project will be saved as a folder containing the .json file."
        )
        info = Label(
            text=info_text,
            font_size=Theme.FONT_SMALL,
            color=Theme.TEXT_MUTED,
            size_hint_y=None,
            height=dp(28),
            halign="center",
            valign="middle",
        )
        info.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        return info

    def _refresh_file_list(self):
        if not hasattr(self, "file_list") or self.file_list is None:
            return
        self.file_list.clear_widgets()

        path = self.path_input.text.strip() if hasattr(self, "path_input") else ""
        if not path or not os.path.isdir(path):
            self.file_list.add_widget(
                Label(
                    text="[ Invalid path ]",
                    font_size=Theme.FONT_BODY,
                    color=Theme.ERROR_TEXT,
                    size_hint_y=None,
                    height=dp(32),
                    halign="center",
                    valign="middle",
                )
            )
            return

        self.current_browse_path = path

        try:
            items = os.listdir(path)
        except Exception as e:
            self.file_list.add_widget(
                Label(
                    text=f"Cannot read folder: {e}",
                    font_size=Theme.FONT_SMALL,
                    color=Theme.ERROR_TEXT,
                    size_hint_y=None,
                    height=dp(32),
                )
            )
            return

        dirs = sorted(
            [d for d in items if os.path.isdir(os.path.join(path, d))],
            key=str.lower,
        )
        files = sorted(
            [f for f in items if os.path.isfile(os.path.join(path, f)) and f.endswith(".json")],
            key=str.lower,
        )

        parent = os.path.dirname(path)
        if parent and parent != path:
            self.file_list.add_widget(
                button_manager.create_list_button(
                    text=f"[..] {os.path.basename(parent)}/",
                    icon_name="back",
                    style="neutral",
                    height=32,
                    on_press=lambda _x, p=parent: self._navigate_to(p),
                    scope="page_save_list",
                )
            )

        for d in dirs:
            full = os.path.join(path, d)
            self.file_list.add_widget(
                button_manager.create_list_button(
                    text=f"[DIR] {d}/",
                    icon_name="open",
                    style="list_item",
                    height=32,
                    on_press=lambda _x, p=full: self._navigate_to(p),
                    scope="page_save_list",
                )
            )

        for f in files:
            full = os.path.join(path, f)
            self.file_list.add_widget(
                button_manager.create_list_button(
                    text=f"[JSON] {f}",
                    icon_name="save",
                    style="toggle_on",
                    height=32,
                    on_press=lambda _x, fp=full, fn=f: self._select_file(fp, fn),
                    scope="page_save_list",
                )
            )

        if not dirs and not files:
            self.file_list.add_widget(
                Label(
                    text="[ Empty folder ]",
                    font_size=Theme.FONT_SMALL,
                    color=Theme.TEXT_MUTED,
                    size_hint_y=None,
                    height=dp(30),
                    halign="center",
                    valign="middle",
                )
            )

    def _navigate_to(self, path):
        if os.path.isdir(path):
            self.path_input.text = path
            self._refresh_file_list()

    def _select_file(self, full_path, filename):
        self.path_input.text = os.path.dirname(full_path)
        self.filename_input.text = filename
        self._refresh_file_list()

    def _on_path_enter(self, _instance):
        self._refresh_file_list()

    def _go_to_path(self):
        path = self.path_input.text.strip()
        if not path or not os.path.isdir(path):
            from ui.notifications import show_error
            show_error("Path does not exist", 2)
            return
        self._refresh_file_list()

    def _go_home(self):
        home = json_manager.get_default_directory()
        if not home or not os.path.isdir(home):
            for p in ["/storage/emulated/0/Documents", os.path.expanduser("~/Documents"), os.getcwd()]:
                if os.path.isdir(p):
                    home = p
                    break
        if home:
            self.path_input.text = home
            self._refresh_file_list()

    def _set_default(self):
        path = self.path_input.text.strip()
        if path and os.path.isdir(path):
            json_manager.set_default_directory(path)
            from ui.notifications import show_success
            show_success("Default: " + os.path.basename(path), 2)
        else:
            from ui.notifications import show_error
            show_error("Invalid path", 2)

    def build_footer_actions(self):
        if self.open_mode:
            actions = []
            if not self.is_first_page:
                actions.append(
                    FormAction(
                        text="Back",
                        icon="back",
                        style="neutral",
                        close_on_press=False,
                        on_press=lambda _f: self._do_back(),
                    )
                )
            actions.append(
                FormAction(
                    text="Open",
                    icon="open",
                    style="success",
                    close_on_press=False,
                    on_press=lambda _f: self._do_open(),
                )
            )
            actions.append(
                FormAction(
                    text="Cancel",
                    icon="cancel",
                    style="danger",
                    close_on_press=False,
                    on_press=lambda _f: self._do_cancel(),
                )
            )
            return actions
        return super().build_footer_actions()

    def validate(self):
        ok = True
        path = self.path_input.text.strip()
        if not path or not os.path.isdir(path):
            self.path_input.background_color = Theme.INPUT_ERROR_BG
            ok = False
        else:
            self.path_input.background_color = Theme.INPUT_BG

        name = self.filename_input.text.strip()
        if not name or not name.endswith(".json"):
            self.filename_input.background_color = Theme.INPUT_ERROR_BG
            ok = False
        else:
            full = os.path.join(path, name) if path else ""
            if self.open_mode and not os.path.exists(full):
                self.filename_input.background_color = Theme.INPUT_ERROR_BG
                ok = False
            else:
                self.filename_input.background_color = Theme.INPUT_BG

        return ok

    def get_data(self):
        path = self.path_input.text.strip()
        name = self.filename_input.text.strip()
        return {
            "save_path": path,
            "save_filename": name,
            "full_path": os.path.join(path, name) if path and name else "",
        }

    def load_data(self, data):
        default_dir = json_manager.get_default_directory() or ""
        if not default_dir or not os.path.isdir(default_dir):
            for p in ["/storage/emulated/0/Documents", os.path.expanduser("~/Documents"), os.getcwd()]:
                if os.path.isdir(p):
                    default_dir = p
                    break
        self.path_input.text = data.get("save_path", default_dir)
        self.filename_input.text = data.get("save_filename", "project.json")

    def set_default_filename(self, project_name, power, poles):
        try:
            speed = 6000 // int(poles)
        except Exception:
            speed = 0
        name = str(project_name).strip().replace(" ", "_") if project_name else "project"
        pw = str(power).strip() if power else "0"
        self.filename_input.text = f"{name}_{pw}kw_{speed}rpm.json"

    def get_focus_order(self):
        return [self.path_input, self.filename_input]
