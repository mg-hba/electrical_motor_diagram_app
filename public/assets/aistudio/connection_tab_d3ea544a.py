from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from main.tool_tabs.action_dispatcher import ActionDispatcher, register_action
from main.tool_tabs.bridge_0132 import TabAppHost, get_connection_actions_module, resolve_icon
from main.tool_tabs.registry import register_tab
from ui.button_manager import button_manager

CONNECTION_ITEMS = [
    ("pull", "Pull"),
    ("connect", "Conn"),
    ("delete", "Del"),
    ("crossing", "Cross"),
    ("_phase_r", "R"),
    ("_phase_u", "U"),
    ("_clear", "SelAll"),
    ("pencil", "Pencil"),
    ("hand", "Box"),
    ("back", "Undo"),
    ("redo", "Redo"),
    ("conn_reset", "Reset"),
    ("apply", "Apply"),
    ("cancel", "Cancel"),
]

_HOST_CACHE = {}


def _get_host(context) -> TabAppHost:
    key = id(context)
    if key not in _HOST_CACHE:
        _HOST_CACHE[key] = TabAppHost(context=context)
    return _HOST_CACHE[key]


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


@register_action("_phase_r")
def _act_phase_r(host: TabAppHost):
    _call_legacy_conn("handle_connection_phase_start", host)


@register_action("_phase_u")
def _act_phase_u(host: TabAppHost):
    _call_legacy_conn("handle_connection_phase_end", host)


@register_action("_clear")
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
    host = _get_host(context)
    container = BoxLayout(orientation="vertical", spacing=dp(3), padding=[dp(2), dp(2), dp(2), dp(2)])

    header = Label(
        text="CONN",
        font_size="9sp",
        bold=True,
        size_hint_y=None,
        height=dp(16),
    )
    container.add_widget(header)

    scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
    btn_col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(3), padding=[0, 0, 0, 0])
    btn_col.bind(minimum_height=btn_col.setter("height"))

    for act_name, fallback_txt in CONNECTION_ITEMS:
        category = "menu" if act_name == "connection" else "connection"
        icon_path = resolve_icon(category, act_name)
        btn = button_manager.create_icon_text_button(
            text=fallback_txt,
            icon_name=icon_path or act_name,
            on_press=lambda _b, a=act_name: ActionDispatcher.dispatch(a, host),
            name=f"tab_conn_{act_name}",
            style="primary" if act_name in ("connect", "apply") else "neutral",
            height=24,
            icon_size=14,
            font_size="9sp",
            scope="tool_tab_connection",
        )
        btn.size_hint = (1, None)
        btn.height = dp(24)
        btn_col.add_widget(btn)

    scroll.add_widget(btn_col)
    container.add_widget(scroll)
    return container
