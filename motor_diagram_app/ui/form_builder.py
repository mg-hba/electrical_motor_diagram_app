from dataclasses import dataclass, field
import json
import os
from typing import Any, Callable, Dict, List, Optional, Union
import uuid

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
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


class FormType:
    MAIN_FORM = "main_form"
    MOTOR_INFO = "motor_info"
    APP_INFO = "app_info"
    COILS_PER_POLE = "coils_per_pole"
    DRAW_STYLE = "draw_style"
    COMMENTS = "comments"
    CONFLICT = "conflict"
    OPEN_SAVE = "open_save"
    EXPORT = "export"
    IMPORT = "import"
    JM_SETUP = "jm_setup"
    LOG_MANAGER = "log_manager"
    DOCS_VIEWER = "docs_viewer"
    CHANGELOG_VIEWER = "changelog_viewer"
    COMING_SOON = "coming_soon"
    PROJECT_WIZARD = "project_wizard"
    STANDALONE_PAGE = "standalone_page"
    TOOLBOX_ZOOM = "toolbox_zoom"
    TOOLBOX_CONNECTION = "toolbox_connection"
    TOOLBOX_EDIT = "toolbox_edit"
    MAIN_MENU = "main_menu"
    PROMPT_INPUT = "prompt_input"
    CONFIRM = "confirm"
    NOTIFICATION = "notification"
    CUSTOM = "custom"


@dataclass
class FormAction:
    text: str
    on_press: Optional[Callable[["FormWindow"], None]] = None
    icon: str = ""
    style: str = "primary"
    close_on_press: bool = True
    name: Optional[str] = None
    width_dp: Optional[float] = None


@dataclass
class FormConfig:
    title: str = ""
    comment: str = ""
    icon: str = ""
    size_preset: str = "default"
    size_hint: Optional[tuple] = None
    size_dp: Optional[tuple] = None
    height_dp: Optional[float] = None
    min_height_dp: Optional[float] = None
    fullscreen: bool = False
    modal: bool = False
    auto_dismiss: bool = False
    show_header: bool = True
    show_close: bool = True
    allow_minimize: bool = True
    start_minimized: bool = False
    show_version: bool = False
    show_menu_button: bool = False
    scrollable_body: bool = False
    body_padding: Optional[tuple] = None
    body_spacing_dp: Optional[float] = None
    header_bg: Optional[tuple] = None
    card_bg: Optional[tuple] = None
    dim_color: Optional[tuple] = None
    header_actions: List[FormAction] = field(default_factory=list)
    footer_actions: List[FormAction] = field(default_factory=list)
    footer_buttons: Optional[List[str]] = None
    footer_icons: Optional[Dict[str, str]] = None
    payload: Dict[str, Any] = field(default_factory=dict)
    on_confirm: Optional[Callable[..., None]] = None
    on_cancel: Optional[Callable[..., None]] = None
    on_dismiss: Optional[Callable[..., None]] = None
    on_menu: Optional[Callable[..., None]] = None
    on_footer_action: Optional[Callable[[str, "FormWindow"], None]] = None
    duration: float = 0.0
    allow_duplicate: bool = True
    form_id: Optional[str] = None
    state_key: Optional[str] = None
    body_builder: Optional[Callable[[BoxLayout, "FormWindow"], Any]] = None
    content_builder: Optional[Callable[["FormWindow"], Any]] = None


def _safe_version_suffix():
    try:
        from version import get_version_suffix
        return get_version_suffix()
    except Exception:
        return ""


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
    def save_form(form_id, x, y, height, width=None):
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
        payload = {
            "x": float(x),
            "y": float(y),
            "height": float(height),
        }
        if width is not None:
            payload["width"] = float(width)
        FormStateStore.save_dict(form_id, payload)


class ModalBackdrop(Widget):
    """Touch-blocking overlay backdrop rendered right beneath modal/auto-dismiss forms."""

    def __init__(self, form_window, dim_color=None, auto_dismiss=False, **kwargs):
        super().__init__(size_hint=(1, 1), **kwargs)
        self.form_window = form_window
        self.auto_dismiss = bool(auto_dismiss)
        rgba = dim_color if dim_color is not None else DialogTheme.OVERLAY_DIM

        with self.canvas.before:
            self._color = Color(*rgba)
            self._rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_args):
        self._rect.pos = self.pos
        self._rect.size = self.size

    def on_touch_down(self, touch):
        if self.disabled or self.opacity <= 0:
            return False
        fw = self.form_window
        if fw is not None and not fw.disabled and fw.opacity > 0 and fw.collide_point(*touch.pos):
            return False
        if self.collide_point(*touch.pos):
            if self.auto_dismiss and fw is not None:
                fw.cancel_and_dismiss()
            return True
        return False

    def on_touch_move(self, touch):
        if self.disabled or self.opacity <= 0:
            return False
        fw = self.form_window
        if fw is not None and not fw.disabled and fw.opacity > 0 and fw.collide_point(*touch.pos):
            return False
        return self.collide_point(*touch.pos)

    def on_touch_up(self, touch):
        if self.disabled or self.opacity <= 0:
            return False
        fw = self.form_window
        if fw is not None and not fw.disabled and fw.opacity > 0 and fw.collide_point(*touch.pos):
            return False
        return self.collide_point(*touch.pos)


class BottomResizeBar(Widget):
    """Bottom resize bar supporting center height resize and corner width+height resize."""

    def __init__(self, on_delta_y, on_finish, on_delta_size=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(DialogTheme.RESIZE_BAR_HEIGHT_DP)
        self._resizing = False
        self._resize_mode = "height"
        self._last_pos = (0.0, 0.0)
        self._on_delta_y = on_delta_y
        self._on_delta_size = on_delta_size
        self._on_finish = on_finish

        r = dp(DialogTheme.CARD_RADIUS)
        with self.canvas.before:
            self._bg_color = Color(*DialogTheme.FOOTER_BG)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[0, 0, r, r])
            self._grip_color = Color(*DialogTheme.RESIZE_HANDLE_COLOR)
            self._grip_line = Line(points=[0, 0, 0, 0], width=dp(2.2))
            self._left_corner = Line(points=[0, 0, 0, 0], width=dp(1.6))
            self._right_corner = Line(points=[0, 0, 0, 0], width=dp(1.6))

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

        inset = dp(6)
        arm = dp(7)
        self._left_corner.points = [
            self.x + inset, self.y + inset + arm,
            self.x + inset, self.y + inset,
            self.x + inset + arm, self.y + inset,
        ]
        self._right_corner.points = [
            self.right - inset - arm, self.y + inset,
            self.right - inset, self.y + inset,
            self.right - inset, self.y + inset + arm,
        ]

    def on_touch_down(self, touch):
        if self._hit_test(touch.pos):
            touch.grab(self)
            self._resizing = True
            self._last_pos = touch.pos
            corner_w = min(dp(28), self.width * 0.22)
            if touch.x >= self.right - corner_w:
                self._resize_mode = "bottom_right"
            elif touch.x <= self.x + corner_w:
                self._resize_mode = "bottom_left"
            else:
                self._resize_mode = "height"
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self and self._resizing:
            dx = touch.x - self._last_pos[0]
            dy = touch.y - self._last_pos[1]
            self._last_pos = touch.pos
            if self._on_delta_size is not None:
                if self._resize_mode == "bottom_right":
                    self._on_delta_size(dx, -dy, "bottom_right")
                elif self._resize_mode == "bottom_left":
                    self._on_delta_size(-dx, -dy, "bottom_left")
                else:
                    self._on_delta_size(0.0, -dy, "height")
            elif self._on_delta_y:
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
        allow_minimize=True,
        show_close=True,
        menu_icon="menu",
        min_icon="minimize",
        close_icon="close",
        header_icon="",
        header_bg=None,
        header_actions=None,
        on_invoke_action=None,
        **kwargs,
    ):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(DialogTheme.HEADER_HEIGHT_DP),
            padding=[dp(p) for p in DialogTheme.HEADER_PADDING],
            spacing=dp(DialogTheme.HEADER_SPACING_DP),
            **kwargs,
        )
        self._dragging = False
        self._last_pos = (0.0, 0.0)
        self._on_drag_delta = on_drag_delta
        self._on_drag_finish = on_drag_finish

        r = dp(DialogTheme.CARD_RADIUS)
        bg = header_bg if header_bg is not None else DialogTheme.HEADER_BG
        with self.canvas.before:
            self._bg_color = Color(*bg)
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
        elif header_icon:
            icon_path = IconPaths.get_icon_path(header_icon)
            if icon_path:
                img = Image(
                    source=icon_path,
                    size_hint=(None, None),
                    size=(dp(DialogTheme.HEADER_ICON_SIZE_DP), dp(DialogTheme.HEADER_ICON_SIZE_DP)),
                    pos_hint={"center_y": 0.5},
                    allow_stretch=True,
                    keep_ratio=True,
                )
                self.add_widget(img)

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
            text=comment_text or "",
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

        for idx, act in enumerate(header_actions or []):
            hbtn = button_manager.create_icon_button(
                icon_name=act.icon or "settings",
                text=act.text,
                style=act.style or DialogTheme.ACTION_BUTTON_TYPE,
                size=(btn_w, btn_h),
                on_press=lambda _btn, a=act: on_invoke_action(a) if on_invoke_action else None,
                name=act.name or f"{scope_id}_hdr_{idx}",
                scope=scope_id,
            )
            hbtn.pos_hint = {"center_y": 0.5}
            self.add_widget(hbtn)

        if allow_minimize:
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
            self.add_widget(min_btn)

        if show_close:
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
    """Unified Form window supporting z-order, minimize/dock, drag, resize, modal backdrop, and rich dialog APIs."""

    ALLOWED_FOOTER_BUTTONS = ("back", "next", "cancel", "apply", "save")
    WIDTH_RATIO = 0.90

    def __init__(
        self,
        form_id,
        title,
        comment="",
        parent_container=None,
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
        config: Optional[FormConfig] = None,
        form_type: str = FormType.CUSTOM,
        **kwargs,
    ):
        super().__init__(orientation="vertical", size_hint=(None, None), spacing=0, padding=0, **kwargs)
        self.form_id = form_id
        self.dialog_id = form_id
        self.form_type = form_type
        self.dialog_type = form_type
        self.config = config or FormConfig(title=title, comment=comment)
        if not self.config.title:
            self.config.title = title
        if not self.config.comment:
            self.config.comment = comment

        self.title = self.config.title
        self.comment = self.config.comment
        self.state_key = self.config.state_key or form_id
        self.scope_id = f"form:{form_id}"
        self.parent_container = parent_container
        self.parent_form = parent_form
        self.action_host = action_host
        self.child_forms = []
        self._locked_by_children = set()
        self.fullscreen = bool(fullscreen or self.config.fullscreen)
        self.on_footer_action = on_footer_action or self.config.on_footer_action
        self.on_minimize_state = on_minimize_state
        self.on_close_state = on_close_state
        self.min_width = dp(DialogTheme.MIN_WIDTH_DP)
        self.min_height = dp(
            min_height_dp
            if min_height_dp is not None
            else (self.config.min_height_dp if self.config.min_height_dp is not None else DialogTheme.MIN_HEIGHT_DP)
        )

        self._is_minimized = False
        self._minimized_by_parent = False
        self._normal_width = None
        self._normal_height = None
        self._saved_pos_before_min = None
        self._geometry_ready = False
        self._backdrop = None
        self._closed = False

        if self.parent_form is not None and hasattr(self.parent_form, "child_forms"):
            if self not in self.parent_form.child_forms:
                self.parent_form.child_forms.append(self)

        card_bg = self.config.card_bg or DialogTheme.BODY_BG
        r = 0 if self.fullscreen else dp(DialogTheme.CARD_RADIUS)
        with self.canvas.before:
            self._bg_color = Color(*card_bg)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
        with self.canvas.after:
            self._border_color = Color(*DialogTheme.CARD_BORDER_COLOR)
            self._border_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, r),
                width=DialogTheme.CARD_BORDER_WIDTH,
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        display_title = self._format_title(self.title)
        if self.config.show_header:
            self.title_bar = FormTitleBar(
                title_text=display_title,
                comment_text=self.comment,
                scope_id=self.scope_id,
                on_drag_delta=self._on_drag_delta,
                on_drag_finish=self._persist_geometry,
                on_minimize=lambda: self.toggle_minimize(from_parent=False),
                on_close=self.cancel_and_dismiss,
                on_menu=on_menu or self.config.on_menu,
                show_menu_button=bool(show_menu_button or self.config.show_menu_button),
                allow_minimize=bool(self.config.allow_minimize and not self.config.modal),
                show_close=bool(self.config.show_close),
                menu_icon=menu_icon,
                min_icon=min_icon,
                close_icon=close_icon,
                header_icon=self.config.icon,
                header_bg=self.config.header_bg,
                header_actions=self.config.header_actions,
                on_invoke_action=self._invoke_action,
            )
            self.add_widget(self.title_bar)
        else:
            self.title_bar = None

        body_pad = (
            [0, 0, 0, 0]
            if self.fullscreen
            else [dp(p) for p in (self.config.body_padding or DialogTheme.BODY_PADDING)]
        )
        body_sp = (
            0
            if self.fullscreen
            else dp(
                self.config.body_spacing_dp
                if self.config.body_spacing_dp is not None
                else DialogTheme.BODY_SPACING_DP
            )
        )

        if self.config.scrollable_body and not self.fullscreen:
            scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, do_scroll_y=True)
            self.body_container = BoxLayout(
                orientation="vertical",
                padding=body_pad,
                spacing=body_sp,
                size_hint_y=None,
            )
            self.body_container.bind(minimum_height=self.body_container.setter("height"))
            scroll.add_widget(self.body_container)
            self.body_scroll = scroll
            self.add_widget(scroll)
        else:
            self.body_scroll = None
            self.body_container = BoxLayout(
                orientation="vertical",
                padding=body_pad,
                spacing=body_sp,
                size_hint=(1, 1),
            )
            self.add_widget(self.body_container)

        self.footer_slot = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=0,
            spacing=0,
            padding=0,
        )
        self.footer_bar = None
        self.add_widget(self.footer_slot)

        if callable(body_builder):
            body_builder(self.body_container, self)
        elif callable(self.config.body_builder):
            self.config.body_builder(self.body_container, self)

        if self.config.footer_actions:
            self.set_footer_actions(self.config.footer_actions)
        elif footer_buttons:
            self._build_string_footer_buttons(footer_buttons, footer_icons)

        if not self.fullscreen:
            self.resize_bar = BottomResizeBar(
                on_delta_y=self._on_resize_delta,
                on_delta_size=self._on_resize_size_delta,
                on_finish=self._persist_geometry,
            )
            self.add_widget(self.resize_bar)
        else:
            self.resize_bar = None

        Clock.schedule_once(self._init_geometry, 0)
        if self.parent_container is not None:
            self.parent_container.bind(pos=self._on_parent_change, size=self._on_parent_change)

    def _format_title(self, text):
        suffix = _safe_version_suffix() if self.config.show_version else ""
        return f"{text}{suffix}"

    def _build_string_footer_buttons(self, footer_buttons, footer_icons=None):
        requested = [b.lower() for b in footer_buttons if b.lower() in self.ALLOWED_FOOTER_BUTTONS]
        icons_map = {str(k).lower(): v for k, v in (footer_icons or {}).items()}
        actions = []
        for btn_name in requested:
            icon_ref = icons_map.get(btn_name, btn_name)
            resolved_icon = icon_ref if IconPaths.icon_exists(icon_ref) else ""
            actions.append(
                FormAction(
                    text=btn_name,
                    icon=resolved_icon,
                    style=FOOTER_STYLE_MAP.get(btn_name, "primary"),
                    close_on_press=False,
                    on_press=lambda _fw, act=btn_name: self._emit_footer_action(act),
                )
            )
        if actions:
            self.set_footer_actions(actions)

    def set_title(self, text: str):
        self.title = text or ""
        self.config.title = self.title
        if self.title_bar is not None and self.title_bar.title_label is not None:
            self.title_bar.title_label.text = self._format_title(self.title)

    def set_comment(self, text: str):
        self.comment = text or ""
        self.config.comment = self.comment
        if self.title_bar is not None and self.title_bar.comment_label is not None:
            self.title_bar.comment_label.text = self.comment

    def set_body_widget(self, widget):
        self.body_container.clear_widgets()
        self.body_container.add_widget(widget)

    def add_section_title(self, title: str):
        lbl = Label(
            text=title,
            font_size=DialogTheme.SECTION_TITLE_FONT,
            bold=True,
            color=DialogTheme.SECTION_TITLE_COLOR,
            size_hint_y=None,
            height=dp(DialogTheme.SECTION_TITLE_HEIGHT_DP),
            halign="left",
            valign="middle",
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.body_container.add_widget(lbl)
        return lbl

    def set_footer_actions(self, actions: List[FormAction]):
        button_manager.clear_scope(f"{self.scope_id}:footer")
        self.footer_slot.clear_widgets()
        self.footer_bar = None
        if not actions:
            self.footer_slot.height = 0
            return

        r = 0 if self.fullscreen else dp(DialogTheme.CARD_RADIUS)
        footer = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(DialogTheme.FOOTER_HEIGHT_DP),
            padding=[dp(p) for p in DialogTheme.FOOTER_PADDING],
            spacing=dp(DialogTheme.FOOTER_SPACING_DP),
        )
        with footer.canvas.before:
            self._footer_bg_color = Color(*DialogTheme.FOOTER_BG)
            self._footer_bg_rect = RoundedRectangle(pos=footer.pos, size=footer.size, radius=[0, 0, r, r])
            self._footer_div_color = Color(*DialogTheme.FOOTER_DIVIDER_COLOR)
            self._footer_div_rect = Rectangle(pos=(footer.x, footer.top - dp(1)), size=(footer.width, dp(1)))
        footer.bind(pos=self._sync_footer_canvas, size=self._sync_footer_canvas)

        for idx, act in enumerate(actions):
            btn = button_manager.create_icon_text_button(
                text=act.text,
                icon_name=act.icon,
                style=act.style,
                height=DialogTheme.FOOTER_BUTTON_HEIGHT_DP,
                width=act.width_dp,
                icon_size=20,
                font_size=Theme.FONT_BODY,
                on_press=lambda _btn, a=act: self._invoke_action(a),
                name=act.name or f"{self.scope_id}_ftr_{idx}",
                scope=f"{self.scope_id}:footer",
            )
            footer.add_widget(btn)

        self.footer_bar = footer
        self.footer_slot.height = dp(DialogTheme.FOOTER_HEIGHT_DP)
        self.footer_slot.add_widget(footer)

    def _invoke_action(self, action: FormAction):
        if callable(action.on_press):
            action.on_press(self)
        if action.close_on_press and not self._closed:
            self.close_form()

    def attach_backdrop(self, backdrop: ModalBackdrop):
        self._backdrop = backdrop

    def bring_to_front(self):
        parent = self.parent
        if parent is None or self.fullscreen:
            return
        if self._backdrop is not None and self._backdrop.parent is parent:
            parent.remove_widget(self._backdrop)
            parent.add_widget(self._backdrop)
        if self in parent.children:
            if parent.children[0] is not self:
                parent.remove_widget(self)
                parent.add_widget(self)

    def on_touch_down(self, touch):
        if not self.disabled and self.opacity > 0 and self.collide_point(*touch.pos):
            self.bring_to_front()
            return super().on_touch_down(touch)
        return False

    def _sync_canvas(self, *_args):
        r = 0 if self.fullscreen else dp(DialogTheme.CARD_RADIUS)
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [r]
        self._border_line.rounded_rectangle = (self.x, self.y, self.width, self.height, r)

    def _sync_footer_canvas(self, inst, *_args):
        r = 0 if self.fullscreen else dp(DialogTheme.CARD_RADIUS)
        self._footer_bg_rect.pos = inst.pos
        self._footer_bg_rect.size = inst.size
        self._footer_bg_rect.radius = [0, 0, r, r]
        self._footer_div_rect.pos = (inst.x, inst.top - dp(1))
        self._footer_div_rect.size = (inst.width, dp(1))

    def _resolve_target_size(self, pw, ph):
        cfg = self.config
        if cfg.size_dp is not None:
            return max(dp(DialogTheme.MIN_WIDTH_DP), dp(cfg.size_dp[0])), max(self.min_height, dp(cfg.size_dp[1]))

        if cfg.size_hint is not None:
            w_ratio = cfg.size_hint[0] if cfg.size_hint[0] is not None else self.WIDTH_RATIO
            h_ratio = cfg.size_hint[1]
        else:
            w_ratio, h_ratio = DialogTheme.get_size(cfg.size_preset)

        target_w = max(dp(DialogTheme.MIN_WIDTH_DP), pw * w_ratio)
        if cfg.height_dp is not None:
            target_h = dp(cfg.height_dp)
        elif h_ratio is not None:
            target_h = ph * h_ratio
        else:
            target_h = min(max(ph * 0.55, self.min_height), max(self.min_height, ph * 0.80))

        target_h = max(self.min_height, min(ph * 0.96, target_h))
        return target_w, target_h

    def _init_geometry(self, *_dt):
        if self.parent_container is None:
            return
        pw = float(self.parent_container.width)
        ph = float(self.parent_container.height)
        if pw <= 20.0 or ph <= 20.0:
            Clock.schedule_once(self._init_geometry, 0.05)
            return
        px = float(self.parent_container.x)
        py = float(self.parent_container.y)

        if self.fullscreen:
            self.pos = (px, py)
            self.size = (pw, ph)
            self._normal_width = self.width
            self._normal_height = self.height
            self._geometry_ready = True
            return

        target_w, default_h = self._resolve_target_size(pw, ph)
        default_x = px + (pw - target_w) * 0.5
        default_y = py + (ph - default_h) * 0.5

        saved = None
        if self.form_type != FormType.MAIN_FORM:
            saved = FormStateStore.load_all().get(self.state_key)

        if isinstance(saved, dict) and saved:
            target_w = min(pw, max(self.min_width, float(saved.get("width", target_w))))
            target_h = min(ph * 0.96, max(self.min_height, float(saved.get("height", default_h))))
            target_x = float(saved.get("x", default_x))
            target_y = float(saved.get("y", default_y))
        else:
            target_h = default_h
            target_x = default_x
            target_y = default_y

        self.width = target_w
        self.height = target_h
        self._normal_width = target_w
        self._normal_height = target_h
        was_minimized = self._is_minimized
        self.pos = (target_x, target_y)
        self._clamp_bounds()
        self._saved_pos_before_min = (self.x, self.y)
        self._geometry_ready = True

        if not (isinstance(saved, dict) and "width" in saved and "height" in saved and "x" in saved and "y" in saved):
            self._persist_geometry()

        if was_minimized or (self.config.start_minimized and self.config.allow_minimize and not self.config.modal):
            self._is_minimized = False
            self._set_minimized_state(True, by_parent=False)

    def switch_state_profile(
        self,
        state_key: str,
        size_preset: Optional[str] = None,
        size_hint: Optional[tuple] = None,
        size_dp: Optional[tuple] = None,
        height_dp: Optional[float] = None,
        min_height_dp: Optional[float] = None,
    ):
        """Switch this FormWindow to an independent JSON state_key and size profile."""
        if not state_key:
            return

        if (
            self._geometry_ready
            and not self._is_minimized
            and not self.fullscreen
            and self.form_type != FormType.MAIN_FORM
            and self.state_key != state_key
        ):
            self._persist_geometry()

        self.state_key = state_key
        if size_preset is not None:
            self.config.size_preset = size_preset
        self.config.size_hint = size_hint
        self.config.size_dp = size_dp
        self.config.height_dp = height_dp
        self.config.min_height_dp = min_height_dp
        self.min_height = dp(
            min_height_dp if min_height_dp is not None else DialogTheme.MIN_HEIGHT_DP
        )

        if not self._geometry_ready or self.fullscreen or self.parent_container is None:
            return

        pw = float(self.parent_container.width)
        ph = float(self.parent_container.height)
        if pw <= 20.0 or ph <= 20.0:
            return
        px = float(self.parent_container.x)
        py = float(self.parent_container.y)

        target_w, default_h = self._resolve_target_size(pw, ph)
        default_x = px + (pw - target_w) * 0.5
        default_y = py + (ph - default_h) * 0.5

        saved = (
            FormStateStore.load_all().get(self.state_key)
            if self.form_type != FormType.MAIN_FORM
            else None
        )

        if isinstance(saved, dict) and saved:
            target_w = min(pw, max(self.min_width, float(saved.get("width", target_w))))
            target_h = min(ph * 0.96, max(self.min_height, float(saved.get("height", default_h))))
            target_x = float(saved.get("x", default_x))
            target_y = float(saved.get("y", default_y))
        else:
            target_h = default_h
            target_x = default_x
            target_y = default_y

        self.width = target_w
        self.height = target_h
        self._normal_width = target_w
        self._normal_height = target_h
        self.pos = (target_x, target_y)
        self._clamp_bounds()

        if not (isinstance(saved, dict) and "width" in saved and "height" in saved and "x" in saved and "y" in saved):
            self._persist_geometry()

    def _on_parent_change(self, instance, _val):
        if not self._geometry_ready or self._is_minimized:
            return
        if self.fullscreen:
            self.pos = (instance.x, instance.y)
            self.size = (max(1, instance.width), max(1, instance.height))
            self._normal_width = self.width
            self._normal_height = self.height
            return

        pw = float(instance.width)
        ph = float(instance.height)
        if pw <= 20.0 or ph <= 20.0:
            return
        saved = FormStateStore.load_all().get(self.state_key) if self.form_type != FormType.MAIN_FORM else None
        if isinstance(saved, dict) and "width" in saved:
            self.width = min(pw, max(self.min_width, self._normal_width or self.width))
        else:
            target_w, _ = self._resolve_target_size(pw, ph)
            self.width = target_w
            self._normal_width = target_w
        if not saved:
            self.x = instance.x + (pw - self.width) * 0.5
            self.y = instance.y + (ph - self.height) * 0.5
        self._clamp_bounds()

    def _clamp_bounds(self):
        if self.parent_container is None or self.fullscreen:
            return
        px, py = self.parent_container.x, self.parent_container.y
        pw, ph = self.parent_container.width, self.parent_container.height

        min_x = px - self.width * 0.75
        max_x = px + pw - self.width * 0.25
        self.x = min(max(self.x, min_x), max_x)

        hdr_h = self.title_bar.height if self.title_bar is not None else dp(32)
        min_y = py
        max_y = py + ph - hdr_h
        self.y = min(max(self.y, min_y), max_y)

    def _on_drag_delta(self, dx, dy):
        if self.fullscreen:
            return
        self.x += dx
        self.y += dy
        self._clamp_bounds()

    def _on_resize_delta(self, dy):
        self._on_resize_size_delta(0.0, -dy, "height")

    def _on_resize_size_delta(self, dw, dh, mode="height"):
        if self._is_minimized or self.fullscreen:
            return
        pw = float(self.parent_container.width) if self.parent_container is not None else self.width
        ph = float(self.parent_container.height) if self.parent_container is not None else self.height

        if dw != 0.0:
            max_w = max(self.min_width, pw)
            new_w = min(max(self.width + dw, self.min_width), max_w)
            actual_dw = new_w - self.width
            self.width = new_w
            if mode == "bottom_left":
                self.x -= actual_dw
            self._normal_width = self.width

        if dh != 0.0:
            max_h = max(self.min_height, ph * 0.96)
            new_h = min(max(self.height + dh, self.min_height), max_h)
            actual_dh = new_h - self.height
            self.height = new_h
            self.y -= actual_dh
            self._normal_height = self.height

        self._clamp_bounds()

    def _set_minimized_state(self, minimize, by_parent=False):
        if minimize and not self._is_minimized:
            self._persist_geometry()
            self._normal_width = self.width
            self._normal_height = self.height
            self._minimized_by_parent = by_parent
            self._saved_pos_before_min = (self.x, self.y)
            self._is_minimized = True

            if self._backdrop is not None:
                self._backdrop.opacity = 0
                self._backdrop.disabled = True

            if self.fullscreen and self.parent_container is not None:
                self.body_container.opacity = 0
                self.body_container.disabled = True
                if self.footer_slot is not None:
                    self.footer_slot.opacity = 0
                    self.footer_slot.disabled = True
                if self.resize_bar is not None:
                    self.resize_bar.opacity = 0
                    self.resize_bar.disabled = True
                collapsed_h = self.title_bar.height if self.title_bar else dp(44)
                self.height = collapsed_h
                self.width = max(1, self.parent_container.width)
                self.pos = (self.parent_container.x, self.parent_container.top - collapsed_h)
            else:
                self.opacity = 0
                self.disabled = True
                self.pos = (-20000.0, -20000.0)

            for child in list(self.child_forms):
                if child.form_id in self._locked_by_children:
                    continue
                child._set_minimized_state(True, by_parent=True)
            if callable(self.on_minimize_state):
                self.on_minimize_state(self, True)

        elif (not minimize) and self._is_minimized:
            if by_parent and not self._minimized_by_parent:
                return
            self._is_minimized = False
            self._minimized_by_parent = False

            if self._backdrop is not None:
                self._backdrop.opacity = 1
                self._backdrop.disabled = False

            if self.fullscreen and self.parent_container is not None:
                self.body_container.opacity = 1
                self.body_container.disabled = False
                if self.footer_slot is not None:
                    self.footer_slot.opacity = 1
                    self.footer_slot.disabled = False
                if self.resize_bar is not None:
                    self.resize_bar.opacity = 1
                    self.resize_bar.disabled = False
                self.pos = (self.parent_container.x, self.parent_container.y)
                self.size = (max(1, self.parent_container.width), max(1, self.parent_container.height))
                self._normal_height = self.height
            else:
                restore_w = max(self._normal_width or self.width, self.min_width)
                restore_h = max(self._normal_height or dp(260), self.min_height)
                self.width = restore_w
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

    def lock_for_child(self, child_form):
        if self.fullscreen or self._closed or child_form is None:
            return
        cid = getattr(child_form, "form_id", None)
        if not cid:
            return
        self._locked_by_children.add(cid)
        if not self._is_minimized:
            self._set_minimized_state(True, by_parent=False)
        else:
            self.disabled = True
        a_host = self.action_host or form_manager.action_host
        if a_host is not None and hasattr(a_host, "set_dock_button_enabled"):
            a_host.set_dock_button_enabled(self.form_id, False)
        if not getattr(child_form, "_is_minimized", False) and hasattr(child_form, "bring_to_front"):
            child_form.bring_to_front()

    def unlock_for_child(self, child_form):
        cid = getattr(child_form, "form_id", None)
        if cid:
            self._locked_by_children.discard(cid)
        if self._closed or self._locked_by_children:
            return
        a_host = self.action_host or form_manager.action_host
        if a_host is not None and hasattr(a_host, "set_dock_button_enabled"):
            a_host.set_dock_button_enabled(self.form_id, True)
        if self._is_minimized:
            self._set_minimized_state(False, by_parent=False)
        else:
            self.disabled = False
            self.bring_to_front()

    def toggle_minimize(self, from_parent=False):
        if self._locked_by_children:
            return
        if self.config.modal or not self.config.allow_minimize:
            return
        self._set_minimized_state(not self._is_minimized, by_parent=from_parent)

    def restore_form(self):
        if self._locked_by_children:
            return
        if self._is_minimized:
            self._set_minimized_state(False, by_parent=False)
        else:
            self.bring_to_front()

    def cancel_and_dismiss(self):
        if callable(self.config.on_cancel):
            self.config.on_cancel()
        self.close_form()

    def dismiss(self):
        self.close_form()

    def close_form(self):
        if self._closed:
            return
        self._persist_geometry()
        self._closed = True

        for child in list(self.child_forms):
            child.close_form()
        self.child_forms.clear()

        p_form = self.parent_form
        if p_form is not None and hasattr(p_form, "child_forms"):
            if self in p_form.child_forms:
                p_form.child_forms.remove(self)

        button_manager.clear_scope(self.scope_id)
        button_manager.clear_scope(f"{self.scope_id}:footer")
        button_manager.clear_scope(f"{self.scope_id}:list")

        if self._backdrop is not None:
            if self._backdrop.parent is not None:
                self._backdrop.parent.remove_widget(self._backdrop)
            self._backdrop = None

        if self.parent_container is not None and self in self.parent_container.children:
            self.parent_container.remove_widget(self)

        if callable(self.config.on_dismiss):
            self.config.on_dismiss()
        if callable(self.on_close_state):
            self.on_close_state(self)

        if p_form is not None and hasattr(p_form, "unlock_for_child"):
            p_form.unlock_for_child(self)

    def _emit_footer_action(self, action_name):
        if callable(self.on_footer_action):
            self.on_footer_action(action_name, self)

    def _persist_geometry(self):
        if not self._geometry_ready or self._is_minimized or self.fullscreen:
            return
        if self.form_type == FormType.MAIN_FORM:
            return
        FormStateStore.save_form(
            self.state_key,
            self.x,
            self.y,
            self._normal_height or self.height,
            width=self._normal_width or self.width,
        )


def create_form(
    form_id,
    title="",
    comment="",
    parent_container=None,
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
    config: Optional[FormConfig] = None,
    form_type: str = FormType.CUSTOM,
):
    """Factory function creating or restoring a FormWindow."""
    if parent_container is None:
        parent_container = form_manager.workspace
    if parent_container is None:
        app = App.get_running_app()
        parent_container = getattr(app, "root", None)
    if parent_container is None:
        return None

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

    cfg = config or FormConfig(
        title=title,
        comment=comment,
        fullscreen=fullscreen,
        show_menu_button=show_menu_button,
        min_height_dp=min_height_dp,
    )
    if title and not cfg.title:
        cfg.title = title
    if comment and not cfg.comment:
        cfg.comment = comment

    form = FormWindow(
        form_id=form_id,
        title=cfg.title or title,
        comment=cfg.comment or comment,
        parent_container=parent_container,
        parent_form=parent_form,
        action_host=action_host,
        fullscreen=fullscreen or cfg.fullscreen,
        body_builder=body_builder or cfg.body_builder,
        footer_buttons=footer_buttons or cfg.footer_buttons,
        footer_icons=footer_icons or cfg.footer_icons,
        on_footer_action=on_footer_action or cfg.on_footer_action,
        on_minimize_state=on_minimize_state,
        on_close_state=on_close_state,
        on_menu=on_menu or cfg.on_menu,
        show_menu_button=show_menu_button or cfg.show_menu_button,
        menu_icon=menu_icon,
        min_icon=min_icon,
        close_icon=close_icon,
        min_height_dp=min_height_dp if min_height_dp is not None else cfg.min_height_dp,
        config=cfg,
        form_type=form_type,
    )

    if (cfg.modal or cfg.auto_dismiss) and not form.fullscreen:
        backdrop = ModalBackdrop(
            form_window=form,
            dim_color=cfg.dim_color if cfg.dim_color is not None else DialogTheme.OVERLAY_DIM,
            auto_dismiss=cfg.auto_dismiss,
        )
        form.attach_backdrop(backdrop)
        parent_container.add_widget(backdrop)

    parent_container.add_widget(form)
    return form


class FormManager:
    """Central manager binding MainWorkspace / ActionBar and building every form/dialog via FormWindow."""

    def __init__(self):
        self.workspace = None
        self.main_form = None
        self.action_host = None
        self._builders: Dict[str, Callable] = {}
        self._forms_by_id: Dict[str, FormWindow] = {}
        self._stack: List[FormWindow] = []
        self._timers: Dict[str, object] = {}
        self._builtins_registered = False

    def bind_workspace(self, workspace, main_form=None, action_host=None):
        self.workspace = workspace
        if main_form is not None:
            self.main_form = main_form
        if action_host is not None:
            self.action_host = action_host

    def register(self, form_type: str, builder_fn: Callable):
        self._builders[form_type] = builder_fn

    def _ensure_registered(self):
        if self._builtins_registered:
            return
        self._builtins_registered = True
        self.register(FormType.NOTIFICATION, _build_notification_form)
        self.register(FormType.CONFIRM, _build_confirm_form)
        self.register(FormType.PROMPT_INPUT, _build_prompt_form)

    def _lazy_load_builder(self, form_type: str):
        mapping = {
            FormType.MOTOR_INFO: ("forms.motor_info_form", "build_motor_info_form"),
            FormType.APP_INFO: ("forms.app_info_form", "build_app_info_form"),
            FormType.COILS_PER_POLE: ("forms.coils_per_pole_form", "build_coils_per_pole_form"),
            FormType.DRAW_STYLE: ("forms.draw_style_form", "build_draw_style_form"),
            FormType.COMMENTS: ("forms.comments_form", "build_comments_form"),
            FormType.COMING_SOON: ("forms.coming_soon_form", "build_coming_soon_form"),
            FormType.CHANGELOG_VIEWER: ("forms.changelog_viewer_form", "build_changelog_viewer_form"),
            FormType.DOCS_VIEWER: ("forms.docs_viewer_form", "build_docs_viewer_form"),
            FormType.IMPORT: ("forms.import_form", "build_import_form"),
            FormType.JM_SETUP: ("forms.jm_setup_form", "build_jm_setup_form"),
            FormType.LOG_MANAGER: ("forms.log_manager_form", "build_log_manager_form"),
            FormType.OPEN_SAVE: ("forms.open_save_form", "build_open_save_form"),
            FormType.EXPORT: ("forms.export_form", "build_export_form"),
            FormType.CONFLICT: ("forms.conflict_form", "build_conflict_form"),
            FormType.MAIN_MENU: ("forms.main_menu_form", "build_main_menu_form"),
            FormType.PROJECT_WIZARD: ("forms.project_wizard_form", "build_wizard_form"),
            FormType.STANDALONE_PAGE: ("forms.project_wizard_form", "build_standalone_form"),
            FormType.TOOLBOX_ZOOM: ("forms.toolbox_form", "build_zoom_toolbox_form"),
            FormType.TOOLBOX_CONNECTION: ("forms.toolbox_form", "build_connection_toolbox_form"),
            FormType.TOOLBOX_EDIT: ("forms.toolbox_form", "build_edit_toolbox_form"),
        }
        target = mapping.get(form_type)
        if not target:
            return None
        mod_name, fn_name = target
        try:
            mod = __import__(mod_name, fromlist=[fn_name])
            builder = getattr(mod, fn_name, None)
            if builder:
                self.register(form_type, builder)
            return builder
        except Exception as exc:
            print(f"[FormManager] Lazy load failed for {form_type}: {exc}")
            return None

    def open_form(
        self,
        form_type: str,
        config: Optional[Union[FormConfig, dict]] = None,
        parent_container=None,
        parent_form=None,
        action_host=None,
        **kwargs,
    ) -> Optional[FormWindow]:
        self._ensure_registered()

        if isinstance(config, FormConfig):
            cfg = config
        elif isinstance(config, dict):
            cfg = FormConfig(**config)
        else:
            cfg = FormConfig()

        if kwargs:
            cfg.payload = {**cfg.payload, **kwargs}

        state_key = cfg.state_key or cfg.form_id or form_type
        cfg.state_key = state_key

        if not cfg.allow_duplicate:
            for existing in list(self._stack):
                if existing._closed:
                    continue
                if existing.state_key == state_key or (
                    form_type == FormType.PROJECT_WIZARD and existing.form_type == FormType.PROJECT_WIZARD
                ):
                    existing.restore_form()
                    return existing

        if form_type == FormType.NOTIFICATION:
            _prepare_notification_config(cfg)
        elif form_type == FormType.CONFIRM:
            _prepare_confirm_config(cfg)
        elif form_type == FormType.PROMPT_INPUT:
            _prepare_prompt_config(cfg)

        container = parent_container or self.workspace
        if container is None:
            app = App.get_running_app()
            container = getattr(app, "root", None)
        if container is None:
            return None

        child_capable_types = {
            FormType.COILS_PER_POLE,
            FormType.DOCS_VIEWER,
            FormType.CHANGELOG_VIEWER,
            FormType.OPEN_SAVE,
            FormType.COMING_SOON,
            FormType.COMMENTS,
        }
        non_locking_types = {
            FormType.NOTIFICATION,
            FormType.MAIN_FORM,
            FormType.MAIN_MENU,
            FormType.TOOLBOX_ZOOM,
            FormType.TOOLBOX_CONNECTION,
            FormType.TOOLBOX_EDIT,
        }

        if parent_form is not None:
            p_form = parent_form
        elif form_type in child_capable_types:
            detected = None
            for existing in reversed(self._stack):
                if (
                    not existing._closed
                    and not existing.fullscreen
                    and not existing._is_minimized
                    and existing.form_type not in non_locking_types
                ):
                    detected = existing
                    break
            p_form = detected if detected is not None else self.main_form
        else:
            p_form = self.main_form

        a_host = action_host if action_host is not None else self.action_host

        form_id = cfg.form_id or (
            state_key if not cfg.allow_duplicate else f"{state_key}_{uuid.uuid4().hex[:6]}"
        )

        builder = cfg.content_builder or self._builders.get(form_type)
        if builder is None:
            builder = self._lazy_load_builder(form_type)

        def _on_min(win, minimized):
            if a_host is not None and hasattr(a_host, "set_minimized_form_button"):
                a_host.set_minimized_form_button(win, minimized)

        def _on_close(win):
            self._on_form_closed(win.form_id)
            if a_host is not None and hasattr(a_host, "remove_minimized_form_button"):
                a_host.remove_minimized_form_button(win.form_id)

        form = create_form(
            form_id=form_id,
            title=cfg.title or form_type.replace("_", " ").upper(),
            comment=cfg.comment,
            parent_container=container,
            parent_form=p_form,
            action_host=a_host,
            fullscreen=cfg.fullscreen,
            on_minimize_state=_on_min,
            on_close_state=_on_close,
            config=cfg,
            form_type=form_type,
        )
        if form is None:
            return None

        if form_id not in self._forms_by_id:
            if builder is not None and not cfg.body_builder:
                builder(form)
            self._forms_by_id[form_id] = form
            self._stack.append(form)

        if (
            p_form is not None
            and not p_form.fullscreen
            and not form.fullscreen
            and form_type != FormType.NOTIFICATION
            and hasattr(p_form, "lock_for_child")
        ):
            p_form.lock_for_child(form)

        if cfg.start_minimized and cfg.allow_minimize and not cfg.modal and not form.fullscreen:
            form._set_minimized_state(True, by_parent=False)

        if cfg.duration and cfg.duration > 0:
            ev = Clock.schedule_once(
                lambda _dt, fid=form_id: self.close_form(fid),
                cfg.duration,
            )
            self._timers[form_id] = ev

        return form

    def open_notification(self, message: str, notif_type: str = "info", duration: float = 3.0, title: Optional[str] = None):
        return self.open_form(
            FormType.NOTIFICATION,
            FormConfig(
                title=title or "",
                comment="",
                size_preset="notification",
                height_dp=DialogTheme.NOTIFICATION_HEIGHT_DP,
                min_height_dp=150,
                modal=False,
                auto_dismiss=True,
                allow_minimize=False,
                show_close=True,
                show_version=False,
                dim_color=(0, 0, 0, 0),
                duration=duration,
                payload={"message": message, "notif_type": notif_type},
            ),
        )

    def open_confirm(
        self,
        message: str,
        on_confirm=None,
        on_cancel=None,
        title: str = "CONFIRM",
        confirm_text: str = "Confirm",
        cancel_text: str = "Cancel",
    ):
        return self.open_form(
            FormType.CONFIRM,
            FormConfig(
                title=title,
                comment="",
                size_preset="notification",
                height_dp=DialogTheme.NOTIFICATION_HEIGHT_DP + 24,
                min_height_dp=175,
                modal=True,
                auto_dismiss=False,
                allow_minimize=False,
                show_close=False,
                show_version=False,
                on_confirm=on_confirm,
                on_cancel=on_cancel,
                payload={
                    "message": message,
                    "confirm_text": confirm_text,
                    "cancel_text": cancel_text,
                },
            ),
        )

    def open_prompt(
        self,
        title: str,
        label: str = "Value:",
        initial_text: str = "",
        confirm_text: str = "Create",
        icon: str = "create",
        on_submit=None,
    ):
        return self.open_form(
            FormType.PROMPT_INPUT,
            FormConfig(
                title=title,
                comment="",
                icon=icon,
                size_preset="prompt",
                min_height_dp=190,
                modal=True,
                auto_dismiss=False,
                allow_minimize=False,
                show_version=False,
                payload={
                    "label": label,
                    "initial_text": initial_text,
                    "confirm_text": confirm_text,
                    "on_submit": on_submit,
                },
            ),
        )

    def close_form(self, form_id: Optional[str] = None):
        if form_id is None:
            if not self._stack:
                return
            win = self._stack[-1]
            win.close_form()
            return
        win = self._forms_by_id.get(form_id)
        if win is not None:
            win.close_form()

    def close_by_type(self, form_type: str):
        for win in list(self._stack):
            if win.form_type == form_type:
                win.close_form()

    def close_all(self):
        for win in list(self._stack):
            win.close_form()

    def is_open(self, form_type: str) -> bool:
        return any(w.form_type == form_type and not w._closed for w in self._stack)

    def _on_form_closed(self, form_id: str):
        timer = self._timers.pop(form_id, None)
        if timer is not None:
            try:
                timer.cancel()
            except Exception:
                pass
        win = self._forms_by_id.pop(form_id, None)
        if win in self._stack:
            self._stack.remove(win)


def _prepare_notification_config(cfg: FormConfig):
    notif_type = cfg.payload.get("notif_type", "info")
    nt = DialogTheme.get_notification_theme(notif_type)
    if not cfg.title:
        cfg.title = nt["title"]
    cfg.icon = cfg.icon or nt["icon"]
    cfg.header_bg = cfg.header_bg or nt["accent"]
    cfg.card_bg = cfg.card_bg or nt["bg"]
    cfg.show_version = False


def _build_notification_form(form: FormWindow):
    notif_type = form.config.payload.get("notif_type", "info")
    message = form.config.payload.get("message", "")
    nt = DialogTheme.get_notification_theme(notif_type)

    row = BoxLayout(
        orientation="horizontal",
        spacing=dp(12),
        padding=[dp(8), dp(6), dp(8), dp(6)],
    )
    icon_path = IconPaths.get_icon_path(nt["icon"])
    if icon_path:
        row.add_widget(
            Image(
                source=icon_path,
                size_hint=(None, None),
                size=(dp(38), dp(38)),
                pos_hint={"center_y": 0.5},
                allow_stretch=True,
                keep_ratio=True,
            )
        )
    lbl = Label(
        text=message,
        font_size="14sp",
        color=nt["text_color"],
        halign="left",
        valign="middle",
    )
    lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    row.add_widget(lbl)
    form.body_container.add_widget(row)


def _prepare_confirm_config(cfg: FormConfig):
    nt = DialogTheme.get_notification_theme("confirm")
    cfg.title = cfg.title or nt["title"]
    cfg.icon = cfg.icon or nt["icon"]
    cfg.header_bg = cfg.header_bg or nt["accent"]
    cfg.card_bg = cfg.card_bg or nt["bg"]
    cfg.show_version = False


def _build_confirm_form(form: FormWindow):
    p = form.config.payload
    nt = DialogTheme.get_notification_theme("confirm")
    message = p.get("message", "")
    confirm_text = p.get("confirm_text", "Confirm")
    cancel_text = p.get("cancel_text", "Cancel")

    row = BoxLayout(
        orientation="horizontal",
        spacing=dp(12),
        padding=[dp(8), dp(6), dp(8), dp(6)],
    )
    icon_path = IconPaths.get_icon_path(nt["icon"])
    if icon_path:
        row.add_widget(
            Image(
                source=icon_path,
                size_hint=(None, None),
                size=(dp(38), dp(38)),
                pos_hint={"center_y": 0.5},
                allow_stretch=True,
                keep_ratio=True,
            )
        )
    lbl = Label(
        text=message,
        font_size="14sp",
        color=nt["text_color"],
        halign="left",
        valign="middle",
    )
    lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    row.add_widget(lbl)
    form.body_container.add_widget(row)

    form.set_footer_actions(
        [
            FormAction(
                text=cancel_text,
                icon="cancel",
                style="neutral",
                on_press=lambda f: f.config.on_cancel() if f.config.on_cancel else None,
            ),
            FormAction(
                text=confirm_text,
                icon="ok",
                style="primary",
                on_press=lambda f: f.config.on_confirm() if f.config.on_confirm else None,
            ),
        ]
    )


def _prepare_prompt_config(cfg: FormConfig):
    cfg.show_version = False


def _build_prompt_form(form: FormWindow):
    p = form.config.payload
    label_text = p.get("label", "Name:")
    initial_text = p.get("initial_text", "")
    confirm_text = p.get("confirm_text", "Create")
    on_submit = p.get("on_submit")

    lbl = Label(
        text=label_text,
        font_size=Theme.FONT_BODY,
        color=Theme.TEXT_PRIMARY,
        size_hint_y=None,
        height=dp(26),
        halign="left",
        valign="middle",
    )
    lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
    form.body_container.add_widget(lbl)

    text_input = TextInput(
        text=initial_text,
        multiline=False,
        font_size=Theme.FONT_BODY,
        size_hint_y=None,
        height=dp(42),
        background_color=Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
    )
    form.body_container.add_widget(text_input)

    def _submit(f):
        val = text_input.text.strip()
        if on_submit:
            keep_open = on_submit(val, f)
            if keep_open is False:
                return
        f.close_form()

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="neutral"),
            FormAction(
                text=confirm_text,
                icon=form.config.icon or "ok",
                style="success",
                close_on_press=False,
                on_press=_submit,
            ),
        ]
    )


form_manager = FormManager()
open_form = form_manager.open_form
