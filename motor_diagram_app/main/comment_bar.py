from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from utils.theme import Theme


class CommentBarSection(BoxLayout):
    """Bottom single-line comment bar kept minimal with zero gap."""

    MIN_LINE_HEIGHT_DP = 28

    def __init__(self, text="comment_bar", bg_color=(0.97, 0.86, 0.62, 1.0), **kwargs):
        super().__init__(
            orientation="vertical",
            padding=[dp(8), 0, dp(8), 0],
            spacing=0,
            size_hint=(1, 1),
            **kwargs,
        )
        with self.canvas.before:
            Color(*bg_color)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.label = Label(
            text=text,
            font_size="11sp",
            color=Theme.TEXT_SECONDARY,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
            max_lines=1,
        )
        self.label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], val[1])))
        self.add_widget(self.label)

    def set_text(self, text: str):
        self.label.text = text or "comment_bar"

    def _sync_bg(self, *_args):
        self._bg.pos = self.pos
        self._bg.size = self.size
