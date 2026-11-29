from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView

from ui.button_manager import button_manager


class ActionBarSection(BoxLayout):
    """Top action bar inside MainForm managing quick actions and minimized child forms."""

    def __init__(self, workspace, parent_form, app=None, **kwargs):
        super().__init__(
            orientation="horizontal",
            spacing=dp(4),
            padding=[dp(4), dp(2), dp(4), dp(2)],
            size_hint=(1, 1),
            **kwargs,
        )
        self.workspace = workspace
        self.parent_form = parent_form
        self.app = app
        self._minimized_forms = {}
        self._dock_buttons = {}
        self._action_buttons = []

        self.btn_draw = button_manager.create_icon_text_button(
            text="Draw",
            icon_name="draw",
            on_press=lambda b: self._on_draw(b),
            name="action_btn_draw",
            style="primary",
            height=30,
            width=74,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_draw.size_hint = (None, None)
        self.btn_draw.pos_hint = {"center_y": 0.5}

        self.btn_reset = button_manager.create_icon_text_button(
            text="Reset",
            icon_name="reset",
            on_press=lambda b: self._on_reset(b),
            name="action_btn_reset",
            style="warning",
            height=30,
            width=74,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_reset.size_hint = (None, None)
        self.btn_reset.pos_hint = {"center_y": 0.5}

        self.btn_rotate = button_manager.create_icon_text_button(
            text="Rotate",
            icon_name="rotate",
            on_press=lambda b: self._on_rotate(b),
            name="action_btn_rotate",
            style="neutral",
            height=30,
            width=78,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_rotate.size_hint = (None, None)
        self.btn_rotate.pos_hint = {"center_y": 0.5}

        self.btn_project = button_manager.create_icon_text_button(
            text="Project",
            icon_name="new_project",
            on_press=lambda _b: self._on_project(),
            name="action_btn_project",
            style="success",
            height=30,
            width=82,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_project.size_hint = (None, None)
        self.btn_project.pos_hint = {"center_y": 0.5}

        self._action_buttons = [
            self.btn_draw,
            self.btn_reset,
            self.btn_rotate,
            self.btn_project,
        ]
        for btn in self._action_buttons:
            self.add_widget(btn)

        self._dock_scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=True,
            do_scroll_y=False,
        )
        self._dock_row = BoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
            spacing=dp(4),
            padding=[dp(2), 0, 0, 0],
        )
        self._dock_row.bind(minimum_width=self._dock_row.setter("width"))
        self._dock_scroll.add_widget(self._dock_row)
        self.add_widget(self._dock_scroll)

    def _get_app(self):
        return self.app or App.get_running_app()

    def _on_draw(self, btn):
        app = self._get_app()
        if app is not None:
            from app.app_actions import handle_draw
            handle_draw(app, btn)

    def _on_reset(self, btn):
        app = self._get_app()
        if app is not None:
            from app.app_actions import handle_reset
            handle_reset(app, btn)

    def _on_rotate(self, btn):
        app = self._get_app()
        if app is not None:
            from app.app_actions import handle_rotate
            handle_rotate(app, btn)

    def _on_project(self):
        app = self._get_app()
        if app is not None:
            from app.app_menu import open_project_setup
            open_project_setup(app)

    def set_actions_enabled(self, enabled: bool):
        for btn in self._action_buttons:
            btn.disabled = not enabled

    def set_minimized_form_button(self, form_window, minimized):
        fid = form_window.form_id
        if minimized:
            self._minimized_forms[fid] = form_window
            if fid not in self._dock_buttons:
                btn = button_manager.create_icon_text_button(
                    text=form_window.title or fid,
                    icon_name=getattr(form_window.config, "icon", "") or fid,
                    on_press=lambda _b, target_id=fid: self._restore_form(target_id),
                    name=f"dock_btn_{fid}",
                    style="warning",
                    height=26,
                    width=96,
                    icon_size=14,
                    font_size="10sp",
                    scope="main_action_dock",
                )
                btn.size_hint = (None, None)
                btn.pos_hint = {"center_y": 0.5}
                self._dock_buttons[fid] = btn
                self._dock_row.add_widget(btn)
        else:
            self.remove_minimized_form_button(fid)

    def remove_minimized_form_button(self, form_id):
        self._minimized_forms.pop(form_id, None)
        btn = self._dock_buttons.pop(form_id, None)
        if btn is not None and btn.parent is not None:
            btn.parent.remove_widget(btn)

    def _restore_form(self, form_id):
        win = self._minimized_forms.get(form_id)
        if win is not None:
            win.restore_form()
