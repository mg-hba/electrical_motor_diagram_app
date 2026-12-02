"""
================================================================================
File: forms/app_info_form.py
Purpose: Application info form showing company branding, version, and doc links.
Version: 0.1.4
================================================================================
"""

import os

from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label

from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme
from version import (
    __developer_junior__,
    __developer_senior__,
    __release_date__,
    __version__,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZARIN_LOGO = os.path.join(BASE_DIR, "assets", "zarin.png")


def build_app_info_form(form: FormWindow):
    p = form.config.payload
    docs_manager = p.get("docs_manager")
    on_open_docs = p.get("on_open_docs")
    on_open_changelog = p.get("on_open_changelog")

    banner = BoxLayout(
        orientation="horizontal",
        size_hint_y=None,
        height=dp(110),
        spacing=dp(10),
        padding=[dp(10), dp(8), dp(10), dp(8)],
    )
    with banner.canvas.before:
        Color(*Theme.CONTENT_BG)
        bbg = RoundedRectangle(pos=banner.pos, size=banner.size, radius=[dp(6)])
    banner.bind(
        pos=lambda i, _v: setattr(bbg, "pos", i.pos),
        size=lambda i, _v: setattr(bbg, "size", i.size),
    )

    if os.path.exists(ZARIN_LOGO):
        banner.add_widget(
            Image(
                source=ZARIN_LOGO,
                size_hint=(None, 1),
                width=dp(88),
                allow_stretch=True,
                keep_ratio=True,
            )
        )

    info_box = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_x=1)
    for text, size, bold, color, h in [
        ("ZARIN TILE FACTORY", Theme.FONT_TITLE, True, Theme.TEXT_SECONDARY, 22),
        ("Motor Winding Diagram", Theme.FONT_BODY, True, Theme.TEXT_PRIMARY, 20),
        (f"Version {__version__} - {__release_date__}", Theme.FONT_TINY, False, Theme.TEXT_MUTED, 18),
        (f"Senior: {__developer_senior__}", Theme.FONT_TINY, False, Theme.TEXT_PRIMARY, 16),
        (f"Junior: {__developer_junior__}", Theme.FONT_TINY, False, Theme.TEXT_PRIMARY, 16),
    ]:
        lbl = Label(
            text=text,
            font_size=size,
            bold=bold,
            color=color,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(h),
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        info_box.add_widget(lbl)

    banner.add_widget(info_box)
    form.body_container.add_widget(banner)

    def _open_cat(cid, ctype):
        if ctype == "tree" and on_open_changelog:
            on_open_changelog()
        elif on_open_docs:
            on_open_docs(cid)

    categories = docs_manager.get_categories() if docs_manager else []
    for cat in categories:
        cid = cat.get("id", "")
        ctitle = cat.get("title", "")
        ctype = cat.get("type", "single")
        cicon = cat.get("icon", "info")

        btn = button_manager.create_icon_text_button(
            text=ctitle,
            icon_name=cicon,
            style="card_action",
            height=44,
            icon_size=24,
            font_size=Theme.FONT_TITLE,
            align="left",
            on_press=lambda _b, c=cid, t=ctype: _open_cat(c, t),
            name=f"app_info_cat_{cid}",
            scope=form.scope_id,
        )
        form.body_container.add_widget(btn)

    form.set_footer_actions(
        [
            FormAction(text="Close", icon="close", style="primary"),
        ]
    )


def show_app_info(docs_manager, on_open_docs=None, on_open_changelog=None):
    return form_manager.open_form(
        FormType.APP_INFO,
        FormConfig(
            title="APP INFO",
            icon="info",
            size_preset="default",
            scrollable_body=True,
            auto_dismiss=True,
            payload={
                "docs_manager": docs_manager,
                "on_open_docs": on_open_docs,
                "on_open_changelog": on_open_changelog,
            },
        ),
    )
