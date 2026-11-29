from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from main.tool_tabs.bridge_0132 import TabAppHost
from main.tool_tabs.registry import register_tab
from ui.button_manager import button_manager
from utils.theme import Theme


class EditTabView(BoxLayout):
    """Edit Diagram tools docked inside tool_bar replacing EditDiagramPanel."""

    def __init__(self, host: TabAppHost, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(4),
            padding=[dp(2), dp(2), dp(2), dp(2)],
            **kwargs,
        )
        self.host = host

        header = Label(
            text="EDIT",
            font_size="10sp",
            bold=True,
            color=(0.14, 0.24, 0.40, 1.0),
            size_hint_y=None,
            height=dp(18),
        )
        self.add_widget(header)

        self.status_label = Label(
            text="Drag diamonds\nwhen active",
            font_size="9sp",
            color=Theme.TEXT_SECONDARY,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(28),
        )
        self.status_label.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.add_widget(self.status_label)

        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
        btn_col = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(4),
            padding=[0, 0, 0, 0],
        )
        btn_col.bind(minimum_height=btn_col.setter("height"))

        self.btn_enter = button_manager.create_icon_text_button(
            text="Start",
            icon_name="edit_diagram",
            on_press=lambda _b: self._on_enter(),
            name="tab_edit_start",
            style="primary",
            height=28,
            icon_size=14,
            font_size="10sp",
            scope="tool_tab_edit",
        )
        self.btn_apply = button_manager.create_icon_text_button(
            text="Apply",
            icon_name="apply",
            on_press=lambda _b: self._on_apply(),
            name="tab_edit_apply",
            style="success",
            height=28,
            icon_size=14,
            font_size="10sp",
            scope="tool_tab_edit",
        )
        self.btn_reset = button_manager.create_icon_text_button(
            text="Reset",
            icon_name="conn_reset",
            on_press=lambda _b: self._on_reset(),
            name="tab_edit_reset",
            style="warning",
            height=28,
            icon_size=14,
            font_size="10sp",
            scope="tool_tab_edit",
        )
        self.btn_cancel = button_manager.create_icon_text_button(
            text="Cancel",
            icon_name="cancel",
            on_press=lambda _b: self._on_cancel(),
            name="tab_edit_cancel",
            style="danger",
            height=28,
            icon_size=14,
            font_size="10sp",
            scope="tool_tab_edit",
        )

        for btn in (self.btn_enter, self.btn_apply, self.btn_reset, self.btn_cancel):
            btn.size_hint = (1, None)
            btn.height = dp(28)
            btn_col.add_widget(btn)

        scroll.add_widget(btn_col)
        self.add_widget(scroll)
        self.set_edit_active(False)

    def _on_enter(self):
        app = self.host.app
        if app is not None:
            from app.app_edit_diagram import handle_edit_diagram
            handle_edit_diagram(app)

    def _on_apply(self):
        app = self.host.app
        if app is not None:
            from app.app_edit_diagram import apply_edit_shifts
            apply_edit_shifts(app)

    def _on_reset(self):
        app = self.host.app
        if app is not None:
            from app.app_edit_diagram import reset_edit_shifts
            reset_edit_shifts(app)

    def _on_cancel(self):
        app = self.host.app
        if app is not None:
            from app.app_edit_diagram import cancel_edit_shifts
            cancel_edit_shifts(app)

    def set_edit_active(self, active: bool):
        self.btn_enter.set_text("Active" if active else "Start")
        self.btn_enter.set_style("success" if active else "primary")
        self.btn_apply.disabled = not active
        self.btn_reset.disabled = not active
        self.btn_cancel.disabled = not active
        self.status_label.text = "Drag diamonds\nto shift rows" if active else "Tap Start to\nedit shifts"


@register_tab(tab_id="edit", title="Edit", icon_name="edit_diagram", order=30)
def build_edit_tab(context):
    host = context.get("_edit_host")
    if host is None:
        host = TabAppHost(context=context)
        context["_edit_host"] = host

    view = EditTabView(host=host)
    host.edit_tab = view
    return view
