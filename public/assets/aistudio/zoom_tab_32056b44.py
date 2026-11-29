from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from main.tool_tabs.action_dispatcher import ActionDispatcher, register_action
from main.tool_tabs.bridge_0132 import TabAppHost, get_zoom_actions_module, resolve_icon
from main.tool_tabs.registry import register_tab
from ui.button_manager import button_manager

ZOOM_ITEMS = [
    ("zoom_in", "+"),
    ("zoom_out", "-"),
    ("zoom_all", "All"),
    ("zoom_box", "Box"),
    ("zoom_reset", "1:1"),
    ("zoom_back", "Undo"),
    ("zoom_redo", "Redo"),
]

_HOST_CACHE = {}


def _get_host(context) -> TabAppHost:
    key = id(context)
    if key not in _HOST_CACHE:
        _HOST_CACHE[key] = TabAppHost(context=context)
    return _HOST_CACHE[key]


def _call_legacy_zoom(func_name: str, host: TabAppHost):
    mod = get_zoom_actions_module()
    if mod is not None and hasattr(mod, func_name):
        try:
            getattr(mod, func_name)(host)
            return True
        except Exception as exc:
            print(f"[zoom_tab] Error calling {func_name}: {exc}")
    return False


@register_action("zoom_in")
def _act_zoom_in(host: TabAppHost):
    if not _call_legacy_zoom("handle_zoom_in", host):
        sheet = host.context.get("a4_sheet")
        if sheet is not None and hasattr(sheet, "set_orientation"):
            sheet.set_orientation("portrait")


@register_action("zoom_out")
def _act_zoom_out(host: TabAppHost):
    if not _call_legacy_zoom("handle_zoom_out", host):
        sheet = host.context.get("a4_sheet")
        if sheet is not None and hasattr(sheet, "set_orientation"):
            sheet.set_orientation("landscape")


@register_action("zoom_all")
def _act_zoom_all(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_all", host)


@register_action("zoom_box")
def _act_zoom_box(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_box", host)


@register_action("zoom_reset")
def _act_zoom_reset(host: TabAppHost):
    if not _call_legacy_zoom("handle_zoom_reset", host):
        sheet = host.context.get("a4_sheet")
        if sheet is not None and hasattr(sheet, "clear_auto_drawings"):
            sheet.clear_auto_drawings()


@register_action("zoom_back")
def _act_zoom_back(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_back", host)


@register_action("zoom_redo")
def _act_zoom_redo(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_redo", host)


@register_tab(tab_id="zoom", title="Zoom", icon_name="zoom_in", order=10)
def build_zoom_tab(context):
    host = _get_host(context)
    container = BoxLayout(orientation="vertical", spacing=dp(3), padding=[dp(2), dp(2), dp(2), dp(2)])

    header = Label(
        text="ZOOM",
        font_size="9sp",
        bold=True,
        size_hint_y=None,
        height=dp(16),
    )
    container.add_widget(header)

    scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
    btn_col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(3), padding=[0, 0, 0, 0])
    btn_col.bind(minimum_height=btn_col.setter("height"))

    for act_name, fallback_txt in ZOOM_ITEMS:
        icon_path = resolve_icon("zoom", act_name)
        btn = button_manager.create_icon_text_button(
            text=fallback_txt,
            icon_name=icon_path or act_name,
            on_press=lambda _b, a=act_name: ActionDispatcher.dispatch(a, host),
            name=f"tab_zoom_{act_name}",
            style="neutral",
            height=24,
            icon_size=14,
            font_size="9sp",
            scope="tool_tab_zoom",
        )
        btn.size_hint = (1, None)
        btn.height = dp(24)
        btn_col.add_widget(btn)

    scroll.add_widget(btn_col)
    container.add_widget(scroll)
    return container
