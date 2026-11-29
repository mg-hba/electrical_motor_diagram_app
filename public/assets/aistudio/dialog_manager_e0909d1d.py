import uuid
from typing import Callable, Dict, List, Optional, Union

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

from utils.theme import Theme, DialogTheme, IconPaths
from ui.dialog_host import DialogHost, DialogConfig, DialogAction, DialogType


class DialogManager:
    """
    Central singleton managing:
      - Dialog registry (dialog_type -> builder_fn(host, config))
      - Open dialog stack (supports nested dialogs cleanly)
      - Built-in standardized Notification, Confirm, and Prompt Input dialogs
      - Duplicate-instance prevention when allow_duplicate=False
    """

    def __init__(self):
        self._builders: Dict[str, Callable] = {}
        self._stack: List[DialogHost] = []
        self._active_by_id: Dict[str, DialogHost] = {}
        self._timers: Dict[str, object] = {}
        self._floating_panels: Dict[str, object] = {}
        self._builtins_registered = False

    def register(self, dialog_type: str, builder_fn: Callable):
        self._builders[dialog_type] = builder_fn

    def _ensure_registered(self):
        if self._builtins_registered:
            return
        self._builtins_registered = True
        self.register(DialogType.NOTIFICATION, _build_notification_body)
        self.register(DialogType.CONFIRM, _build_confirm_body)
        self.register(DialogType.PROMPT_INPUT, _build_prompt_body)

    def _lazy_load_builder(self, dialog_type: str):
        """Lazy import specialized dialog builders on first use."""
        mapping = {
            DialogType.MOTOR_INFO: ('dialogs.motor_info', 'build_motor_info_dialog'),
            DialogType.APP_INFO: ('dialogs.app_info', 'build_app_info_dialog'),
            DialogType.COILS_PER_POLE: ('dialogs.coils_per_pole_dialog', 'build_coils_per_pole_dialog'),
            DialogType.DRAW_STYLE: ('dialogs.draw_style_dialog', 'build_draw_style_dialog'),
            DialogType.COMMENTS: ('dialogs.comments_dialog', 'build_comments_dialog'),
            DialogType.COMING_SOON: ('dialogs.coming_soon_dialog', 'build_coming_soon_dialog'),
            DialogType.CHANGELOG_VIEWER: ('dialogs.changelog_viewer', 'build_changelog_viewer_dialog'),
            DialogType.DOCS_VIEWER: ('dialogs.docs_viewer', 'build_docs_viewer_dialog'),
            DialogType.IMPORT: ('dialogs.import_dialog', 'build_import_dialog'),
            DialogType.JM_SETUP: ('dialogs.jm_setup', 'build_jm_setup_dialog'),
            DialogType.LOG_MANAGER: ('dialogs.log_manager', 'build_log_manager_dialog'),
            DialogType.OPEN_SAVE: ('dialogs.open_save', 'build_open_save_dialog'),
            DialogType.EXPORT: ('exporters.export_dialog', 'build_export_dialog'),
            DialogType.CONFLICT: ('ui.conflict_dialog', 'build_conflict_dialog'),
            DialogType.MAIN_MENU: ('ui.main_menu', 'build_main_menu_dialog'),
            DialogType.PROJECT_WIZARD: ('dialogs.project_setup.setup_wizard', 'build_wizard_dialog'),
            DialogType.STANDALONE_PAGE: ('dialogs.project_setup.project_setup', 'build_standalone_dialog'),
        }
        target = mapping.get(dialog_type)
        if not target:
            return None
        mod_name, fn_name = target
        try:
            mod = __import__(mod_name, fromlist=[fn_name])
            builder = getattr(mod, fn_name, None)
            if builder:
                self.register(dialog_type, builder)
            return builder
        except Exception as e:
            print(f"DialogManager lazy load failed for {dialog_type}: {e}")
            return None

    def open_dialog(
        self,
        dialog_type: str,
        config: Optional[Union[DialogConfig, dict]] = None,
        **kwargs
    ) -> Optional[DialogHost]:
        """
        Primary entry point to open any standardized dialog from anywhere:
            dialog_manager.open_dialog(DialogType.MOTOR_INFO, {
                'payload': {'all_slots': 36, 'coil_span': 9, 'poles': 4, 'speed': 1500}
            })
        """
        self._ensure_registered()

        if isinstance(config, DialogConfig):
            cfg = config
        elif isinstance(config, dict):
            cfg = DialogConfig(**config)
        else:
            cfg = DialogConfig()

        # Allow passing payload shorthand via kwargs
        if kwargs:
            cfg.payload = {**cfg.payload, **kwargs}

        if not cfg.allow_duplicate:
            for existing in self._stack:
                if existing.dialog_type == dialog_type:
                    return existing

        # Apply notification theme defaults before instantiating DialogHost
        if dialog_type == DialogType.NOTIFICATION:
            _prepare_notification_config(cfg)
        elif dialog_type == DialogType.CONFIRM:
            _prepare_confirm_config(cfg)
        elif dialog_type == DialogType.PROMPT_INPUT:
            _prepare_prompt_config(cfg)

        builder = cfg.content_builder or self._builders.get(dialog_type)
        if builder is None:
            builder = self._lazy_load_builder(dialog_type)

        dialog_id = cfg.dialog_id or f"{dialog_type}_{uuid.uuid4().hex[:8]}"
        host = DialogHost(
            dialog_type=dialog_type,
            config=cfg,
            dialog_id=dialog_id,
            on_closed=self._on_host_closed,
        )

        if builder is not None:
            builder(host)

        self._stack.append(host)
        self._active_by_id[dialog_id] = host
        host.open()

        if cfg.duration and cfg.duration > 0:
            ev = Clock.schedule_once(
                lambda dt, did=dialog_id: self.close_dialog(did),
                cfg.duration,
            )
            self._timers[dialog_id] = ev

        return host

    # ------------------------------------------------------------
    # Convenience Standardized Trigger Methods
    # ------------------------------------------------------------

    def open_notification(self, message: str, notif_type: str = 'info',
                          duration: float = 3.0, title: Optional[str] = None):
        return self.open_dialog(
            DialogType.NOTIFICATION,
            DialogConfig(
                title=title or '',
                size_preset='notification',
                height_dp=DialogTheme.NOTIFICATION_HEIGHT_DP,
                auto_dismiss=True,
                show_close=True,
                show_version=False,
                duration=duration,
                payload={'message': message, 'notif_type': notif_type},
            ),
        )

    def open_confirm(self, message: str, on_confirm=None, on_cancel=None,
                     title: str = 'CONFIRM', confirm_text: str = 'Confirm',
                     cancel_text: str = 'Cancel'):
        return self.open_dialog(
            DialogType.CONFIRM,
            DialogConfig(
                title=title,
                size_preset='notification',
                height_dp=DialogTheme.NOTIFICATION_HEIGHT_DP + 16,
                auto_dismiss=False,
                show_close=False,
                show_version=False,
                on_confirm=on_confirm,
                on_cancel=on_cancel,
                payload={
                    'message': message,
                    'confirm_text': confirm_text,
                    'cancel_text': cancel_text,
                },
            ),
        )

    def open_prompt(self, title: str, label: str = 'Value:',
                    initial_text: str = '', confirm_text: str = 'Create',
                    icon: str = 'create', on_submit=None):
        return self.open_dialog(
            DialogType.PROMPT_INPUT,
            DialogConfig(
                title=title,
                icon=icon,
                size_preset='prompt',
                auto_dismiss=False,
                show_version=False,
                payload={
                    'label': label,
                    'initial_text': initial_text,
                    'confirm_text': confirm_text,
                    'on_submit': on_submit,
                },
            ),
        )

    # ------------------------------------------------------------
    # Lifecycle & Stack Management
    # ------------------------------------------------------------

    def close_dialog(self, dialog_id: Optional[str] = None):
        if dialog_id is None:
            if not self._stack:
                return
            host = self._stack[-1]
            host.dismiss()
            return
        host = self._active_by_id.get(dialog_id)
        if host is not None:
            host.dismiss()

    def close_by_type(self, dialog_type: str):
        for host in list(self._stack):
            if host.dialog_type == dialog_type:
                host.dismiss()

    def close_all(self):
        for host in list(self._stack):
            host.dismiss()

    def is_open(self, dialog_type: str) -> bool:
        return any(h.dialog_type == dialog_type for h in self._stack)

    def _on_host_closed(self, dialog_id: str):
        timer = self._timers.pop(dialog_id, None)
        if timer is not None:
            timer.cancel()
        host = self._active_by_id.pop(dialog_id, None)
        if host in self._stack:
            self._stack.remove(host)

    # ------------------------------------------------------------
    # Floating Panel Registry Helpers
    # ------------------------------------------------------------

    def register_panel(self, panel_key: str, panel):
        self._floating_panels[panel_key] = panel

    def unregister_panel(self, panel_key: str):
        self._floating_panels.pop(panel_key, None)

    def get_panel(self, panel_key: str):
        return self._floating_panels.get(panel_key)


# ============================================================
# Built-in Standard Dialog Builders
# ============================================================

def _prepare_notification_config(cfg: DialogConfig):
    notif_type = cfg.payload.get('notif_type', 'info')
    nt = DialogTheme.get_notification_theme(notif_type)
    if not cfg.title:
        cfg.title = nt['title']
    cfg.icon = cfg.icon or nt['icon']
    cfg.header_bg = cfg.header_bg or nt['accent']
    cfg.card_bg = cfg.card_bg or nt['bg']
    cfg.show_version = False


def _build_notification_body(host: DialogHost):
    notif_type = host.config.payload.get('notif_type', 'info')
    message = host.config.payload.get('message', '')
    nt = DialogTheme.get_notification_theme(notif_type)

    row = BoxLayout(
        orientation='horizontal',
        spacing=dp(12),
        padding=[dp(8), dp(6), dp(8), dp(6)],
    )
    icon_path = IconPaths.get_icon_path(nt['icon'])
    if icon_path:
        row.add_widget(Image(
            source=icon_path,
            size_hint=(None, None),
            size=(dp(42), dp(42)),
            pos_hint={'center_y': 0.5},
            allow_stretch=True,
            keep_ratio=True,
        ))
    lbl = Label(
        text=message,
        font_size='14sp',
        color=nt['text_color'],
        halign='left',
        valign='middle',
    )
    lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
    row.add_widget(lbl)
    host.body_container.add_widget(row)


def _prepare_confirm_config(cfg: DialogConfig):
    nt = DialogTheme.get_notification_theme('confirm')
    cfg.title = cfg.title or nt['title']
    cfg.icon = cfg.icon or nt['icon']
    cfg.header_bg = cfg.header_bg or nt['accent']
    cfg.card_bg = cfg.card_bg or nt['bg']
    cfg.show_version = False


def _build_confirm_body(host: DialogHost):
    p = host.config.payload
    nt = DialogTheme.get_notification_theme('confirm')
    message = p.get('message', '')
    confirm_text = p.get('confirm_text', 'Confirm')
    cancel_text = p.get('cancel_text', 'Cancel')

    row = BoxLayout(
        orientation='horizontal',
        spacing=dp(12),
        padding=[dp(8), dp(6), dp(8), dp(6)],
    )
    icon_path = IconPaths.get_icon_path(nt['icon'])
    if icon_path:
        row.add_widget(Image(
            source=icon_path,
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={'center_y': 0.5},
            allow_stretch=True,
            keep_ratio=True,
        ))
    lbl = Label(
        text=message,
        font_size='14sp',
        color=nt['text_color'],
        halign='left',
        valign='middle',
    )
    lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
    row.add_widget(lbl)
    host.body_container.add_widget(row)

    host.set_footer_actions([
        DialogAction(
            text=cancel_text,
            icon='cancel',
            style='neutral',
            on_press=lambda h: h.config.on_cancel() if h.config.on_cancel else None,
        ),
        DialogAction(
            text=confirm_text,
            icon='ok',
            style='primary',
            on_press=lambda h: h.config.on_confirm() if h.config.on_confirm else None,
        ),
    ])


def _prepare_prompt_config(cfg: DialogConfig):
    cfg.show_version = False


def _build_prompt_body(host: DialogHost):
    p = host.config.payload
    label_text = p.get('label', 'Name:')
    initial_text = p.get('initial_text', '')
    confirm_text = p.get('confirm_text', 'Create')
    on_submit = p.get('on_submit')

    lbl = Label(
        text=label_text,
        font_size=Theme.FONT_BODY,
        color=Theme.TEXT_PRIMARY,
        size_hint_y=None,
        height=dp(26),
        halign='left',
        valign='middle',
    )
    lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
    host.body_container.add_widget(lbl)

    text_input = TextInput(
        text=initial_text,
        multiline=False,
        font_size=Theme.FONT_BODY,
        size_hint_y=None,
        height=dp(42),
        background_color=Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
    )
    host.body_container.add_widget(text_input)

    def _submit(h):
        val = text_input.text.strip()
        if on_submit:
            keep_open = on_submit(val, h)
            if keep_open is False:
                return
        h.dismiss()

    host.set_footer_actions([
        DialogAction(text='Cancel', icon='cancel', style='neutral'),
        DialogAction(
            text=confirm_text,
            icon=host.config.icon or 'ok',
            style='success',
            close_on_press=False,
            on_press=_submit,
        ),
    ])


dialog_manager = DialogManager()
open_dialog = dialog_manager.open_dialog
