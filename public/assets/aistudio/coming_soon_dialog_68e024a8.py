from kivy.uix.label import Label
from kivy.metrics import dp

from utils.theme import Theme
from ui.dialog_host import DialogHost, DialogConfig, DialogAction, DialogType
from ui.dialog_manager import dialog_manager


def build_coming_soon_dialog(host: DialogHost):
    p = host.config.payload
    feature_name = p.get('feature_name', 'Feature')
    description = p.get('description', '')

    title_lbl = Label(
        text=feature_name,
        font_size=Theme.FONT_HEADER,
        bold=True,
        color=Theme.TEXT_SECONDARY,
        size_hint_y=None,
        height=dp(32),
        halign='center',
        valign='middle',
    )
    title_lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
    host.body_container.add_widget(title_lbl)

    if description:
        desc_lbl = Label(
            text=description,
            font_size=Theme.FONT_BODY,
            color=Theme.TEXT_MUTED,
            halign='center',
            valign='middle',
        )
        desc_lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
        host.body_container.add_widget(desc_lbl)

    host.set_footer_actions([
        DialogAction(text='OK', icon='ok', style='primary'),
    ])


def show_coming_soon(feature_name, description=""):
    return dialog_manager.open_dialog(
        DialogType.COMING_SOON,
        DialogConfig(
            title='COMING SOON',
            icon='info',
            size_preset='notification',
            height_dp=240,
            auto_dismiss=True,
            payload={'feature_name': feature_name, 'description': description},
        ),
    )
