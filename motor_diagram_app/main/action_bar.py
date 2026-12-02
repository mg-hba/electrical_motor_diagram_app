from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.stacklayout import StackLayout

from ui.button_manager import button_manager


class ActionBarSection(BoxLayout):
    """Action bar inside MainForm with automatic line-wrapping for actions and minimized docks."""

    def __init__(self, workspace, parent_form, app=None, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=0,
            padding=[0, 0, 0, 0],
            size_hint=(1, 1),
            **kwargs,
        )
        self.workspace = workspace
        self.parent_form = parent_form
        self.app = app
        self._minimized_forms = {}
        self._dock_buttons = {}
        self._action_buttons = []

        self._scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            do_scroll_y=True,
        )
        self._flow = StackLayout(
            orientation="lr-tb",
            size_hint=(1, None),
            spacing=[dp(4), dp(3)],
            padding=[dp(4), dp(3), dp(4), dp(3)],
        )
        self._flow.bind(minimum_height=self._flow.setter("height"))
        self._scroll.add_widget(self._flow)
        self.add_widget(self._scroll)

        self.btn_draw = button_manager.create_icon_text_button(
            text="Draw",
            icon_name="draw",
            on_press=lambda b: self._on_draw(b),
            name="action_btn_draw",
            style="primary",
            height=28,
            width=74,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_draw.size_hint = (None, None)

        self.btn_reset = button_manager.create_icon_text_button(
            text="Reset",
            icon_name="reset",
            on_press=lambda b: self._on_reset(b),
            name="action_btn_reset",
            style="warning",
            height=28,
            width=74,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_reset.size_hint = (None, None)

        self.btn_rotate = button_manager.create_icon_text_button(
            text="Rotate",
            icon_name="rotate",
            on_press=lambda b: self._on_rotate(b),
            name="action_btn_rotate",
            style="neutral",
            height=28,
            width=78,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_rotate.size_hint = (None, None)

        self.btn_project = button_manager.create_icon_text_button(
            text="Project",
            icon_name="new_project",
            on_press=lambda _b: self._on_project(),
            name="action_btn_project",
            style="success",
            height=28,
            width=82,
            icon_size=15,
            font_size="11sp",
            scope="main_action_bar",
        )
        self.btn_project.size_hint = (None, None)

        self._action_buttons = [
            self.btn_draw,
            self.btn_reset,
            self.btn_rotate,
            self.btn_project,
        ]
        for btn in self._action_buttons:
            self._flow.add_widget(btn)

    def _get_app(self):
        return self.app or App.get_running_app()

    def _on_draw(self, btn):
        app = self._get_app()
        if app is not None:
            from services.diagram_service import draw_project_diagram
            draw_project_diagram(app, btn)

    def _on_reset(self, btn):
        app = self._get_app()
        if app is not None:
            from services.diagram_service import reset_diagram
            reset_diagram(app, btn)

    def _on_rotate(self, btn):
        app = self._get_app()
        if app is not None:
            from services.diagram_service import rotate_diagram
            rotate_diagram(app, btn)

    def _on_project(self):
        app = self._get_app()
        if app is not None:
            from forms.form_launcher import open_project_wizard
            open_project_wizard(app)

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
                    height=28,
                    width=100,
                    icon_size=14,
                    font_size="10sp",
                    scope="main_action_dock",
                )
                btn.size_hint = (None, None)
                self._dock_buttons[fid] = btn
                self._flow.add_widget(btn)
            self.set_dock_button_enabled(fid, not bool(getattr(form_window, "_locked_by_children", None)))
        else:
            self.remove_minimized_form_button(fid)

    def set_dock_button_enabled(self, form_id, enabled: bool):
        btn = self._dock_buttons.get(form_id)
        if btn is not None:
            btn.set_enabled(bool(enabled))

    def remove_minimized_form_button(self, form_id):
        self._minimized_forms.pop(form_id, None)
        btn = self._dock_buttons.pop(form_id, None)
        if btn is not None and btn.parent is not None:
            btn.parent.remove_widget(btn)

    def _restore_form(self, form_id):
        win = self._minimized_forms.get(form_id)
        if win is not None and not getattr(win, "_locked_by_children", None):
            win.restore_form()
