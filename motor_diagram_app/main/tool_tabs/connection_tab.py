"""
================================================================================
File: main/tool_tabs/connection_tab.py
Purpose: Connection controls view shared by docked tool_bar tab (vertical) and
         floating Connection Toolbox form (compact 2-row square icon grid).
Version: 0.1.5
================================================================================
"""

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from main.tool_tabs.action_dispatcher import ActionDispatcher, register_action
from main.tool_tabs.host import TabAppHost, resolve_icon
from main.tool_tabs.registry import register_tab
from services import connection_service
from services.mode_coordinator import register_connection_view
from ui.button_manager import button_manager
from utils.theme import Theme

CONNECTION_ITEMS = [
    ("pull", "Pull", "primary"),
    ("connect", "Conn", "primary"),
    ("delete", "Del", "primary"),
    ("crossing", "Cross", "primary"),
    ("phase_r", "R", "primary"),
    ("phase_u", "U", "primary"),
    ("clear", "Sel", "primary"),
    ("pencil", "Pencil", "primary"),
    ("hand", "Hand", "primary"),
    ("back", "Undo", "neutral"),
    ("redo", "Redo", "neutral"),
    ("conn_reset", "Reset", "danger"),
    ("apply", "Apply", "success"),
    ("cancel", "Cancel", "danger"),
]

TOGGLE_ACTIONS = {"delete", "crossing", "pencil", "hand"}


class ConnectionTabView(BoxLayout):
    """Connection tools shared between docked tool_bar tab and floating toolbox form."""

    def __init__(
        self,
        host: TabAppHost,
        scope: str = "tool_tab_connection",
        show_header: bool = True,
        button_height: int = 26,
        font_size: str = "9sp",
        layout_mode: str = "vertical",
        **kwargs,
    ):
        super().__init__(
            orientation="vertical",
            spacing=dp(4 if layout_mode == "compact" else 3),
            padding=[dp(2), dp(2), dp(2), dp(2)],
            **kwargs,
        )
        self.host = host
        self.scope = scope
        self.layout_mode = layout_mode
        self._buttons = {}

        if show_header:
            header = Label(
                text="CONN",
                font_size="10sp",
                bold=True,
                color=(0.14, 0.24, 0.40, 1.0),
                size_hint_y=None,
                height=dp(16),
            )
            self.add_widget(header)

        if layout_mode == "compact":
            self._build_compact(font_size)
            return

        self.mode_btn = button_manager.create_icon_text_button(
            text="Start",
            icon_name="connection",
            on_press=lambda _b: self._toggle_connection_mode(),
            name=f"{scope}_toggle",
            style="primary",
            height=button_height,
            icon_size=max(13, int(button_height * 0.5)),
            font_size=font_size,
            scope=scope,
        )
        self.mode_btn.size_hint = (1, None)
        self.mode_btn.height = dp(button_height)
        self.add_widget(self.mode_btn)

        step_row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(max(26, button_height)),
            spacing=dp(2),
        )
        step_row.add_widget(
            Label(
                text="Step:",
                font_size=font_size,
                color=Theme.TEXT_SECONDARY,
                size_hint_x=0.48,
            )
        )
        self.pull_step_input = TextInput(
            text="1",
            multiline=False,
            input_filter="int",
            size_hint_x=0.52,
            font_size="11sp",
            halign="center",
            background_color=Theme.INPUT_BG,
            foreground_color=Theme.INPUT_TEXT,
            padding=[dp(2), dp(4), dp(2), dp(4)],
        )
        self.pull_step_input.bind(text=self._on_pull_step_change)
        self.pull_step_input.bind(on_text_validate=self._on_pull_enter)
        step_row.add_widget(self.pull_step_input)
        self.add_widget(step_row)

        self.selected_label = Label(
            text="Selected: -",
            font_size=font_size,
            color=Theme.TEXT_SECONDARY,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(22),
            shorten=True,
            shorten_from="right",
        )
        self.selected_label.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.add_widget(self.selected_label)

        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
        btn_col = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(3),
            padding=[0, 0, 0, 0],
        )
        btn_col.bind(minimum_height=btn_col.setter("height"))

        for act_name, fallback_txt, style in CONNECTION_ITEMS:
            icon_path = resolve_icon("connection", act_name)
            btn_name = f"{scope}_{act_name}"
            if act_name in TOGGLE_ACTIONS:
                active_style = "danger" if act_name == "delete" else "warning"
                btn = button_manager.create_toggle_button(
                    text=fallback_txt,
                    icon_name=icon_path or act_name,
                    on_press=lambda _b, a=act_name: self._dispatch_action(a),
                    name=btn_name,
                    is_active=False,
                    height=button_height,
                    icon_size=max(13, int(button_height * 0.5)),
                    font_size=font_size,
                    scope=scope,
                    group="diagram_tools",
                    active_style=active_style,
                    inactive_style=style,
                )
            else:
                btn = button_manager.create_icon_text_button(
                    text=fallback_txt,
                    icon_name=icon_path or act_name,
                    on_press=lambda _b, a=act_name: self._dispatch_action(a),
                    name=btn_name,
                    style=style,
                    height=button_height,
                    icon_size=max(13, int(button_height * 0.5)),
                    font_size=font_size,
                    scope=scope,
                )
            btn.size_hint = (1, None)
            btn.height = dp(button_height)
            self._buttons[act_name] = btn
            btn_col.add_widget(btn)

        scroll.add_widget(btn_col)
        self.add_widget(scroll)

    def _build_compact(self, font_size: str):
        top_bar = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(30),
            spacing=dp(4),
        )
        self.mode_btn = button_manager.create_icon_text_button(
            text="Start",
            icon_name="connection",
            on_press=lambda _b: self._toggle_connection_mode(),
            name=f"{self.scope}_toggle",
            style="primary",
            width=80,
            height=30,
            icon_size=15,
            font_size="10sp",
            scope=self.scope,
        )
        top_bar.add_widget(self.mode_btn)

        top_bar.add_widget(
            Label(
                text="Step:",
                font_size="10sp",
                color=Theme.TEXT_SECONDARY,
                size_hint_x=None,
                width=dp(32),
            )
        )
        self.pull_step_input = TextInput(
            text="1",
            multiline=False,
            input_filter="int",
            size_hint_x=None,
            width=dp(34),
            font_size="11sp",
            halign="center",
            background_color=Theme.INPUT_BG,
            foreground_color=Theme.INPUT_TEXT,
            padding=[dp(2), dp(5), dp(2), dp(5)],
        )
        self.pull_step_input.bind(text=self._on_pull_step_change)
        self.pull_step_input.bind(on_text_validate=self._on_pull_enter)
        top_bar.add_widget(self.pull_step_input)

        self.selected_label = Label(
            text="Selected: -",
            font_size=font_size,
            color=Theme.TEXT_SECONDARY,
            halign="left",
            valign="middle",
            size_hint_x=1,
            shorten=True,
            shorten_from="right",
        )
        self.selected_label.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        top_bar.add_widget(self.selected_label)
        self.add_widget(top_bar)

        grid = GridLayout(
            cols=7,
            rows=2,
            spacing=dp(4),
            padding=[dp(2), dp(2), dp(2), dp(2)],
            size_hint=(1, 1),
        )
        for act_name, fallback_txt, style in CONNECTION_ITEMS:
            icon_path = resolve_icon("connection", act_name)
            btn_name = f"{self.scope}_{act_name}"
            if act_name in TOGGLE_ACTIONS:
                active_style = "danger" if act_name == "delete" else "warning"
                btn = button_manager.create_icon_button(
                    icon_name=icon_path or act_name,
                    text=fallback_txt,
                    on_press=lambda _b, a=act_name: self._dispatch_action(a),
                    name=btn_name,
                    size=(36, 34),
                    scope=self.scope,
                    mode="toggle",
                    is_active=False,
                    group="diagram_tools",
                    active_style=active_style,
                    inactive_style=style,
                )
            else:
                btn = button_manager.create_icon_button(
                    icon_name=icon_path or act_name,
                    text=fallback_txt,
                    on_press=lambda _b, a=act_name: self._dispatch_action(a),
                    name=btn_name,
                    style=style,
                    size=(36, 34),
                    scope=self.scope,
                )
            btn.size_hint = (1, 1)
            self._buttons[act_name] = btn
            grid.add_widget(btn)

        self.add_widget(grid)

    def _toggle_connection_mode(self):
        app = self.host.app
        if app is not None:
            connection_service.toggle_connection_mode(app)

    def _dispatch_action(self, act_name: str):
        app = self.host.app
        if app is not None and act_name not in ("apply", "cancel"):
            widget = getattr(app, "winding_widget", None)
            if widget is not None and not getattr(widget.connection, "active", False):
                connection_service.open_connection_mode(app)
        ActionDispatcher.dispatch(act_name, self.host)

    def _on_pull_step_change(self, instance, value):
        cleaned = "".join(c for c in value if c.isdigit())
        if cleaned:
            try:
                v = max(1, min(5, int(cleaned)))
                cleaned = str(v)
            except Exception:
                cleaned = "1"
        if cleaned != value:
            instance.text = cleaned

    def _on_pull_enter(self, instance):
        self._dispatch_action("pull")
        Clock.schedule_once(lambda _dt: setattr(instance, "focus", True), 0.1)

    def get_pull_step(self):
        try:
            return max(1, min(5, int(self.pull_step_input.text.strip())))
        except Exception:
            return 1

    def set_connection_active(self, active: bool):
        self.mode_btn.set_text("Start")
        self.mode_btn.set_style("primary")
        self.mode_btn.set_enabled(not active)
        if not active:
            self.selected_label.text = "Selected: -"
            self.highlight_delete_mode(False)
            self.highlight_crossing_mode(False)
            self.highlight_pencil_mode(False)
            self.highlight_select_box_mode(False)
            self.set_R_active(False)
            self.set_U_active(False)

    def set_selected_text(self, names):
        if not names:
            self.selected_label.text = "Selected: -"
        else:
            text = "Sel: " + ", ".join(names)
            if len(text) > 42:
                text = text[:39] + "..."
            self.selected_label.text = text

    def update_history_buttons(self, can_undo, can_redo):
        if "back" in self._buttons:
            self._buttons["back"].set_style("primary" if can_undo else "neutral")
        if "redo" in self._buttons:
            self._buttons["redo"].set_style("primary" if can_redo else "neutral")

    def highlight_delete_mode(self, active):
        btn = self._buttons.get("delete")
        if btn is not None:
            if not active:
                btn.active_style = "danger"
            btn.set_active(bool(active))

    def highlight_crossing_mode(self, active):
        btn = self._buttons.get("crossing")
        if btn is not None:
            btn.set_active(bool(active))

    def highlight_pencil_mode(self, active):
        btn = self._buttons.get("pencil")
        if btn is not None:
            btn.set_active(bool(active))

    def highlight_select_box_mode(self, active):
        btn = self._buttons.get("hand")
        if btn is not None:
            btn.set_active(bool(active))
            if self.layout_mode != "compact":
                btn.set_text("Box" if active else "Hand")

    def set_R_active(self, active):
        btn = self._buttons.get("phase_r")
        if btn is not None:
            btn.set_style("warning" if active else "primary")

    def set_U_active(self, active):
        btn = self._buttons.get("phase_u")
        if btn is not None:
            btn.set_style("accent_purple" if active else "primary")

    def set_group_clear_active(self, active):
        btn = self._buttons.get("delete")
        if btn is not None:
            btn.active_style = "warning" if active else "danger"
            btn.set_active(bool(active))


@register_action("pull")
def _act_pull(host: TabAppHost):
    connection_service.pull_selected(host)


@register_action("connect")
def _act_connect(host: TabAppHost):
    connection_service.connect_selected(host)


@register_action("delete")
def _act_delete(host: TabAppHost):
    connection_service.toggle_delete_mode(host)


@register_action("crossing")
def _act_crossing(host: TabAppHost):
    connection_service.toggle_crossing_mode(host)


@register_action("phase_r")
def _act_phase_r(host: TabAppHost):
    connection_service.phase_start(host)


@register_action("phase_u")
def _act_phase_u(host: TabAppHost):
    connection_service.phase_end(host)


@register_action("clear")
def _act_clear(host: TabAppHost):
    connection_service.toggle_select_all(host)


@register_action("pencil")
def _act_pencil(host: TabAppHost):
    connection_service.toggle_pencil_mode(host)


@register_action("hand")
def _act_select_box(host: TabAppHost):
    connection_service.toggle_select_box_mode(host)


@register_action("back")
def _act_back(host: TabAppHost):
    connection_service.undo_connection(host)


@register_action("redo")
def _act_redo(host: TabAppHost):
    connection_service.redo_connection(host)


@register_action("conn_reset")
def _act_reset(host: TabAppHost):
    connection_service.reset_connection(host)


@register_action("apply")
def _act_apply(host: TabAppHost):
    connection_service.apply_connection(host)


@register_action("cancel")
def _act_cancel(host: TabAppHost):
    connection_service.cancel_connection(host)


@register_tab(tab_id="connection", title="Conn", icon_name="connection", order=20)
def build_connection_tab(context):
    host = context.get("_conn_host")
    if host is None:
        host = TabAppHost(context=context)
        context["_conn_host"] = host

    view = ConnectionTabView(host=host, scope="tool_tab_connection", show_header=True)
    host.connection_tab = view
    app = host.app
    if app is not None:
        register_connection_view(app, view)
    return view
