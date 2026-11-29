from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView

from forms.form1 import open_form1
from forms.form2 import open_form2
from ui.button_manager import button_manager


class ActionBarSection(BoxLayout):
    """Compact action bar managing form launch buttons and minimized form buttons."""

    def __init__(self, workspace, parent_form, **kwargs):
        super().__init__(
            orientation="horizontal",
            spacing=dp(4),
            padding=[dp(2), 0, dp(2), 0],
            size_hint=(1, 1),
            **kwargs,
        )
        self.workspace = workspace
        self.parent_form = parent_form
        self._minimized_forms = {}
        self._dock_buttons = {}

        btn_f1 = button_manager.create_icon_text_button(
            text="form1",
            icon_name="form1",
            on_press=lambda _b: open_form1(self.workspace, parent_form=self.parent_form, action_host=self),
            name="action_btn_form1",
            style="primary",
            height=26,
            width=74,
            icon_size=14,
            font_size="11sp",
            scope="main_action_bar",
        )
        btn_f1.size_hint = (None, None)
        btn_f1.pos_hint = {"center_y": 0.5}

        btn_f2 = button_manager.create_icon_text_button(
            text="form2",
            icon_name="form2",
            on_press=lambda _b: open_form2(self.workspace, parent_form=self.parent_form, action_host=self),
            name="action_btn_form2",
            style="success",
            height=26,
            width=74,
            icon_size=14,
            font_size="11sp",
            scope="main_action_bar",
        )
        btn_f2.size_hint = (None, None)
        btn_f2.pos_hint = {"center_y": 0.5}

        self.add_widget(btn_f1)
        self.add_widget(btn_f2)

        self._dock_scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=True,
            do_scroll_y=False,
        )
        self._dock_row = BoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
            spacing=dp(4),
            padding=[0, 0, 0, 0],
        )
        self._dock_row.bind(minimum_width=self._dock_row.setter("width"))
        self._dock_scroll.add_widget(self._dock_row)
        self.add_widget(self._dock_scroll)

    def set_minimized_form_button(self, form_window, minimized):
        fid = form_window.form_id
        if minimized:
            self._minimized_forms[fid] = form_window
            if fid not in self._dock_buttons:
                btn = button_manager.create_icon_text_button(
                    text=form_window.title or fid,
                    icon_name=fid,
                    on_press=lambda _b, target_id=fid: self._restore_form(target_id),
                    name=f"dock_btn_{fid}",
                    style="warning",
                    height=24,
                    width=84,
                    icon_size=13,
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
