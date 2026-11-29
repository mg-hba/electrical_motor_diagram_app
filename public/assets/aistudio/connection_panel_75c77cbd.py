from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.clock import Clock

from utils.theme import Theme
from ui.button_manager import button_manager
from ui.floating_panel import BaseFloatingPanel


class FloatingConnectionPanel(BaseFloatingPanel):

    def __init__(self,
                 on_pull=None, on_connect=None, on_delete=None,
                 on_phase_start=None, on_phase_end=None, on_clear=None,
                 on_crossing=None, on_apply=None, on_cancel=None,
                 on_pencil=None, on_select_box=None,
                 on_back=None, on_redo=None, on_reset=None,
                 **kwargs):
        max_w = max(280, int(Window.width / dp(1)) - 16)
        w_dp = min(500, max_w)
        super().__init__(
            panel_id='connection_panel',
            title='CONNECTION TOOLS',
            size_dp=(w_dp, 198),
            resizable=True,
            min_size_dp=(280, 165),
            on_close=on_cancel,
            **kwargs
        )

        self.on_pull = on_pull
        self.on_connect = on_connect
        self.on_delete = on_delete
        self.on_phase_start = on_phase_start
        self.on_phase_end = on_phase_end
        self.on_clear = on_clear
        self.on_crossing = on_crossing
        self.on_apply = on_apply
        self.on_cancel = on_cancel
        self.on_pencil = on_pencil
        self.on_select_box = on_select_box
        self.on_back = on_back
        self.on_redo = on_redo
        self.on_reset = on_reset

        # Row 1: Primary connection tools
        tools_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        self.btn_pull = self._make_tool('|', 'pull', on_pull, 'conn_pull', width_dp=38)
        self.pull_step_input = TextInput(
            text='1', multiline=False, input_filter='int',
            size_hint_x=None, width=dp(36),
            size_hint_y=None, height=dp(30),
            font_size=Theme.FONT_BODY, halign='center',
            background_color=Theme.INPUT_BG, foreground_color=Theme.INPUT_TEXT,
            padding=[dp(2), dp(6), dp(2), dp(6)],
        )
        self.pull_step_input.bind(text=self._on_pull_step_change)
        self.pull_step_input.bind(on_text_validate=self._on_pull_enter)

        self.btn_line = self._make_tool('_', 'connect', on_connect, 'conn_line', width_dp=38)
        self.btn_delete = self._make_tool('X', 'delete', on_delete, 'conn_delete', width_dp=38)
        self.btn_crossing = self._make_tool('Crs', 'crossing', on_crossing, 'conn_crossing', width_dp=38)
        self.btn_R = self._make_tool('R', 'phase_r', on_phase_start, 'conn_phase_r', width_dp=38)
        self.btn_U = self._make_tool('U', 'phase_u', on_phase_end, 'conn_phase_u', width_dp=38)
        self.btn_clear = self._make_tool('Clr', 'clear', on_clear, 'conn_clear', width_dp=38)

        for w in (
            self.btn_pull, self.pull_step_input, self.btn_line,
            self.btn_delete, self.btn_crossing, self.btn_R, self.btn_U, self.btn_clear
        ):
            tools_row.add_widget(w)
        self.body.add_widget(tools_row)

        # Row 2: Modes & history
        modes_row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(4))
        self.btn_hand = self._make_tool('Hand', 'hand', on_select_box, 'conn_hand', width_dp=54)
        self.btn_pencil = self._make_tool('Pencil', 'pencil', on_pencil, 'conn_pencil', width_dp=56)
        self.btn_back = self._make_tool('Back', 'back', on_back, 'conn_back', style='neutral', width_dp=48)
        self.btn_redo = self._make_tool('Redo', 'redo', on_redo, 'conn_redo', style='neutral', width_dp=48)
        self.btn_reset = self._make_tool('Reset', 'conn_reset', on_reset, 'conn_reset', style='danger', width_dp=50)

        modes_row.add_widget(self.btn_hand)
        modes_row.add_widget(self.btn_pencil)
        modes_row.add_widget(Label(size_hint_x=1))
        modes_row.add_widget(self.btn_back)
        modes_row.add_widget(self.btn_redo)
        modes_row.add_widget(self.btn_reset)
        self.body.add_widget(modes_row)

        # Row 3: Selection status
        self.selected_label = Label(
            text='Selected:',
            font_size=Theme.FONT_TINY,
            color=Theme.TEXT_SECONDARY,
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(20),
        )
        self.selected_label.bind(size=lambda i, v: setattr(i, 'text_size', v))
        self.body.add_widget(self.selected_label)

        # Row 4: Apply / Cancel via ButtonManager
        btn_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        btn_row.add_widget(button_manager.create_icon_text_button(
            text='Cancel', icon_name='cancel', style='danger',
            height=34, icon_size=18, font_size=Theme.FONT_SMALL,
            on_press=lambda _b: self._do_cancel(),
            name='conn_cancel', scope=self.scope_id,
        ))
        btn_row.add_widget(button_manager.create_icon_text_button(
            text='Apply', icon_name='apply', style='success',
            height=34, icon_size=18, font_size=Theme.FONT_SMALL,
            on_press=lambda _b: self._do_apply(),
            name='conn_apply', scope=self.scope_id,
        ))
        self.body.add_widget(btn_row)

    def _make_tool(self, text, icon_name, callback, name, style='primary', width_dp=38):
        return button_manager.create_icon_button(
            icon_name=icon_name,
            text=text,
            style=style,
            size=(width_dp, 30),
            on_press=(lambda _b: callback()) if callback else None,
            name=name,
            scope=self.scope_id,
        )

    def _on_pull_step_change(self, instance, value):
        cleaned = ''.join(c for c in value if c.isdigit())
        if cleaned:
            try:
                v = max(1, min(5, int(cleaned)))
                cleaned = str(v)
            except Exception:
                cleaned = '1'
        if cleaned != value:
            instance.text = cleaned

    def _on_pull_enter(self, instance):
        if self.on_pull:
            self.on_pull()
        Clock.schedule_once(lambda dt: setattr(instance, 'focus', True), 0.1)

    def get_pull_step(self):
        try:
            return max(1, min(5, int(self.pull_step_input.text.strip())))
        except Exception:
            return 1

    def _do_apply(self):
        if self.on_apply:
            self.on_apply()

    def _do_cancel(self):
        self.close_panel()

    def set_selected_text(self, names):
        if not names:
            self.selected_label.text = 'Selected:'
        else:
            text = 'Selected: ' + ', '.join(names)
            if len(text) > 60:
                text = text[:57] + '...'
            self.selected_label.text = text

    def update_history_buttons(self, can_undo, can_redo):
        self.btn_back.set_style('primary' if can_undo else 'neutral')
        self.btn_redo.set_style('primary' if can_redo else 'neutral')

    def highlight_delete_mode(self, active):
        self.btn_delete.set_style('danger' if active else 'primary')

    def highlight_crossing_mode(self, active):
        self.btn_crossing.set_style('warning' if active else 'primary')

    def highlight_pencil_mode(self, active):
        self.btn_pencil.set_style('warning' if active else 'primary')

    def highlight_select_box_mode(self, active):
        self.btn_hand.set_style('warning' if active else 'primary')
        self.btn_hand.set_text('Select' if active else 'Hand')

    def set_R_active(self, active):
        self.btn_R.set_style('warning' if active else 'primary')

    def set_U_active(self, active):
        self.btn_U.set_style('accent_purple' if active else 'primary')

    def set_group_clear_active(self, active):
        self.btn_delete.set_style('warning' if active else 'primary')
