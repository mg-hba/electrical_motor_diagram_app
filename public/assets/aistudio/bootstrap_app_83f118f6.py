import os
import shutil

TARGET_ROOT = "/storage/emulated/0/python/Kivy/motor_diagram_app/0.1.0"
LEGACY_0132_ROOT = "/storage/emulated/0/python/Kivy/motor_diagram_app/0.1.3.2"

PACKAGE_FILES = {
    "main/tool_tabs/__init__.py": """from .registry import TabDescriptor, TabRegistry, register_tab

__all__ = ["TabDescriptor", "TabRegistry", "register_tab"]
""",

    "main/tool_tabs/registry.py": """from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass
class TabDescriptor:
    tab_id: str
    title: str
    icon_name: str
    builder: Callable
    order: int = 100


class _TabRegistry:
    def __init__(self):
        self._tabs: Dict[str, TabDescriptor] = {}

    def register(self, descriptor: TabDescriptor):
        self._tabs[descriptor.tab_id] = descriptor

    def get_all(self) -> List[TabDescriptor]:
        return sorted(self._tabs.values(), key=lambda item: (item.order, item.title))

    def get(self, tab_id: str):
        return self._tabs.get(tab_id)


TabRegistry = _TabRegistry()


def register_tab(tab_id: str, title: str, icon_name: str, builder: Callable = None, order: int = 100):
    def _decorator(cls_or_fn):
        actual_builder = cls_or_fn if callable(cls_or_fn) else builder
        TabRegistry.register(
            TabDescriptor(
                tab_id=tab_id,
                title=title,
                icon_name=icon_name,
                builder=actual_builder,
                order=order,
            )
        )
        return cls_or_fn

    return _decorator
""",

    "main/tool_tabs/action_dispatcher.py": """from typing import Callable, Dict


class _ActionDispatcher:
    def __init__(self):
        self._handlers: Dict[str, Callable] = {}

    def register(self, action_key: str, handler: Callable):
        self._handlers[action_key] = handler

    def dispatch(self, action_key: str, host):
        handler = self._handlers.get(action_key)
        if callable(handler):
            return handler(host)
        return None


ActionDispatcher = _ActionDispatcher()


def register_action(action_key: str):
    def _decorator(fn: Callable):
        ActionDispatcher.register(action_key, fn)
        return fn

    return _decorator
""",

    "main/tool_tabs/bridge_0132.py": f"""import os
import sys
from kivy.app import App

LEGACY_PATH = {LEGACY_0132_ROOT!r}
ICONS_PATH = os.path.join(LEGACY_PATH, "assets", "icons")


class TabAppHost:
    def __init__(self, context=None):
        self.context = context or {{}}
        self._saved_snapshot = None
        self.connection_panel = None
        self.zoom_panel = None

    @property
    def root(self):
        app = App.get_running_app()
        return getattr(app, "root", None)

    @property
    def winding_widget(self):
        drow_sec = self.context.get("drow_section")
        if drow_sec is not None and hasattr(drow_sec, "winding_widget"):
            return drow_sec.winding_widget
        sheet = self.context.get("a4_sheet")
        if sheet is not None and hasattr(sheet, "winding_widget"):
            return sheet.winding_widget
        app = App.get_running_app()
        return getattr(app, "winding_widget", None)


def ensure_legacy_path():
    if os.path.isdir(LEGACY_PATH) and LEGACY_PATH not in sys.path:
        sys.path.insert(0, LEGACY_PATH)


def resolve_icon(category: str, name: str):
    ensure_legacy_path()
    candidate = os.path.join(ICONS_PATH, category, f"{{name}}.png")
    if os.path.exists(candidate):
        return candidate
    fallback = os.path.join(ICONS_PATH, "common", f"{{name}}.png")
    if os.path.exists(fallback):
        return fallback
    return ""


def get_zoom_actions_module():
    ensure_legacy_path()
    try:
        import app.app_zoom as mod
        return mod
    except ImportError:
        return None


def get_connection_actions_module():
    ensure_legacy_path()
    try:
        import app.app_connection_actions as mod
        return mod
    except ImportError:
        return None
""",

    "main/tool_tabs/zoom_tab.py": """from kivy.metrics import dp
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
""",

    "main/tool_tabs/connection_tab.py": """from kivy.metrics import dp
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
""",
}


def _clear_pycache(root_dir):
    for current_root, dirs, _files in os.walk(root_dir):
        if "__pycache__" in dirs:
            shutil.rmtree(os.path.join(current_root, "__pycache__"), ignore_errors=True)


def build_package(root_dir=TARGET_ROOT):
    for rel_path, content in PACKAGE_FILES.items():
        full_path = os.path.join(root_dir, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as fp:
            fp.write(content.lstrip("\n"))
    _clear_pycache(root_dir)
    print(f"Created main/tool_tabs package and cleared __pycache__ in: {root_dir}")


if __name__ == "__main__":
    build_package()
