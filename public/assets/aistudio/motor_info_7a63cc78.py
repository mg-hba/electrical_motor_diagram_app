from kivy.uix.label import Label
from kivy.metrics import dp

from utils.theme import Theme
from ui.dialog_host import DialogHost, DialogConfig, DialogAction, DialogType
from ui.dialog_manager import dialog_manager


def build_motor_info_dialog(host: DialogHost):
    p = host.config.payload
    lines = [
        f"Total Slots: {p.get('all_slots', '')}",
        f"Coil Span: {p.get('coil_span', '')}",
        f"Poles: {p.get('poles', '')}",
        f"Speed: {p.get('speed', '')} RPM",
    ]
    for line in lines:
        lbl = Label(
            text=line,
            font_size=Theme.FONT_HEADER,
            color=Theme.TEXT_PRIMARY,
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(32),
        )
        lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
        host.body_container.add_widget(lbl)

    host.set_footer_actions([
        DialogAction(text='Close', icon='close', style='primary'),
    ])


def show_motor_info(all_slots, coil_span, poles, speed):
    return dialog_manager.open_dialog(
        DialogType.MOTOR_INFO,
        DialogConfig(
            title='MOTOR INFORMATION',
            icon='motor_info',
            size_preset='small',
            auto_dismiss=False,
            payload={
                'all_slots': all_slots,
                'coil_span': coil_span,
                'poles': poles,
                'speed': speed,
            },
        ),
    )
