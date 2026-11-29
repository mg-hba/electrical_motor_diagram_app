from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.label import Label

from utils.theme import Theme
from ui.button_manager import button_manager
from ui.dialog_host import DialogHost, DialogConfig, DialogType
from ui.dialog_manager import dialog_manager


MENU_ITEMS = [
    ('New / Open Project', 'new_open', 'new_open', False),
    ('Diagnose', 'settings', 'diagnose', False),
    ('Debug Overlay', 'settings', 'debug_overlay', False),
    ('SEP', None, None, False),
    ('Project Info', 'structure', 'project_info', False),
    ('Motor Settings', 'settings', 'motor_settings', False),
    ('Paper Settings', 'span_chained', 'paper_settings', False),
    ('Physical Settings', 'setup', 'physical_settings', False),
    ('SEP', None, None, False),
    ('Draw Style', 'draw_style', 'draw_style', False),
    ('Edit Diagram', 'draw', 'edit_diagram', False),
    ('Add Pattern', 'add_pattern', 'add_pattern', False),
    ('Connection Mode', 'connection', 'connection', False),
    ('SEP', None, None, False),
    ('Export', 'export', 'export', False),
    ('Import', 'import', 'import_', False),
    ('SEP', None, None, False),
    ('Settings', 'settings', 'settings', False),
    ('Log Manager', 'log_manager', 'log_manager', False),
    ('SEP', None, None, False),
    ('Motor Info', 'motor_info', 'motor_info', False),
    ('App Info', 'app_info', 'app_info', False),
    ('SEP', None, None, False),
    ('Exit', 'exit', 'exit', True),
]


def build_main_menu_dialog(host: DialogHost):
    callbacks = host.config.payload.get('callbacks', {})

    def _trigger(action_key):
        cb = callbacks.get(action_key)
        host.dismiss()
        if cb:
            Clock.schedule_once(lambda dt: cb(), 0.05)

    for label_text, icon_name, key, danger in MENU_ITEMS:
        if key is None:
            sep = Label(size_hint_y=None, height=dp(2))
            with sep.canvas.before:
                Color(*Theme.SECTION_DIVIDER_COLOR)
                sep._rect = Rectangle(pos=sep.pos, size=sep.size)
            sep.bind(
                pos=lambda i, v: setattr(i._rect, 'pos', i.pos),
                size=lambda i, v: setattr(i._rect, 'size', i.size),
            )
            host.body_container.add_widget(sep)
            continue

        btn = button_manager.create_icon_text_button(
            text=label_text,
            icon_name=icon_name,
            style='menu_danger' if danger else 'menu_item',
            height=38,
            icon_size=20,
            font_size='12sp',
            align='left',
            bold=danger,
            on_press=lambda _b, k=key: _trigger(k),
            name=f"menu_{key}",
            scope=host.scope_id,
        )
        host.body_container.add_widget(btn)


def show_main_menu(anchor_widget=None, **callbacks):
    return dialog_manager.open_dialog(
        DialogType.MAIN_MENU,
        DialogConfig(
            title='MENU',
            icon='menu',
            size_hint=(0.76, 0.88),
            auto_dismiss=True,
            scrollable_body=True,
            body_padding=(6, 6, 6, 6),
            body_spacing_dp=3,
            show_version=True,
            allow_duplicate=False,
            payload={'anchor_widget': anchor_widget, 'callbacks': callbacks},
        ),
    )
