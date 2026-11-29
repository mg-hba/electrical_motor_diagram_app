import os
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from ui.button_manager import button_manager
from utils.theme import Theme


class FileBrowser(BoxLayout):

    def __init__(self, on_select=None, on_enter_folder=None, filter_extensions=None, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(4), **kwargs)
        self.on_select = on_select
        self.on_enter_folder = on_enter_folder
        self.filter_extensions = filter_extensions or []
        self.current_path = os.getcwd()

        addr = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        addr.add_widget(
            Label(
                text="Path:",
                size_hint_x=None,
                width=dp(42),
                font_size=Theme.FONT_SMALL,
                color=Theme.TEXT_SECONDARY,
            )
        )
        self.address_input = TextInput(
            text=self.current_path,
            multiline=False,
            font_size=Theme.FONT_BODY,
            size_hint_x=1,
            background_color=Theme.INPUT_BG,
            foreground_color=Theme.INPUT_TEXT,
        )
        self.address_input.bind(on_text_validate=self.go_to_path)
        addr.add_widget(self.address_input)

        addr.add_widget(
            button_manager.create_icon_button(
                icon_name="go",
                text="Go",
                style="primary",
                size=(38, 34),
                on_press=self.go_to_path,
                scope="file_browser",
            )
        )
        addr.add_widget(
            button_manager.create_icon_button(
                icon_name="back",
                text="Back",
                style="neutral",
                size=(38, 34),
                on_press=self.go_back,
                scope="file_browser",
            )
        )
        self.add_widget(addr)

        scroll = ScrollView()
        self.file_list = GridLayout(cols=1, spacing=dp(2), size_hint_y=None)
        self.file_list.bind(minimum_height=self.file_list.setter("height"))
        scroll.add_widget(self.file_list)
        self.add_widget(scroll)

    def set_path(self, path):
        if os.path.exists(path) and os.path.isdir(path):
            self.current_path = path
            self.address_input.text = path
            self.refresh()

    def refresh(self):
        button_manager.clear_scope("file_browser_items")
        self.file_list.clear_widgets()
        try:
            items = os.listdir(self.current_path)
            dirs = sorted(
                [d for d in items if os.path.isdir(os.path.join(self.current_path, d))],
                key=str.lower,
            )
            exts = set(e.lower() for e in self.filter_extensions)
            files = sorted(
                [
                    f
                    for f in items
                    if os.path.isfile(os.path.join(self.current_path, f))
                    and (not exts or f.rsplit(".", 1)[-1].lower() in exts)
                ],
                key=str.lower,
            )

            for d in dirs:
                self.file_list.add_widget(
                    button_manager.create_list_button(
                        text=f"[DIR] {d}/",
                        icon_name="open",
                        style="list_item",
                        height=34,
                        on_press=lambda _x, name=d: self._enter(name),
                        scope="file_browser_items",
                    )
                )

            for f in files:
                self.file_list.add_widget(
                    button_manager.create_list_button(
                        text=f,
                        icon_name="save",
                        style="toggle_on",
                        height=34,
                        on_press=lambda _x, name=f: self._select(name),
                        scope="file_browser_items",
                    )
                )

        except Exception as e:
            self.file_list.add_widget(
                Label(
                    text="Error: " + str(e),
                    color=Theme.ERROR_TEXT,
                    size_hint_y=None,
                    height=dp(36),
                )
            )

    def _enter(self, name):
        new = os.path.join(self.current_path, name)
        if os.path.isdir(new):
            self.current_path = new
            self.address_input.text = new
            self.refresh()
            if self.on_enter_folder:
                self.on_enter_folder(new)

    def _select(self, name):
        if self.on_select:
            self.on_select(name, os.path.join(self.current_path, name))

    def go_back(self, _instance=None):
        parent = os.path.dirname(self.current_path)
        if parent and parent != self.current_path:
            self.current_path = parent
            self.address_input.text = parent
            self.refresh()

    def go_to_path(self, _instance=None):
        path = self.address_input.text.strip()
        if os.path.exists(path) and os.path.isdir(path):
            self.current_path = path
            self.refresh()
