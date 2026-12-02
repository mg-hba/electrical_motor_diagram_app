from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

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
    """Plugin-driven tabbed tool_bar supporting 1-column (<=15%) and 2-column (>15%) modes."""

    DUAL_COLUMN_RATIO = 0.15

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
        self._workspace_width = 0.0
        self._dual_mode = False
        self._active_tab_id = None
        self._secondary_tab_id = "connection"
        self._tab_buttons = {}
        self._dual_tab_buttons = {}
        self._tab_widgets = {}

        self._load_tab_plugins()

        with self.canvas.before:
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg, width=self._sync_layout_mode)

        # Single-column containers
        self.single_container = BoxLayout(orientation="vertical", size_hint=(1, 1), spacing=dp(2))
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
        self.single_container.add_widget(self.tab_strip)
        self.single_container.add_widget(self.tab_body)

        # Dual-column containers (> 15% workspace width)
        self.dual_container = BoxLayout(orientation="horizontal", size_hint=(1, 1), spacing=dp(2))

        self.dual_left_col = BoxLayout(orientation="vertical", size_hint=(0.48, 1), spacing=dp(2))
        self._pinned_zoom_badge = Label(
            text="Zoom",
            font_size="10sp",
            bold=True,
            color=(1.0, 1.0, 1.0, 1.0),
            size_hint_y=None,
            height=dp(26),
        )
        with self._pinned_zoom_badge.canvas.before:
            Color(0.14, 0.42, 0.78, 1.0)
            self._zoom_badge_bg = Rectangle(
                pos=self._pinned_zoom_badge.pos, size=self._pinned_zoom_badge.size
            )
        self._pinned_zoom_badge.bind(
            pos=lambda i, _v: setattr(self._zoom_badge_bg, "pos", i.pos),
            size=lambda i, _v: setattr(self._zoom_badge_bg, "size", i.size),
        )
        self.dual_left_body = BoxLayout(orientation="vertical", size_hint=(1, 1), spacing=0)
        self.dual_left_col.add_widget(self._pinned_zoom_badge)
        self.dual_left_col.add_widget(self.dual_left_body)

        self._dual_divider = BoxLayout(size_hint=(None, 1), width=dp(1))
        with self._dual_divider.canvas.before:
            Color(0.70, 0.76, 0.84, 0.9)
            self._div_rect = Rectangle(pos=self._dual_divider.pos, size=self._dual_divider.size)
        self._dual_divider.bind(
            pos=lambda i, _v: setattr(self._div_rect, "pos", i.pos),
            size=lambda i, _v: setattr(self._div_rect, "size", i.size),
        )

        self.dual_right_col = BoxLayout(orientation="vertical", size_hint=(0.52, 1), spacing=dp(2))
        self.dual_right_strip = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(54),
            spacing=dp(2),
        )
        self.dual_right_body = BoxLayout(orientation="vertical", size_hint=(1, 1), spacing=0)
        self.dual_right_col.add_widget(self.dual_right_strip)
        self.dual_right_col.add_widget(self.dual_right_body)

        self.dual_container.add_widget(self.dual_left_col)
        self.dual_container.add_widget(self._dual_divider)
        self.dual_container.add_widget(self.dual_right_col)

        self.add_widget(self.single_container)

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

    def set_workspace_width(self, workspace_width: float):
        self._workspace_width = float(workspace_width or 0.0)
        self._sync_layout_mode()

    def _is_dual_width(self) -> bool:
        if self._workspace_width > 20.0:
            return (float(self.width) / self._workspace_width) > self.DUAL_COLUMN_RATIO
        return False

    def _sync_layout_mode(self, *_args):
        want_dual = self._is_dual_width()
        if want_dual != self._dual_mode:
            self._dual_mode = want_dual
            self._apply_mode_containers()
        elif not self._dual_mode:
            self._sync_tab_orientation()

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
        self.dual_right_strip.clear_widgets()
        self._dual_tab_buttons.clear()

        for desc in TabRegistry.get_all():
            btn = _TabSwitchButton(
                tab_id=desc.tab_id,
                title=desc.title,
                on_select=self.select_tab,
            )
            self._tab_buttons[desc.tab_id] = btn
            self.tab_strip.add_widget(btn)

            if desc.tab_id != "zoom":
                dbtn = _TabSwitchButton(
                    tab_id=desc.tab_id,
                    title=desc.title,
                    on_select=self.select_tab,
                )
                dbtn.size_hint = (1, None)
                dbtn.height = dp(26)
                self._dual_tab_buttons[desc.tab_id] = dbtn
                self.dual_right_strip.add_widget(dbtn)

        right_count = max(1, len(self._dual_tab_buttons))
        self.dual_right_strip.height = dp(26) * right_count + dp(2) * max(0, right_count - 1)

    def _ensure_tab_widget(self, tab_id: str):
        widget = self._tab_widgets.get(tab_id)
        if widget is None:
            desc = TabRegistry.get(tab_id)
            if desc is None:
                return None
            widget = desc.builder(self.context)
            if widget is not None:
                self._tab_widgets[tab_id] = widget
        return widget

    @staticmethod
    def _attach_widget(container, widget):
        if widget is None:
            return
        if widget.parent is container:
            return
        if widget.parent is not None:
            widget.parent.remove_widget(widget)
        container.add_widget(widget)

    def _apply_mode_containers(self):
        self.tab_body.clear_widgets()
        self.dual_left_body.clear_widgets()
        self.dual_right_body.clear_widgets()
        self.clear_widgets()

        if self._dual_mode:
            self.add_widget(self.dual_container)
            zoom_widget = self._ensure_tab_widget("zoom")
            self._attach_widget(self.dual_left_body, zoom_widget)

            sec_id = self._secondary_tab_id
            if sec_id == "zoom" or TabRegistry.get(sec_id) is None:
                sec_id = "connection"
            app = self.context.get("app")
            if app is not None and getattr(app, "edit_diagram_panel", None) is not None:
                sec_id = "edit"
            self._secondary_tab_id = sec_id
            for tid, btn in self._dual_tab_buttons.items():
                btn.set_active(tid == sec_id)
            sec_widget = self._ensure_tab_widget(sec_id)
            self._attach_widget(self.dual_right_body, sec_widget)
        else:
            self.add_widget(self.single_container)
            self._sync_tab_orientation()
            active_id = self._active_tab_id or "zoom"
            for tid, btn in self._tab_buttons.items():
                btn.set_active(tid == active_id)
            active_widget = self._ensure_tab_widget(active_id)
            self._attach_widget(self.tab_body, active_widget)

    def get_tab_widget(self, tab_id: str):
        return self._tab_widgets.get(tab_id)

    def select_tab(self, tab_id: str):
        desc = TabRegistry.get(tab_id)
        if desc is None:
            return None

        if tab_id != "zoom":
            self._secondary_tab_id = tab_id

        if self._dual_mode:
            zoom_widget = self._ensure_tab_widget("zoom")
            self._attach_widget(self.dual_left_body, zoom_widget)
            if tab_id == "zoom":
                return zoom_widget
            self._active_tab_id = tab_id
            for tid, btn in self._dual_tab_buttons.items():
                btn.set_active(tid == tab_id)
            for tid, btn in self._tab_buttons.items():
                btn.set_active(tid == tab_id)
            widget = self._ensure_tab_widget(tab_id)
            self.dual_right_body.clear_widgets()
            self._attach_widget(self.dual_right_body, widget)
            return widget

        self._active_tab_id = tab_id
        for tid, btn in self._tab_buttons.items():
            btn.set_active(tid == tab_id)
        widget = self._ensure_tab_widget(tab_id)
        self.tab_body.clear_widgets()
        self._attach_widget(self.tab_body, widget)
        return widget
