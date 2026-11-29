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


class ZoomTabView(BoxLayout):
    """Zoom controls docked inside tool_bar replacing FloatingZoomPanel."""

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
            text="ZOOM",
            font_size="10sp",
            bold=True,
            color=(0.14, 0.24, 0.40, 1.0),
            size_hint_y=None,
            height=dp(18),
        )
        self.add_widget(header)

        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
        btn_col = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(4),
            padding=[0, 0, 0, 0],
        )
        btn_col.bind(minimum_height=btn_col.setter("height"))

        for act_name, fallback_txt in ZOOM_ITEMS:
            icon_path = resolve_icon("zoom", act_name)
            btn = button_manager.create_icon_text_button(
                text=fallback_txt,
                icon_name=icon_path or act_name,
                on_press=lambda _b, a=act_name: ActionDispatcher.dispatch(a, self.host),
                name=f"tab_zoom_{act_name}",
                style="neutral",
                height=30,
                icon_size=15,
                font_size="10sp",
                scope="tool_tab_zoom",
            )
            btn.size_hint = (1, None)
            btn.height = dp(30)
            self._buttons[act_name] = btn
            btn_col.add_widget(btn)

        scroll.add_widget(btn_col)
        self.add_widget(scroll)

    def highlight_box_mode(self, active: bool):
        btn = self._buttons.get("zoom_box")
        if btn is not None:
            btn.set_style("warning" if active else "neutral")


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
    _call_legacy_zoom("handle_zoom_in", host)


@register_action("zoom_out")
def _act_zoom_out(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_out", host)


@register_action("zoom_all")
def _act_zoom_all(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_all", host)


@register_action("zoom_box")
def _act_zoom_box(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_box", host)


@register_action("zoom_reset")
def _act_zoom_reset(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_reset", host)


@register_action("zoom_back")
def _act_zoom_back(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_back", host)


@register_action("zoom_redo")
def _act_zoom_redo(host: TabAppHost):
    _call_legacy_zoom("handle_zoom_redo", host)


@register_tab(tab_id="zoom", title="Zoom", icon_name="zoom_in", order=10)
def build_zoom_tab(context):
    host = context.get("_zoom_host")
    if host is None:
        host = TabAppHost(context=context)
        context["_zoom_host"] = host

    view = ZoomTabView(host=host)
    host.zoom_tab = view
    app = host.app
    if app is not None:
        app.zoom_panel = view
    return view
