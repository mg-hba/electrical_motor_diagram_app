from typing import List
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView

from ui.form_builder import FormAction
from utils.theme import DialogTheme


class BasePage(BoxLayout):
    """
    Base class for wizard and standalone setup pages.
    """

    title = "PAGE"

    def __init__(self, mode="wizard", is_first_page=False, is_last_page=False, **kwargs):
        super().__init__(orientation="vertical", spacing=0, **kwargs)

        self.mode = mode
        self.is_first_page = is_first_page
        self.is_last_page = is_last_page

        self.on_next = None
        self.on_back = None
        self.on_cancel = None
        self.on_save = None
        self.on_open = None
        self.on_physical = None

        scroll = ScrollView(size_hint=(1, 1))
        self.content = BoxLayout(
            orientation="vertical",
            spacing=dp(DialogTheme.BODY_SPACING_DP),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            size_hint_y=None,
        )
        self.content.bind(minimum_height=self.content.setter("height"))
        self.build_content()
        scroll.add_widget(self.content)
        self.add_widget(scroll)

    def build_content(self):
        pass

    def build_extra_footer_buttons(self):
        return []

    def build_extra_footer_actions(self) -> List[FormAction]:
        actions: List[FormAction] = []
        if self.mode == "wizard" and hasattr(self, "_do_physical"):
            actions.append(
                FormAction(
                    text="Physical",
                    icon="settings",
                    style="neutral",
                    close_on_press=False,
                    on_press=lambda _f: self._do_physical(),
                )
            )
        return actions

    def build_footer_actions(self) -> List[FormAction]:
        actions: List[FormAction] = []
        actions.extend(self.build_extra_footer_actions())

        if self.mode == "wizard":
            if self.is_first_page:
                actions.append(
                    FormAction(
                        text="Open",
                        icon="open",
                        style="success",
                        close_on_press=False,
                        on_press=lambda _f: self._do_open(),
                    )
                )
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
            if self.is_last_page:
                actions.append(
                    FormAction(
                        text="Save",
                        icon="save",
                        style="primary",
                        close_on_press=False,
                        on_press=lambda _f: self._do_save(),
                    )
                )
            else:
                actions.append(
                    FormAction(
                        text="Next",
                        icon="go",
                        style="primary",
                        close_on_press=False,
                        on_press=lambda _f: self._do_next(),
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
        else:
            actions.append(
                FormAction(
                    text="Cancel",
                    icon="cancel",
                    style="neutral",
                    close_on_press=False,
                    on_press=lambda _f: self._do_cancel(),
                )
            )
            actions.append(
                FormAction(
                    text="Save",
                    icon="save",
                    style="primary",
                    close_on_press=False,
                    on_press=lambda _f: self._do_save(),
                )
            )
        return actions

    def _do_next(self):
        if self.on_next:
            self.on_next(self)

    def _do_back(self):
        if self.on_back:
            self.on_back(self)

    def _do_cancel(self):
        if self.on_cancel:
            self.on_cancel(self)

    def _do_save(self):
        if self.on_save:
            self.on_save(self)

    def _do_open(self):
        if self.on_open:
            self.on_open(self)

    def validate(self):
        return True

    def get_data(self):
        return {}

    def load_data(self, data):
        pass

    def get_focus_order(self):
        return []
