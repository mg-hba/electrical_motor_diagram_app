import json
import os

from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from ui.button_manager import button_manager
from utils.theme import DialogTheme, IconPaths, Theme

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMS_STATE_FILE = os.path.join(BASE_DIR, "forms_state.json")

FOOTER_STYLE_MAP = {
    "back": "neutral",
    "next": "primary",
    "cancel": "danger",
    "apply": "warning",
    "save": "success",
}


class FormStateStore:
    """Persists and loads form position (x, y) and height or layout ratios in JSON."""

    @staticmethod
    def load_all():
        if not os.path.exists(FORMS_STATE_FILE):
            return {}
        try:
            with open(FORMS_STATE_FILE, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError) as exc:
            print(f"[FormStateStore] Error reading JSON: {exc}")
            return {}

    @staticmethod
    def save_dict(key, payload):
        data = FormStateStore.load_all()
        existing = data.get(key)
        merged = dict(existing) if isinstance(existing, dict) else {}
        merged.update(payload)
        data[key] = merged
        try:
            with open(FORMS_STATE_FILE, "w", encoding="utf-8") as fp:
                json.dump(data, fp, indent=4, ensure_ascii=True)
        except OSError as exc:
            print(f"[FormStateStore] Error writing JSON for {key}: {exc}")

    @staticmethod
    def save_form(form_id, x, y, height):
        if form_id == "main_body_bars":
            FormStateStore.save_dict(
                form_id,
                {
                    "action_ratio": float(x),
                    "drow_ratio": float(y),
                    "comment_ratio": float(height),
                },
            )
            return
        FormStateStore.save_dict(
            form_id,
            {
                "x": float(x),
                "y": float(y),
                "height": float(height),
            },
        )


class BottomResizeBar(Widget):
    """Center-grip resize bar with generous touch hit area and no extra lines."""

    def __init__(self, on_delta_y, on_finish, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(18)
        self._resizing = False
        self._last_y = 0.0
        self._on_delta_y = on_delta_y
        self._on_finish = on_finish

        r = dp(DialogTheme.CARD_RADIUS)
        with self.canvas.before:
            self._bg_color = Color(*DialogTheme.FOOTER_BG)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[0, 0, r, r])
            self._grip_color = Color(*DialogTheme.RESIZE_HANDLE_COLOR)
            self._grip_line = Line(points=[0, 0, 0, 0], width=dp(2.2))

        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

    def _hit_test(self, pos):
        pad = dp(10)
        return (self.x - pad <= pos[0] <= self.right + pad) and (
            self.y - pad <= pos[1] <= self.top + pad
        )

    def _sync_canvas(self, *_args):
        r = dp(DialogTheme.CARD_RADIUS)
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [0, 0, r, r]

        grip_w = min(dp(56), self.width * 0.25)
        cx = self.x + self.width * 0.5
        cy = self.y + self.height * 0.5
        self._grip_line.points = [cx - grip_w * 0.5, cy, cx + grip_w * 0.5, cy]

    def on_touch_down(self, touch):
        if self._hit_test(touch.pos):
            touch.grab(self)
            self._resizing = True
            self._last_y = touch.y
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self and self._resizing:
            dy = touch.y - self._last_y
            self._last_y = touch.y
            if self._on_delta_y:
                self._on_delta_y(dy)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self._resizing = False
            if self._on_finish:
                self._on_finish()
            return True
        return super().on_touch_up(touch)


class FormTitleBar(BoxLayout):
    """Title bar with left menu ('='), 16sp title, 12sp comment below, and '_' / 'x' buttons."""

    def __init__(
        self,
        title_text,
        comment_text,
        scope_id,
        on_drag_delta,
        on_drag_finish,
        on_minimize,
        on_close,
        on_menu=None,
        show_menu_button=False,
        menu_icon="menu",
        min_icon="minimize",
        close_icon="close",
        **kwargs,
    ):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(DialogTheme.HEADER_HEIGHT_DP),
            padding=list(DialogTheme.HEADER_PADDING),
            spacing=dp(DialogTheme.HEADER_SPACING_DP),
            **kwargs,
        )
        self._dragging = False
        self._last_pos = (0.0, 0.0)
        self._on_drag_delta = on_drag_delta
        self._on_drag_finish = on_drag_finish

        r = dp(DialogTheme.CARD_RADIUS)
        with self.canvas.before:
            self._bg_color = Color(*DialogTheme.HEADER_BG)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[r, r, 0, 0])
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        btn_w, btn_h = DialogTheme.HEADER_BUTTON_SIZE

        if show_menu_button:
            menu_btn = button_manager.create_header_button(
                icon_name=menu_icon,
                text="=",
                style=DialogTheme.ACTION_BUTTON_TYPE,
                size=(btn_w, btn_h),
                on_press=lambda _btn: on_menu() if callable(on_menu) else None,
                name=f"{scope_id}_menu",
                scope=scope_id,
            )
            menu_btn.pos_hint = {"center_y": 0.5}
            self.add_widget(menu_btn)

        text_col = BoxLayout(orientation="vertical", spacing=dp(2))

        self.title_label = Label(
            text=title_text,
            font_size=sp(16),
            bold=True,
            color=DialogTheme.HEADER_TEXT_COLOR,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        self.title_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        self.comment_label = Label(
            text=comment_text,
            font_size=sp(12),
            color=DialogTheme.HEADER_COMMENT_COLOR,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        self.comment_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        text_col.add_widget(self.title_label)
        text_col.add_widget(self.comment_label)
        self.add_widget(text_col)

        min_btn = button_manager.create_header_button(
            icon_name=min_icon,
            text="_",
            style=DialogTheme.MINIMIZE_BUTTON_TYPE,
            size=(btn_w, btn_h),
            on_press=lambda _btn: on_minimize(),
            name=f"{scope_id}_min",
            scope=scope_id,
        )
        min_btn.pos_hint = {"center_y": 0.5}

        close_btn = button_manager.create_header_button(
            icon_name=close_icon,
            text="x",
            style=DialogTheme.CLOSE_BUTTON_TYPE,
            size=(btn_w, btn_h),
            on_press=lambda _btn: on_close(),
            name=f"{scope_id}_close",
            scope=scope_id,
        )
        close_btn.pos_hint = {"center_y": 0.5}

        self.add_widget(min_btn)
        self.add_widget(close_btn)

    def _sync_canvas(self, *_args):
        r = dp(DialogTheme.CARD_RADIUS)
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [r, r, 0, 0]

    def on_touch_down(self, touch):
        for child in self.children:
            if isinstance(child, ButtonBehavior) and child.collide_point(*touch.pos):
                return super().on_touch_down(touch)

        if self.collide_point(*touch.pos):
            touch.grab(self)
            self._dragging = True
            self._last_pos = touch.pos
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self and self._dragging:
            dx = touch.x - self._last_pos[0]
            dy = touch.y - self._last_pos[1]
            self._last_pos = touch.pos
            if self._on_drag_delta:
                self._on_drag_delta(dx, dy)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self._dragging = False
            if self._on_drag_finish:
                self._on_drag_finish()
            return True
        return super().on_touch_up(touch)


class FormWindow(BoxLayout):
    """Form window supporting z-order bring-to-front, clean hide-on-minimize, drag, and resize."""

    ALLOWED_FOOTER_BUTTONS = ("back", "next", "cancel", "apply", "save")
    WIDTH_RATIO = 0.90

    def __init__(
        self,
        form_id,
        title,
        comment,
        parent_container,
        parent_form=None,
        action_host=None,
        fullscreen=False,
        body_builder=None,
        footer_buttons=None,
        footer_icons=None,
        on_footer_action=None,
        on_minimize_state=None,
        on_close_state=None,
        on_menu=None,
        show_menu_button=False,
        menu_icon="menu",
        min_icon="minimize",
        close_icon="close",
        min_height_dp=None,
        **kwargs,
    ):
        super().__init__(orientation="vertical", size_hint=(None, None), spacing=0, padding=0, **kwargs)
        self.form_id = form_id
        self.title = title
        self.comment = comment
        self.scope_id = f"form:{form_id}"
        self.parent_container = parent_container
        self.parent_form = parent_form
        self.action_host = action_host
        self.child_forms = []
        self.fullscreen = bool(fullscreen)
        self.on_footer_action = on_footer_action
        self.on_minimize_state = on_minimize_state
        self.on_close_state = on_close_state
        self.min_height = dp(min_height_dp if min_height_dp is not None else DialogTheme.MIN_HEIGHT_DP)

        self._is_minimized = False
        self._minimized_by_parent = False
        self._normal_height = None
        self._saved_pos_before_min = None
        self._geometry_ready = False

        if self.parent_form is not None and hasattr(self.parent_form, "child_forms"):
            if self not in self.parent_form.child_forms:
                self.parent_form.child_forms.append(self)

        r = 0 if self.fullscreen else dp(DialogTheme.CARD_RADIUS)
        with self.canvas.before:
            self._bg_color = Color(*DialogTheme.BODY_BG)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
        with self.canvas.after:
            self._border_color = Color(*DialogTheme.CARD_BORDER_COLOR)
            self._border_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, r),
                width=DialogTheme.CARD_BORDER_WIDTH,
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        self.title_bar = FormTitleBar(
            title_text=title,
            comment_text=comment,
            scope_id=self.scope_id,
            on_drag_delta=self._on_drag_delta,
            on_drag_finish=self._persist_geometry,
            on_minimize=lambda: self.toggle_minimize(from_parent=False),
            on_close=self.close_form,
            on_menu=on_menu,
            show_menu_button=show_menu_button,
            menu_icon=menu_icon,
            min_icon=min_icon,
            close_icon=close_icon,
        )
        self.add_widget(self.title_bar)

        self.body_container = BoxLayout(
            orientation="vertical",
            padding=[0, 0, 0, 0] if self.fullscreen else [dp(p) for p in DialogTheme.BODY_PADDING],
            spacing=0 if self.fullscreen else dp(DialogTheme.BODY_SPACING_DP),
            size_hint=(1, 1),
        )
        if callable(body_builder):
            body_builder(self.body_container, self)
        self.add_widget(self.body_container)

        requested = [b.lower() for b in (footer_buttons or []) if b.lower() in self.ALLOWED_FOOTER_BUTTONS]
        icons_map = {str(k).lower(): v for k, v in (footer_icons or {}).items()}
        self.footer_bar = None

        if requested:
            self.footer_bar = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(DialogTheme.FOOTER_HEIGHT_DP),
                padding=[dp(p) for p in DialogTheme.FOOTER_PADDING],
                spacing=dp(DialogTheme.FOOTER_SPACING_DP),
            )
            with self.footer_bar.canvas.before:
                self._footer_bg_color = Color(*DialogTheme.FOOTER_BG)
                self._footer_bg_rect = Rectangle(pos=self.footer_bar.pos, size=self.footer_bar.size)
            self.footer_bar.bind(pos=self._sync_footer_canvas, size=self._sync_footer_canvas)

            for idx, btn_name in enumerate(requested):
                icon_ref = icons_map.get(btn_name, btn_name)
                resolved_icon = icon_ref if IconPaths.icon_exists(icon_ref) else ""
                btn = button_manager.create_icon_text_button(
                    text=btn_name,
                    icon_name=resolved_icon,
                    on_press=lambda _btn, action=btn_name: self._emit_footer_action(action),
                    name=f"{self.scope_id}_footer_{btn_name}_{idx}",
                    style=FOOTER_STYLE_MAP.get(btn_name, "primary"),
                    height=DialogTheme.FOOTER_BUTTON_HEIGHT_DP,
                    icon_size=20,
                    font_size=Theme.FONT_BODY,
                    scope=self.scope_id,
                )
                self.footer_bar.add_widget(btn)

            self.add_widget(self.footer_bar)

        self.resize_bar = BottomResizeBar(
            on_delta_y=self._on_resize_delta,
            on_finish=self._persist_geometry,
        )
        self.add_widget(self.resize_bar)

        Clock.schedule_once(self._init_geometry, 0)
        if self.parent_container is not None:
            self.parent_container.bind(pos=self._on_parent_change, size=self._on_parent_change)

    def bring_to_front(self):
        parent = self.parent
        if parent is not None and self in parent.children and not self.fullscreen:
            if parent.children[0] is not self:
                parent.remove_widget(self)
                parent.add_widget(self)

    def on_touch_down(self, touch):
        if not self.disabled and self.opacity > 0 and self.collide_point(*touch.pos):
            self.bring_to_front()
        return super().on_touch_down(touch)

    def _sync_canvas(self, *_args):
        r = 0 if self.fullscreen else dp(DialogTheme.CARD_RADIUS)
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [r]
        self._border_line.rounded_rectangle = (self.x, self.y, self.width, self.height, r)

    def _sync_footer_canvas(self, inst, *_args):
        self._footer_bg_rect.pos = inst.pos
        self._footer_bg_rect.size = inst.size

    def _init_geometry(self, *_dt):
        if self.parent_container is None:
            return
        pw = self.parent_container.width
        ph = self.parent_container.height
        px = self.parent_container.x
        py = self.parent_container.y

        if self.fullscreen:
            self.pos = (px, py)
            self.size = (max(1, pw), max(1, ph))
            self._normal_height = self.height
            self._geometry_ready = True
            return

        target_w = max(dp(DialogTheme.MIN_WIDTH_DP), pw * self.WIDTH_RATIO)
        default_h = min(max(ph * 0.55, self.min_height), max(self.min_height, ph * 0.80))
        default_x = px + (pw - target_w) * 0.5
        default_y = py + (ph - default_h) * 0.5

        saved = FormStateStore.load_all().get(self.form_id)
        if saved:
            target_h = max(float(saved.get("height", default_h)), self.min_height)
            target_x = float(saved.get("x", default_x))
            target_y = float(saved.get("y", default_y))
        else:
            target_h = default_h
            target_x = default_x
            target_y = default_y

        self.width = target_w
        self.height = target_h
        self._normal_height = target_h
        self.pos = (target_x, target_y)
        self._clamp_bounds()
        self._geometry_ready = True

    def _on_parent_change(self, instance, _val):
        if not self._geometry_ready or self._is_minimized:
            return
        if self.fullscreen:
            self.pos = (instance.x, instance.y)
            self.size = (max(1, instance.width), max(1, instance.height))
            self._normal_height = self.height
            return

        self.width = max(dp(DialogTheme.MIN_WIDTH_DP), instance.width * self.WIDTH_RATIO)
        if not FormStateStore.load_all().get(self.form_id):
            self.x = instance.x + (instance.width - self.width) * 0.5
            self.y = instance.y + (instance.height - self.height) * 0.5
        self._clamp_bounds()

    def _clamp_bounds(self):
        if self.parent_container is None or self.fullscreen:
            return
        px, py = self.parent_container.x, self.parent_container.y
        pw, ph = self.parent_container.width, self.parent_container.height

        min_x = px - self.width * 0.75
        max_x = px + pw - self.width * 0.25
        self.x = min(max(self.x, min_x), max_x)

        min_y = py
        max_y = py + ph - self.title_bar.height
        self.y = min(max(self.y, min_y), max_y)

    def _on_drag_delta(self, dx, dy):
        if self.fullscreen:
            return
        self.x += dx
        self.y += dy
        self._clamp_bounds()

    def _on_resize_delta(self, dy):
        if self._is_minimized or self.fullscreen:
            return
        new_h = self.height - dy
        if new_h < self.min_height:
            return
        delta_h = new_h - self.height
        self.height = new_h
        self.y -= delta_h
        self._normal_height = self.height
        self._clamp_bounds()

    def _set_minimized_state(self, minimize, by_parent=False):
        if minimize and not self._is_minimized:
            self._normal_height = self.height
            self._minimized_by_parent = by_parent
            self._saved_pos_before_min = (self.x, self.y)
            self._is_minimized = True

            if self.fullscreen and self.parent_container is not None:
                self.body_container.opacity = 0
                self.body_container.disabled = True
                if self.footer_bar is not None:
                    self.footer_bar.opacity = 0
                    self.footer_bar.disabled = True
                self.resize_bar.opacity = 0
                self.resize_bar.disabled = True
                collapsed_h = self.title_bar.height
                self.height = collapsed_h
                self.width = max(1, self.parent_container.width)
                self.pos = (self.parent_container.x, self.parent_container.top - collapsed_h)
            else:
                self.opacity = 0
                self.disabled = True
                self.pos = (-20000.0, -20000.0)

            for child in list(self.child_forms):
                child._set_minimized_state(True, by_parent=True)
            if callable(self.on_minimize_state):
                self.on_minimize_state(self, True)

        elif (not minimize) and self._is_minimized:
            if by_parent and not self._minimized_by_parent:
                return
            self._is_minimized = False
            self._minimized_by_parent = False

            if self.fullscreen and self.parent_container is not None:
                self.body_container.opacity = 1
                self.body_container.disabled = False
                if self.footer_bar is not None:
                    self.footer_bar.opacity = 1
                    self.footer_bar.disabled = False
                self.resize_bar.opacity = 1
                self.resize_bar.disabled = False
                self.pos = (self.parent_container.x, self.parent_container.y)
                self.size = (max(1, self.parent_container.width), max(1, self.parent_container.height))
                self._normal_height = self.height
            else:
                restore_h = max(self._normal_height or dp(260), self.min_height)
                self.height = restore_h
                if self._saved_pos_before_min is not None:
                    self.pos = self._saved_pos_before_min
                self._clamp_bounds()
                self.opacity = 1
                self.disabled = False
                self.bring_to_front()

            for child in list(self.child_forms):
                if child._minimized_by_parent:
                    child._set_minimized_state(False, by_parent=True)
            if callable(self.on_minimize_state):
                self.on_minimize_state(self, False)

    def toggle_minimize(self, from_parent=False):
        self._set_minimized_state(not self._is_minimized, by_parent=from_parent)

    def restore_form(self):
        if self._is_minimized:
            self._set_minimized_state(False, by_parent=False)
        else:
            self.bring_to_front()

    def close_form(self):
        for child in list(self.child_forms):
            child.close_form()
        self.child_forms.clear()

        if self.parent_form is not None and hasattr(self.parent_form, "child_forms"):
            if self in self.parent_form.child_forms:
                self.parent_form.child_forms.remove(self)

        button_manager.clear_scope(self.scope_id)
        if self.parent_container is not None and self in self.parent_container.children:
            self.parent_container.remove_widget(self)
        if callable(self.on_close_state):
            self.on_close_state(self)

    def _emit_footer_action(self, action_name):
        if callable(self.on_footer_action):
            self.on_footer_action(action_name, self)

    def _persist_geometry(self):
        if not self._geometry_ready or self._is_minimized or self.fullscreen:
            return
        FormStateStore.save_form(
            self.form_id,
            self.x,
            self.y,
            self._normal_height or self.height,
        )


def create_form(
    form_id,
    title,
    comment,
    parent_container,
    parent_form=None,
    action_host=None,
    fullscreen=False,
    body_builder=None,
    footer_buttons=None,
    footer_icons=None,
    on_footer_action=None,
    on_minimize_state=None,
    on_close_state=None,
    on_menu=None,
    show_menu_button=False,
    menu_icon="menu",
    min_icon="minimize",
    close_icon="close",
    min_height_dp=None,
):
    """Factory function creating or restoring a FormWindow."""
    for child in list(parent_container.children):
        if isinstance(child, FormWindow) and child.form_id == form_id:
            if parent_form is not None and hasattr(parent_form, "child_forms"):
                if child.parent_form is None:
                    child.parent_form = parent_form
                if child not in parent_form.child_forms:
                    parent_form.child_forms.append(child)
            if action_host is not None:
                child.action_host = action_host
            child.restore_form()
            return child

    form = FormWindow(
        form_id=form_id,
        title=title,
        comment=comment,
        parent_container=parent_container,
        parent_form=parent_form,
        action_host=action_host,
        fullscreen=fullscreen,
        body_builder=body_builder,
        footer_buttons=footer_buttons,
        footer_icons=footer_icons,
        on_footer_action=on_footer_action,
        on_minimize_state=on_minimize_state,
        on_close_state=on_close_state,
        on_menu=on_menu,
        show_menu_button=show_menu_button,
        menu_icon=menu_icon,
        min_icon=min_icon,
        close_icon=close_icon,
        min_height_dp=min_height_dp,
    )
    parent_container.add_widget(form)
    return form
