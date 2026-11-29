from kivy.uix.label import Label
from kivy.metrics import dp
from kivy.core.window import Window

from utils.theme import Theme
from ui.dialog_host import DialogHost, DialogConfig, DialogAction, DialogType
from ui.dialog_manager import dialog_manager


def build_docs_viewer_dialog(host: DialogHost):
    p = host.config.payload
    markdown_text = p.get('markdown_text', '') or ''
    docs_manager = p.get('docs_manager')
    state = {'raw_mode': False}

    def _render():
        host.body_container.clear_widgets()
        tw = max(dp(200), Window.width * 0.84)

        if state['raw_mode']:
            lbl = Label(
                text=markdown_text,
                font_size=Theme.FONT_SMALL,
                color=Theme.TEXT_PRIMARY,
                size_hint_y=None,
                halign='left',
                valign='top',
                text_size=(tw, None),
            )
            lbl.bind(texture_size=lambda i, ts: setattr(i, 'height', max(ts[1], dp(20))))
            host.body_container.add_widget(lbl)
            return

        try:
            items = docs_manager.markdown_to_items(markdown_text) if docs_manager else []
        except Exception:
            items = [{'text': markdown_text, 'font_size': Theme.FONT_SMALL}]

        for item in items:
            lbl = Label(
                text=item.get('text', ''),
                font_size=item.get('font_size', Theme.FONT_BODY),
                bold=item.get('bold', False),
                italic=item.get('italic', False),
                color=item.get('color', Theme.TEXT_PRIMARY),
                size_hint_y=None,
                halign='left',
                valign='top',
                text_size=(tw, None),
            )
            lbl.bind(
                texture_size=lambda i, ts: setattr(
                    i, 'height', max(ts[1] + dp(2), dp(16))
                )
            )
            host.body_container.add_widget(lbl)

    def _toggle_raw(_host):
        state['raw_mode'] = not state['raw_mode']
        _render()

    _render()

    host.set_footer_actions([
        DialogAction(
            text='Toggle Raw',
            icon='view_raw',
            style='neutral',
            close_on_press=False,
            on_press=_toggle_raw,
        ),
        DialogAction(text='Back', icon='back', style='primary'),
    ])


def show_docs_viewer(title, markdown_text, docs_manager):
    return dialog_manager.open_dialog(
        DialogType.DOCS_VIEWER,
        DialogConfig(
            title=str(title),
            icon='info',
            size_preset='large',
            scrollable_body=True,
            auto_dismiss=True,
            allow_duplicate=False,
            payload={
                'markdown_text': markdown_text,
                'docs_manager': docs_manager,
            },
        ),
    )
