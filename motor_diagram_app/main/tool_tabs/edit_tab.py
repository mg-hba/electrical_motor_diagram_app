"""
================================================================================
File: main/tool_tabs/edit_tab.py
Purpose: Edit Diagram controls shared by docked tool_bar tab (vertical) and
         floating Edit Toolbox form (compact 1-row bar).
Version: 0.1.5
================================================================================
"""

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from main.tool_tabs.host import TabAppHost
from main.tool_tabs.registry import register_tab
from services import edit_mode_service
from services.mode_coordinator import register_edit_view
from ui.button_manager import button_manager
from utils.theme import Theme


class EditTabView(BoxLayout):
    """Edit Diagram tools shared between docked tool_bar tab and floating toolbox form."""

    def __init__(
        self,
        host: TabAppHost,
        scope: str = "tool_tab_edit",
        show_header: bool = True,
        button_height: int = 28,
        font_size: str = "10sp",
        layout_mode: str = "vertical",
        **kwargs,
    ):
        super().__init__(
            orientation="vertical",
            spacing=dp(4),
            padding=[dp(2), dp(2), dp(2), dp(2)],
            **kwargs,
        )
        self.host = host
        self.scope = scope
        self.layout_mode = layout_mode

        if show_header:
            header = Label(
                text="EDIT",
                font_size="10sp",
                bold=True,
                color=(0.14, 0.24, 0.40, 1.0),
                size_hint_y=None,
                height=dp(18),
            )
            self.add_widget(header)

        is_compact = layout_mode == "compact"
        self.status_label = Label(
            text="Tap Start to edit shifts" if is_compact else "Drag diamonds\nwhen active",
            font_size=font_size,
            color=Theme.TEXT_SECONDARY,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(20 if is_compact else 28),
        )
        self.status_label.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.add_widget(self.status_label)

        icon_sz = max(14, int(button_height * 0.5))
        self.btn_enter = button_manager.create_icon_text_button(
            text="Start",
            icon_name="edit_diagram",
            on_press=lambda _b: self._on_enter(),
            name=f"{scope}_start",
            style="primary",
            height=button_height,
            icon_size=icon_sz,
            font_size=font_size,
            scope=scope,
        )
        self.btn_apply = button_manager.create_icon_text_button(
            text="Apply",
            icon_name="apply",
            on_press=lambda _b: self._on_apply(),
            name=f"{scope}_apply",
            style="success",
            height=button_height,
            icon_size=icon_sz,
            font_size=font_size,
            scope=scope,
        )
        self.btn_reset = button_manager.create_icon_text_button(
            text="Reset",
            icon_name="conn_reset",
            on_press=lambda _b: self._on_reset(),
            name=f"{scope}_reset",
            style="warning",
            height=button_height,
            icon_size=icon_sz,
            font_size=font_size,
            scope=scope,
        )
        self.btn_cancel = button_manager.create_icon_text_button(
            text="Cancel",
            icon_name="cancel",
            on_press=lambda _b: self._on_cancel(),
            name=f"{scope}_cancel",
            style="danger",
            height=button_height,
            icon_size=icon_sz,
            font_size=font_size,
            scope=scope,
        )

        if is_compact:
            row = BoxLayout(
                orientation="horizontal",
                size_hint=(1, 1),
                spacing=dp(4),
                padding=[dp(2), dp(2), dp(2), dp(2)],
            )
            for btn in (self.btn_enter, self.btn_apply, self.btn_reset, self.btn_cancel):
                btn.size_hint = (1, None)
                btn.height = dp(34)
                row.add_widget(btn)
            self.add_widget(row)
        else:
            scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
            btn_col = BoxLayout(
                orientation="vertical",
                size_hint_y=None,
                spacing=dp(4),
                padding=[0, 0, 0, 0],
            )
            btn_col.bind(minimum_height=btn_col.setter("height"))
            for btn in (self.btn_enter, self.btn_apply, self.btn_reset, self.btn_cancel):
                btn.size_hint = (1, None)
                btn.height = dp(button_height)
                btn_col.add_widget(btn)
            scroll.add_widget(btn_col)
            self.add_widget(scroll)

        self.set_edit_active(False)

    def _on_enter(self):
        app = self.host.app
        if app is not None:
            edit_mode_service.enter_edit_mode(app)

    def _on_apply(self):
        app = self.host.app
        if app is not None:
            edit_mode_service.apply_edit_shifts(app)

    def _on_reset(self):
        app = self.host.app
        if app is not None:
            edit_mode_service.reset_edit_shifts(app)

    def _on_cancel(self):
        app = self.host.app
        if app is not None:
            edit_mode_service.cancel_edit_shifts(app)

    def set_edit_active(self, active: bool):
        self.btn_enter.set_text("Start")
        self.btn_enter.set_style("primary")
        self.btn_enter.set_enabled(not active)
        self.btn_apply.disabled = not active
        self.btn_reset.disabled = not active
        self.btn_cancel.disabled = not active
        if self.layout_mode == "compact":
            self.status_label.text = (
                "Drag diamonds to shift rows" if active else "Tap Start to edit shifts"
            )
        else:
            self.status_label.text = (
                "Drag diamonds\nto shift rows" if active else "Tap Start to\nedit shifts"
            )


@register_tab(tab_id="edit", title="Edit", icon_name="edit_diagram", order=30)
def build_edit_tab(context):
    host = context.get("_edit_host")
    if host is None:
        host = TabAppHost(context=context)
        context["_edit_host"] = host

    view = EditTabView(host=host, scope="tool_tab_edit", show_header=True)
    host.edit_tab = view
    app = host.app
    if app is not None:
        register_edit_view(app, view)
    return view
