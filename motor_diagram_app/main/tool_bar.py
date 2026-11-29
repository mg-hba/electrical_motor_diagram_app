from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button

from main.tool_tabs import TabRegistry


class _TabSwitchButton(Button):
    def __init__(self, tab_id, title, on_select, **kwargs):
        super().__init__(
            text=title,
            font_size="10sp",
            bold=True,
            size_hint=(1, None),
            height=dp(26),
            background_normal="",
            background_color=(0.72, 0.79, 0.89, 1.0),
            color=(0.08, 0.14, 0.24, 1.0),
            **kwargs,
        )
        self.tab_id = tab_id
        self._on_select = on_select

    def set_active(self, active: bool):
        if active:
            self.background_color = (0.14, 0.42, 0.78, 1.0)
            self.color = (1.0, 1.0, 1.0, 1.0)
        else:
            self.background_color = (0.72, 0.79, 0.89, 1.0)
            self.color = (0.08, 0.14, 0.24, 1.0)

    def on_release(self):
        if callable(self._on_select):
            self._on_select(self.tab_id)
        return super().on_release()


class ToolBarSection(BoxLayout):
    """Plugin-driven tabbed tool_bar inside layout_bar (DrowBarSection)."""

    def __init__(self, context=None, bg_color=(0.88, 0.91, 0.95, 1.0), **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(2),
            padding=[dp(2), dp(2), dp(2), dp(2)],
            size_hint=(None, 1),
            width=dp(76),
            **kwargs,
        )
        self.context = context if context is not None else {}
        self.context.setdefault("tool_bar", self)
        self._active_tab_id = None
        self._tab_buttons = {}
        self._tab_widgets = {}

        self._load_tab_plugins()

        with self.canvas.before:
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg, width=self._sync_tab_orientation)

        self.tab_strip = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(54),
            spacing=dp(2),
            padding=[0, 0, 0, 0],
        )
        self.tab_body = BoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            spacing=0,
            padding=[0, 0, 0, 0],
        )

        self.add_widget(self.tab_strip)
        self.add_widget(self.tab_body)

        self._build_tab_buttons()
        self._sync_tab_orientation()

        tabs = TabRegistry.get_all()
        if tabs:
            self.select_tab(tabs[0].tab_id)

    @staticmethod
    def _load_tab_plugins():
        from main.tool_tabs import zoom_tab, connection_tab, edit_tab  # noqa: F401

    def _sync_bg(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _sync_tab_orientation(self, *_args):
        count = max(1, len(self._tab_buttons))
        if self.width >= dp(136) and count > 1:
            self.tab_strip.orientation = "horizontal"
            self.tab_strip.height = dp(26)
            for btn in self._tab_buttons.values():
                btn.size_hint = (1.0 / count, None)
                btn.height = dp(26)
        else:
            self.tab_strip.orientation = "vertical"
            self.tab_strip.height = dp(26) * count + dp(2) * max(0, count - 1)
            for btn in self._tab_buttons.values():
                btn.size_hint = (1, None)
                btn.height = dp(26)

    def _build_tab_buttons(self):
        self.tab_strip.clear_widgets()
        self._tab_buttons.clear()
        for desc in TabRegistry.get_all():
            btn = _TabSwitchButton(
                tab_id=desc.tab_id,
                title=desc.title,
                on_select=self.select_tab,
            )
            self._tab_buttons[desc.tab_id] = btn
            self.tab_strip.add_widget(btn)

    def get_tab_widget(self, tab_id: str):
        return self._tab_widgets.get(tab_id)

    def select_tab(self, tab_id: str):
        desc = TabRegistry.get(tab_id)
        if desc is None:
            return None
        self._active_tab_id = tab_id
        for tid, btn in self._tab_buttons.items():
            btn.set_active(tid == tab_id)

        widget = self._tab_widgets.get(tab_id)
        if widget is None:
            widget = desc.builder(self.context)
            if widget is not None:
                self._tab_widgets[tab_id] = widget

        self.tab_body.clear_widgets()
        if widget is not None:
            self.tab_body.add_widget(widget)
        return widget
