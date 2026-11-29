from ui.form_builder import create_form


def _build_body(body_container, form_window):
    pass


def _handle_footer_action(action_name, form_window):
    print(f"[form2] Footer action: {action_name}")
    if action_name == "cancel":
        form_window.close_form()


def open_form2(parent_container, parent_form=None, action_host=None):
    def _on_min(win, minimized):
        if action_host and hasattr(action_host, "set_minimized_form_button"):
            action_host.set_minimized_form_button(win, minimized)

    def _on_close(win):
        if action_host and hasattr(action_host, "remove_minimized_form_button"):
            action_host.remove_minimized_form_button(win.form_id)

    return create_form(
        form_id="form2",
        title="Form 2",
        comment="Form 2 child form managed through action_bar",
        parent_container=parent_container,
        parent_form=parent_form,
        action_host=action_host,
        body_builder=_build_body,
        footer_buttons=["cancel", "apply", "save"],
        on_footer_action=_handle_footer_action,
        on_minimize_state=_on_min,
        on_close_state=_on_close,
    )
