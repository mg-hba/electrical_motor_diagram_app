from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from ui.button_manager import button_manager
from ui.form_builder import create_form
from utils.theme import Theme


def _build_menu_body(body_container, form_window):
    info_lbl = Label(
        text="Navigation Menu - Open child forms or toggle auto-close",
        font_size=Theme.FONT_BODY,
        color=Theme.TEXT_PRIMARY,
        size_hint_y=None,
        height=dp(30),
        halign="left",
        valign="middle",
    )
    info_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
    body_container.add_widget(info_lbl)

    row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(40), spacing=dp(8))
    btn_f1 = button_manager.create_icon_text_button(
        text="form1",
        icon_name="form1",
        on_press=lambda _b: _open_child("form1", form_window),
        name="menu_btn_form1",
        style="primary",
        height=38,
        scope=form_window.scope_id,
    )
    btn_f2 = button_manager.create_icon_text_button(
        text="form2",
        icon_name="form2",
        on_press=lambda _b: _open_child("form2", form_window),
        name="menu_btn_form2",
        style="success",
        height=38,
        scope=form_window.scope_id,
    )
    btn_auto = button_manager.create_toggle_button(
        text="Auto-Close",
        icon_name="toggle",
        is_active=True,
        name="menu_toggle_autoclose",
        height=38,
        scope=form_window.scope_id,
    )
    row.add_widget(btn_f1)
    row.add_widget(btn_f2)
    row.add_widget(btn_auto)
    body_container.add_widget(row)


def _open_child(target_name, menu_form):
    workspace = menu_form.parent_container
    action_host = menu_form.action_host or menu_form.parent_form
    toggle_btn = button_manager.get_button("menu_toggle_autoclose")
    auto_close = toggle_btn.is_active if toggle_btn else True

    if target_name == "form1":
        from forms.form1 import open_form1
        open_form1(workspace, parent_form=menu_form.parent_form, action_host=action_host)
    elif target_name == "form2":
        from forms.form2 import open_form2
        open_form2(workspace, parent_form=menu_form.parent_form, action_host=action_host)

    if auto_close:
        menu_form.close_form()


def _handle_menu_footer(action_name, form_window):
    if action_name in ("cancel", "back"):
        form_window.close_form()


def open_menu_form(parent_container, parent_form=None, action_host=None):
    def _on_min(win, minimized):
        if action_host and hasattr(action_host, "set_minimized_form_button"):
            action_host.set_minimized_form_button(win, minimized)

    def _on_close(win):
        if action_host and hasattr(action_host, "remove_minimized_form_button"):
            action_host.remove_minimized_form_button(win.form_id)

    return create_form(
        form_id="menu_form",
        title="Menu",
        comment="Menu form managed through action_bar",
        parent_container=parent_container,
        parent_form=parent_form,
        action_host=action_host,
        body_builder=_build_menu_body,
        footer_buttons=["back", "cancel"],
        on_footer_action=_handle_menu_footer,
        on_minimize_state=_on_min,
        on_close_state=_on_close,
        min_height_dp=210,
    )
