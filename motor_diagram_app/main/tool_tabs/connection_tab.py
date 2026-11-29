from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from main.tool_tabs.action_dispatcher import ActionDispatcher, register_action
from main.tool_tabs.bridge_0132 import TabAppHost, get_connection_actions_module, resolve_icon
from main.tool_tabs.registry import register_tab
from ui.button_manager import button_manager
from utils.theme import Theme

CONNECTION_ITEMS = [
    ("pull", "Pull", "primary"),
    ("connect", "Conn", "primary"),
    ("delete", "Del", "primary"),
    ("crossing", "Cross", "primary"),
    ("phase_r", "R", "primary"),
    ("phase_u", "U", "primary"),
    ("clear", "SelAll", "primary"),
    ("pencil", "Pencil", "primary"),
    ("hand", "Hand", "primary"),
    ("back", "Undo", "neutral"),
    ("redo", "Redo", "neutral"),
    ("conn_reset", "Reset", "danger"),
    ("apply", "Apply", "success"),
    ("cancel", "Cancel", "danger"),
]


class ConnectionTabView(BoxLayout):
    """Connection tools docked inside tool_bar replacing FloatingConnectionPanel."""

    def __init__(self, host: TabAppHost, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(3),
            padding=[dp(2), dp(2), dp(2), dp(2)],
            **kwargs,
        )
        self.host = host
        self._buttons = {}

        header = Label(
            text="CONN",
            font_size="10sp",
            bold=True,
            color=(0.14, 0.24, 0.40, 1.0),
            size_hint_y=None,
            height=dp(16),
        )
        self.add_widget(header)

        self.mode_btn = button_manager.create_icon_text_button(
            text="Start",
            icon_name="connection",
            on_press=lambda _b: self._toggle_connection_mode(),
            name="tab_conn_toggle",
            style="primary",
            height=26,
            icon_size=13,
            font_size="9sp",
            scope="tool_tab_connection",
        )
        self.mode_btn.size_hint = (1, None)
        self.mode_btn.height = dp(26)
        self.add_widget(self.mode_btn)

        step_row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(26),
            spacing=dp(2),
        )
        step_row.add_widget(
            Label(
                text="Step:",
                font_size="9sp",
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
            font_size="9sp",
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
            btn = button_manager.create_icon_text_button(
                text=fallback_txt,
                icon_name=icon_path or act_name,
                on_press=lambda _b, a=act_name: self._dispatch_action(a),
                name=f"tab_conn_{act_name}",
                style=style,
                height=26,
                icon_size=13,
                font_size="9sp",
                scope="tool_tab_connection",
            )
            btn.size_hint = (1, None)
            btn.height = dp(26)
            self._buttons[act_name] = btn
            btn_col.add_widget(btn)

        scroll.add_widget(btn_col)
        self.add_widget(scroll)

    def _toggle_connection_mode(self):
        app = self.host.app
        if app is not None:
            from app.app_connection import handle_connection_toggle
            handle_connection_toggle(app)

    def _dispatch_action(self, act_name: str):
        app = self.host.app
        if app is not None and act_name not in ("apply", "cancel"):
            widget = getattr(app, "winding_widget", None)
            if widget is not None and not getattr(widget.connection, "active", False):
                from app.app_connection import open_connection_panel
                open_connection_panel(app)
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
        self.mode_btn.set_text("Active" if active else "Start")
        self.mode_btn.set_style("success" if active else "primary")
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
        if "delete" in self._buttons:
            self._buttons["delete"].set_style("danger" if active else "primary")

    def highlight_crossing_mode(self, active):
        if "crossing" in self._buttons:
            self._buttons["crossing"].set_style("warning" if active else "primary")

    def highlight_pencil_mode(self, active):
        if "pencil" in self._buttons:
            self._buttons["pencil"].set_style("warning" if active else "primary")

    def highlight_select_box_mode(self, active):
        if "hand" in self._buttons:
            self._buttons["hand"].set_style("warning" if active else "primary")
            self._buttons["hand"].set_text("Box" if active else "Hand")

    def set_R_active(self, active):
        if "phase_r" in self._buttons:
            self._buttons["phase_r"].set_style("warning" if active else "primary")

    def set_U_active(self, active):
        if "phase_u" in self._buttons:
            self._buttons["phase_u"].set_style("accent_purple" if active else "primary")

    def set_group_clear_active(self, active):
        if "delete" in self._buttons:
            self._buttons["delete"].set_style("warning" if active else "primary")


def _call_legacy_conn(func_name: str, host: TabAppHost):
    mod = get_connection_actions_module()
    if mod is not None and hasattr(mod, func_name):
        try:
            getattr(mod, func_name)(host)
            return True
        except Exception as exc:
            print(f"[connection_tab] Error calling {func_name}: {exc}")
    return False


@register_action("pull")
def _act_pull(host: TabAppHost):
    _call_legacy_conn("handle_connection_pull", host)


@register_action("connect")
def _act_connect(host: TabAppHost):
    _call_legacy_conn("handle_connection_connect", host)


@register_action("delete")
def _act_delete(host: TabAppHost):
    _call_legacy_conn("handle_connection_delete", host)


@register_action("crossing")
def _act_crossing(host: TabAppHost):
    _call_legacy_conn("handle_connection_crossing", host)


@register_action("phase_r")
def _act_phase_r(host: TabAppHost):
    _call_legacy_conn("handle_connection_phase_start", host)


@register_action("phase_u")
def _act_phase_u(host: TabAppHost):
    _call_legacy_conn("handle_connection_phase_end", host)


@register_action("clear")
def _act_clear(host: TabAppHost):
    _call_legacy_conn("handle_connection_clear", host)


@register_action("pencil")
def _act_pencil(host: TabAppHost):
    _call_legacy_conn("handle_connection_pencil", host)


@register_action("hand")
def _act_select_box(host: TabAppHost):
    _call_legacy_conn("handle_connection_select_box", host)


@register_action("back")
def _act_back(host: TabAppHost):
    _call_legacy_conn("handle_connection_back", host)


@register_action("redo")
def _act_redo(host: TabAppHost):
    _call_legacy_conn("handle_connection_redo", host)


@register_action("conn_reset")
def _act_reset(host: TabAppHost):
    _call_legacy_conn("handle_connection_reset", host)


@register_action("apply")
def _act_apply(host: TabAppHost):
    _call_legacy_conn("apply_connection", host)


@register_action("cancel")
def _act_cancel(host: TabAppHost):
    _call_legacy_conn("cancel_connection", host)


@register_tab(tab_id="connection", title="Conn", icon_name="connection", order=20)
def build_connection_tab(context):
    host = context.get("_conn_host")
    if host is None:
        host = TabAppHost(context=context)
        context["_conn_host"] = host

    view = ConnectionTabView(host=host)
    host.connection_tab = view
    return view
