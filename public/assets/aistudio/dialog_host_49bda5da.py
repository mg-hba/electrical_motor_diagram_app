from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, RoundedRectangle, Line, Rectangle
from kivy.metrics import dp

from utils.theme import Theme, DialogTheme, IconPaths
from ui.button_manager import button_manager


class DialogType:
    MOTOR_INFO = 'motor_info'
    APP_INFO = 'app_info'
    COILS_PER_POLE = 'coils_per_pole'
    DRAW_STYLE = 'draw_style'
    COMMENTS = 'comments'
    CONFLICT = 'conflict'
    OPEN_SAVE = 'open_save'
    EXPORT = 'export'
    IMPORT = 'import'
    JM_SETUP = 'jm_setup'
    LOG_MANAGER = 'log_manager'
    DOCS_VIEWER = 'docs_viewer'
    CHANGELOG_VIEWER = 'changelog_viewer'
    COMING_SOON = 'coming_soon'
    PROJECT_WIZARD = 'project_wizard'
    STANDALONE_PAGE = 'standalone_page'
    MAIN_MENU = 'main_menu'
    PROMPT_INPUT = 'prompt_input'
    CONFIRM = 'confirm'
    NOTIFICATION = 'notification'
    CUSTOM = 'custom'


@dataclass
class DialogAction:
    text: str
    on_press: Optional[Callable[['DialogHost'], None]] = None
    icon: str = ''
    style: str = 'primary'
    close_on_press: bool = True
    name: Optional[str] = None
    width_dp: Optional[float] = None


@dataclass
class DialogConfig:
    title: str = ''
    icon: str = ''
    size_preset: str = 'default'
    size_hint: Optional[tuple] = None
    size_dp: Optional[tuple] = None
    height_dp: Optional[float] = None
    pos_hint: Optional[dict] = None
    auto_dismiss: bool = False
    show_header: bool = True
    show_close: bool = True
    show_version: bool = True
    scrollable_body: bool = False
    body_padding: Optional[tuple] = None
    body_spacing_dp: Optional[float] = None
    header_bg: Optional[tuple] = None
    card_bg: Optional[tuple] = None
    header_actions: List[DialogAction] = field(default_factory=list)
    footer_actions: List[DialogAction] = field(default_factory=list)
    payload: Dict[str, Any] = field(default_factory=dict)
    on_confirm: Optional[Callable[..., None]] = None
    on_cancel: Optional[Callable[..., None]] = None
    on_dismiss: Optional[Callable[..., None]] = None
    duration: float = 0.0
    allow_duplicate: bool = True
    dialog_id: Optional[str] = None
    content_builder: Optional[Callable[['DialogHost'], Any]] = None


def _safe_version_suffix():
    try:
        from version import get_version_suffix
        return get_version_suffix()
    except Exception:
        return ''


class DialogHost(Popup):
    """
    Single visual shell for every modal dialog/popup in the application.
    All appearance comes from DialogTheme and ButtonTheme; specialized modules
    only populate `self.body_container` (or return a body widget from a builder).
    """

    def __init__(self, dialog_type: str, config: DialogConfig,
                 dialog_id: str, on_closed=None, **kwargs):
        super().__init__(**kwargs)
        self.dialog_type = dialog_type
        self.config = config
        self.dialog_id = dialog_id
        self.scope_id = f"dialog:{dialog_id}"
        self._on_closed_callback = on_closed

        self.title = ''
        self.separator_height = 0
        self.background = ''
        self.background_color = [0, 0, 0, 0]
        self.overlay_color = list(DialogTheme.OVERLAY_DIM)
        self.auto_dismiss = bool(config.auto_dismiss)

        self._apply_window_geometry()
        self._build_shell()
        self.bind(on_dismiss=self._handle_dismiss)

    def _apply_window_geometry(self):
        cfg = self.config
        if cfg.pos_hint is not None:
            self.pos_hint = cfg.pos_hint

        if cfg.size_dp is not None:
            self.size_hint = (None, None)
            self.size = (dp(cfg.size_dp[0]), dp(cfg.size_dp[1]))
            return

        if cfg.size_hint is not None:
            self.size_hint = cfg.size_hint
        else:
            w_ratio, h_ratio = DialogTheme.get_size(cfg.size_preset)
            self.size_hint = (w_ratio, h_ratio)

        if cfg.height_dp is not None:
            w_ratio = self.size_hint[0] if self.size_hint[0] is not None else 0.86
            self.size_hint = (w_ratio, None)
            self.height = dp(cfg.height_dp)

    def _build_shell(self):
        cfg = self.config
        card_bg = cfg.card_bg or DialogTheme.BODY_BG
        radius_px = dp(DialogTheme.CARD_RADIUS)

        self.card = BoxLayout(orientation='vertical', spacing=0, padding=0)
        with self.card.canvas.before:
            self._card_bg_color = Color(*card_bg)
            self._card_bg_rect = RoundedRectangle(
                pos=self.card.pos, size=self.card.size, radius=[radius_px]
            )
        with self.card.canvas.after:
            self._card_border_color = Color(*DialogTheme.CARD_BORDER_COLOR)
            self._card_border_line = Line(
                rounded_rectangle=(
                    self.card.x, self.card.y, self.card.width, self.card.height,
                    radius_px
                ),
                width=DialogTheme.CARD_BORDER_WIDTH,
            )
        self.card.bind(pos=self._sync_card_canvas, size=self._sync_card_canvas)

        if cfg.show_header:
            self.header_bar = self._build_header()
            self.card.add_widget(self.header_bar)
        else:
            self.header_bar = None

        body_pad = cfg.body_padding or DialogTheme.BODY_PADDING
        body_sp = (
            cfg.body_spacing_dp if cfg.body_spacing_dp is not None
            else DialogTheme.BODY_SPACING_DP
        )

        if cfg.scrollable_body:
            scroll = ScrollView(size_hint=(1, 1))
            self.body_container = BoxLayout(
                orientation='vertical',
                spacing=dp(body_sp),
                padding=[dp(p) for p in body_pad],
                size_hint_y=None,
            )
            self.body_container.bind(
                minimum_height=self.body_container.setter('height')
            )
            scroll.add_widget(self.body_container)
            self.body_scroll = scroll
            self.card.add_widget(scroll)
        else:
            self.body_scroll = None
            self.body_container = BoxLayout(
                orientation='vertical',
                spacing=dp(body_sp),
                padding=[dp(p) for p in body_pad],
                size_hint=(1, 1),
            )
            self.card.add_widget(self.body_container)

        self.footer_bar = None
        if cfg.footer_actions:
            self.footer_bar = self._build_footer(cfg.footer_actions)
            self.card.add_widget(self.footer_bar)

        self.content = self.card

    def _sync_card_canvas(self, *args):
        r = dp(DialogTheme.CARD_RADIUS)
        self._card_bg_rect.pos = self.card.pos
        self._card_bg_rect.size = self.card.size
        self._card_bg_rect.radius = [r]
        self._card_border_line.rounded_rectangle = (
            self.card.x, self.card.y, self.card.width, self.card.height, r
        )

    def _build_header(self):
        cfg = self.config
        header_bg = cfg.header_bg or DialogTheme.HEADER_BG
        h_dp = DialogTheme.HEADER_HEIGHT_DP
        r = dp(DialogTheme.CARD_RADIUS)

        header = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(h_dp),
            spacing=dp(DialogTheme.HEADER_SPACING_DP),
            padding=[dp(p) for p in DialogTheme.HEADER_PADDING],
        )
        with header.canvas.before:
            self._header_bg_color = Color(*header_bg)
            self._header_bg_rect = RoundedRectangle(
                pos=header.pos, size=header.size, radius=[r, r, 0, 0]
            )
        header.bind(pos=self._sync_header_canvas, size=self._sync_header_canvas)

        # Left close button OR left icon
        if cfg.icon:
            icon_path = IconPaths.get_icon_path(cfg.icon)
            if icon_path:
                header.add_widget(Image(
                    source=icon_path,
                    size_hint=(None, None),
                    size=(dp(DialogTheme.HEADER_ICON_SIZE_DP),
                          dp(DialogTheme.HEADER_ICON_SIZE_DP)),
                    pos_hint={'center_y': 0.5},
                    allow_stretch=True,
                    keep_ratio=True,
                ))

        suffix = _safe_version_suffix() if cfg.show_version else ''
        self.header_title_label = Label(
            text=f"{cfg.title}{suffix}",
            font_size=DialogTheme.HEADER_FONT_SIZE,
            bold=DialogTheme.HEADER_FONT_BOLD,
            color=DialogTheme.HEADER_TEXT_COLOR,
            halign='left' if cfg.icon else 'center',
            valign='middle',
            size_hint_x=1,
            shorten=True,
            shorten_from='right',
        )
        self.header_title_label.bind(
            size=lambda inst, val: setattr(inst, 'text_size', val)
        )
        header.add_widget(self.header_title_label)

        for idx, act in enumerate(cfg.header_actions):
            btn = button_manager.create_icon_button(
                icon_name=act.icon or 'settings',
                text=act.text,
                style=act.style or DialogTheme.ACTION_BUTTON_TYPE,
                size=DialogTheme.HEADER_BUTTON_SIZE,
                on_press=lambda _btn, a=act: self._invoke_action(a),
                name=act.name or f"{self.dialog_id}_hdr_{idx}",
                scope=self.scope_id,
            )
            header.add_widget(btn)

        if cfg.show_close:
            close_btn = button_manager.create_header_button(
                icon_name='close',
                text='X',
                style=DialogTheme.CLOSE_BUTTON_TYPE,
                size=DialogTheme.HEADER_BUTTON_SIZE,
                on_press=lambda _btn: self.cancel_and_dismiss(),
                name=f"{self.dialog_id}_close",
                scope=self.scope_id,
            )
            header.add_widget(close_btn)

        return header

    def _sync_header_canvas(self, inst, *args):
        r = dp(DialogTheme.CARD_RADIUS)
        self._header_bg_rect.pos = inst.pos
        self._header_bg_rect.size = inst.size
        self._header_bg_rect.radius = [r, r, 0, 0]

    def _build_footer(self, actions: List[DialogAction]):
        r = dp(DialogTheme.CARD_RADIUS)
        footer = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(DialogTheme.FOOTER_HEIGHT_DP),
            spacing=dp(DialogTheme.FOOTER_SPACING_DP),
            padding=[dp(p) for p in DialogTheme.FOOTER_PADDING],
        )
        with footer.canvas.before:
            self._footer_bg_color = Color(*DialogTheme.FOOTER_BG)
            self._footer_bg_rect = RoundedRectangle(
                pos=footer.pos, size=footer.size, radius=[0, 0, r, r]
            )
            self._footer_div_color = Color(*DialogTheme.FOOTER_DIVIDER_COLOR)
            self._footer_div_rect = Rectangle(
                pos=(footer.x, footer.top - dp(1)),
                size=(footer.width, dp(1)),
            )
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
                name=act.name or f"{self.dialog_id}_ftr_{idx}",
                scope=self.scope_id,
            )
            footer.add_widget(btn)

        return footer

    def _sync_footer_canvas(self, inst, *args):
        r = dp(DialogTheme.CARD_RADIUS)
        self._footer_bg_rect.pos = inst.pos
        self._footer_bg_rect.size = inst.size
        self._footer_bg_rect.radius = [0, 0, r, r]
        self._footer_div_rect.pos = (inst.x, inst.top - dp(1))
        self._footer_div_rect.size = (inst.width, dp(1))

    # ------------------------------------------------------------
    # Helpers for specialized content builders
    # ------------------------------------------------------------

    def set_title(self, text: str):
        if hasattr(self, 'header_title_label') and self.header_title_label is not None:
            suffix = _safe_version_suffix() if self.config.show_version else ''
            self.header_title_label.text = f"{text}{suffix}"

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
            halign='left',
            valign='middle',
        )
        lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
        self.body_container.add_widget(lbl)
        return lbl

    def set_footer_actions(self, actions: List[DialogAction]):
        if self.footer_bar is not None:
            self.card.remove_widget(self.footer_bar)
            self.footer_bar = None
        if actions:
            self.footer_bar = self._build_footer(actions)
            self.card.add_widget(self.footer_bar)

    def _invoke_action(self, action: DialogAction):
        if action.on_press:
            action.on_press(self)
        if action.close_on_press:
            self.dismiss()

    def cancel_and_dismiss(self):
        if self.config.on_cancel:
            self.config.on_cancel()
        self.dismiss()

    def _handle_dismiss(self, *args):
        button_manager.clear_scope(self.scope_id)
        if self.config.on_dismiss:
            self.config.on_dismiss()
        if self._on_closed_callback:
            self._on_closed_callback(self.dialog_id)


class BaseDialog:
    """
    Base controller class for specialized dialog modules.
    Subclasses only override `build_body(host)` and optionally `build_footer(host)`
    and `dialog_type` / `default_config()`. All chrome comes from DialogHost.
    """

    dialog_type = DialogType.CUSTOM

    def default_config(self) -> DialogConfig:
        return DialogConfig(title='DIALOG')

    def build_body(self, host: DialogHost):
        raise NotImplementedError

    def build_footer(self, host: DialogHost) -> List[DialogAction]:
        return []

    def open(self):
        from ui.dialog_manager import dialog_manager
        cfg = self.default_config()
        cfg.content_builder = self._mount
        return dialog_manager.open_dialog(self.dialog_type, cfg)

    def _mount(self, host: DialogHost):
        self.host = host
        self.build_body(host)
        actions = self.build_footer(host)
        if actions:
            host.set_footer_actions(actions)
