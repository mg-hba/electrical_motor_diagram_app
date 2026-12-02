"""
================================================================================
File: main/tool_tabs/zoom_tab.py
Purpose: Zoom controls view shared by docked tool_bar tab (vertical) and
         floating Zoom Toolbox form (compact 1-row icon strip).
Version: 0.1.5
================================================================================
"""

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from main.tool_tabs.action_dispatcher import ActionDispatcher, register_action
from main.tool_tabs.host import TabAppHost, resolve_icon
from main.tool_tabs.registry import register_tab
from services import diagram_service
from services.mode_coordinator import register_zoom_view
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
    """Zoom controls for docked tool_bar tab and floating Zoom Toolbox form."""

    def __init__(
        self,
        host: TabAppHost,
        scope: str = "tool_tab_zoom",
        show_header: bool = True,
        button_height: int = 30,
        font_size: str = "10sp",
        layout_mode: str = "vertical",
        **kwargs,
    ):
        super().__init__(
            orientation="vertical",
            spacing=dp(3),
            padding=[dp(2), dp(2), dp(2), dp(2)],
            **kwargs,
        )
        self.host = host
        self.scope = scope
        self.layout_mode = layout_mode
        self._buttons = {}

        if show_header:
            header = Label(
                text="ZOOM",
                font_size="10sp",
                bold=True,
                color=(0.14, 0.24, 0.40, 1.0),
                size_hint_y=None,
                height=dp(18),
            )
            self.add_widget(header)

        if layout_mode == "compact":
            row = BoxLayout(
                orientation="horizontal",
                size_hint=(1, 1),
                spacing=dp(4),
                padding=[dp(2), dp(2), dp(2), dp(2)],
            )
            for act_name, fallback_txt in ZOOM_ITEMS:
                icon_path = resolve_icon("zoom", act_name)
                btn_name = f"{scope}_{act_name}"
                if act_name == "zoom_box":
                    btn = button_manager.create_icon_button(
                        icon_name=icon_path or act_name,
                        text=fallback_txt,
                        on_press=lambda _b, a=act_name: ActionDispatcher.dispatch(a, self.host),
                        name=btn_name,
                        size=(36, 34),
                        scope=scope,
                        mode="toggle",
                        is_active=False,
                        group="diagram_tools",
                        active_style="warning",
                        inactive_style="neutral",
                    )
                else:
                    btn = button_manager.create_icon_button(
                        icon_name=icon_path or act_name,
                        text=fallback_txt,
                        on_press=lambda _b, a=act_name: ActionDispatcher.dispatch(a, self.host),
                        name=btn_name,
                        style="neutral",
                        size=(36, 34),
                        scope=scope,
                    )
                btn.size_hint = (1, None)
                btn.height = dp(34)
                self._buttons[act_name] = btn
                row.add_widget(btn)
            self.add_widget(row)
            return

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
            btn_name = f"{scope}_{act_name}"
            if act_name == "zoom_box":
                btn = button_manager.create_toggle_button(
                    text=fallback_txt,
                    icon_name=icon_path or act_name,
                    on_press=lambda _b, a=act_name: ActionDispatcher.dispatch(a, self.host),
                    name=btn_name,
                    is_active=False,
                    height=button_height,
                    icon_size=max(14, int(button_height * 0.5)),
                    font_size=font_size,
                    scope=scope,
                    group="diagram_tools",
                    active_style="warning",
                    inactive_style="neutral",
                )
            else:
                btn = button_manager.create_icon_text_button(
                    text=fallback_txt,
                    icon_name=icon_path or act_name,
                    on_press=lambda _b, a=act_name: ActionDispatcher.dispatch(a, self.host),
                    name=btn_name,
                    style="neutral",
                    height=button_height,
                    icon_size=max(14, int(button_height * 0.5)),
                    font_size=font_size,
                    scope=scope,
                )
            btn.size_hint = (1, None)
            btn.height = dp(button_height)
            self._buttons[act_name] = btn
            btn_col.add_widget(btn)

        scroll.add_widget(btn_col)
        self.add_widget(scroll)

    def highlight_box_mode(self, active: bool):
        btn = self._buttons.get("zoom_box")
        if btn is not None:
            btn.set_active(bool(active))


@register_action("zoom_in")
def _act_zoom_in(host: TabAppHost):
    diagram_service.zoom_in(host)


@register_action("zoom_out")
def _act_zoom_out(host: TabAppHost):
    diagram_service.zoom_out(host)


@register_action("zoom_all")
def _act_zoom_all(host: TabAppHost):
    diagram_service.zoom_all(host)


@register_action("zoom_box")
def _act_zoom_box(host: TabAppHost):
    diagram_service.toggle_zoom_box(host)


@register_action("zoom_reset")
def _act_zoom_reset(host: TabAppHost):
    diagram_service.zoom_reset(host)


@register_action("zoom_back")
def _act_zoom_back(host: TabAppHost):
    diagram_service.zoom_back(host)


@register_action("zoom_redo")
def _act_zoom_redo(host: TabAppHost):
    diagram_service.zoom_redo(host)


@register_tab(tab_id="zoom", title="Zoom", icon_name="zoom_in", order=10)
def build_zoom_tab(context):
    host = context.get("_zoom_host")
    if host is None:
        host = TabAppHost(context=context)
        context["_zoom_host"] = host

    view = ZoomTabView(host=host, scope="tool_tab_zoom", show_header=True)
    host.zoom_tab = view
    app = host.app
    if app is not None:
        app.zoom_panel = view
        register_zoom_view(app, view)
    return view
