from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.metrics import dp
from kivy.core.window import Window

from utils.theme import Theme
from ui.button_manager import button_manager
from ui.floating_panel import BaseFloatingPanel


class EditDiagramPanel(BaseFloatingPanel):

    def __init__(self, on_apply=None, on_reset=None, on_cancel=None, **kwargs):
        super().__init__(
            panel_id='edit_diagram_panel',
            title='EDIT DIAGRAM',
            size_dp=(330, 108),
            pos=(dp(8), max(dp(8), Window.height - dp(185))),
            resizable=False,
            on_close=on_cancel,
            **kwargs
        )
        self.on_apply = on_apply
        self.on_reset = on_reset

        info_label = Label(
            text='Drag diamonds to shift diagrams',
            font_size=Theme.FONT_TINY,
            color=Theme.TEXT_SECONDARY,
            size_hint_y=None,
            height=dp(22),
            halign='center',
            valign='middle',
        )
        info_label.bind(size=lambda i, v: setattr(i, 'text_size', v))
        self.body.add_widget(info_label)

        buttons_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        buttons_row.add_widget(button_manager.create_icon_text_button(
            text='Apply', icon_name='apply', style='success',
            height=34, icon_size=18, font_size=Theme.FONT_SMALL,
            on_press=lambda _b: self.on_apply() if self.on_apply else None,
            name='edit_diag_apply', scope=self.scope_id,
        ))
        buttons_row.add_widget(button_manager.create_icon_text_button(
            text='Reset', icon_name='conn_reset', style='warning',
            height=34, icon_size=18, font_size=Theme.FONT_SMALL,
            on_press=lambda _b: self.on_reset() if self.on_reset else None,
            name='edit_diag_reset', scope=self.scope_id,
        ))
        buttons_row.add_widget(button_manager.create_icon_text_button(
            text='Cancel', icon_name='cancel', style='danger',
            height=34, icon_size=18, font_size=Theme.FONT_SMALL,
            on_press=lambda _b: self.close_panel(),
            name='edit_diag_cancel', scope=self.scope_id,
        ))
        self.body.add_widget(buttons_row)
