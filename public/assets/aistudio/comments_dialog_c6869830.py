from kivy.uix.textinput import TextInput

from utils.theme import Theme
from ui.dialog_host import DialogHost, DialogConfig, DialogAction, DialogType
from ui.dialog_manager import dialog_manager


def build_comments_dialog(host: DialogHost):
    p = host.config.payload
    initial_text = p.get('initial_text', '')
    on_apply = p.get('on_apply')

    text_input = TextInput(
        text=initial_text,
        multiline=True,
        font_size=Theme.FONT_TITLE,
        background_color=Theme.INPUT_BG,
        foreground_color=Theme.INPUT_TEXT,
    )
    host.body_container.add_widget(text_input)

    def _apply(_host):
        if on_apply:
            on_apply(text_input.text)

    host.set_footer_actions([
        DialogAction(text='Cancel', icon='cancel', style='danger'),
        DialogAction(text='Apply', icon='apply', style='success', on_press=_apply),
    ])


def show_comments_dialog(initial_text='', on_apply=None):
    return dialog_manager.open_dialog(
        DialogType.COMMENTS,
        DialogConfig(
            title='COMMENTS',
            icon='info',
            size_preset='small',
            auto_dismiss=False,
            payload={'initial_text': initial_text, 'on_apply': on_apply},
        ),
    )
