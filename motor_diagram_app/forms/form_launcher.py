"""
================================================================================
File: forms/form_launcher.py
Purpose: Central launcher for all forms, wizards, toolbox windows, and menu
         actions across the application.
Version: 0.1.4
================================================================================
"""

from kivy.clock import Clock
from kivy.core.window import Window

from diagrams.base.diagram_base import get_speed
from services import diagram_service
from services.json_manager import json_manager
from services.status_service import update_status_bars
from ui.notifications import show_error


def _has_active_mode(app) -> bool:
    if getattr(app, "connection_panel", None) is not None:
        return True
    if getattr(app, "edit_diagram_panel", None) is not None:
        return True
    return False


def _needs_coils_per_pole_prompt(project_data):
    if not isinstance(project_data, dict):
        return None
    if project_data.get("winding_type") != "single_layer":
        return None
    try:
        all_slots = int(project_data.get("all_slots", 0))
        poles = int(project_data.get("poles", 0))
    except Exception:
        return None
    if all_slots <= 0 or poles <= 0:
        return None

    coils_per_phase_f = (all_slots / 3.0) / 2.0
    coils_per_pole_f = coils_per_phase_f / float(poles)
    if abs(coils_per_pole_f - round(coils_per_pole_f)) <= 1e-6:
        return None

    coils_per_phase = int(round(coils_per_phase_f))
    existing = json_manager.get_coils_per_pole_values() or project_data.get("coils_per_pole_values") or []
    if isinstance(existing, list) and len(existing) >= poles:
        try:
            vals = [int(v) for v in existing[:poles]]
            if sum(vals) == coils_per_phase:
                return None
        except Exception:
            pass
    return poles, coils_per_phase, existing


def _on_project_loaded(app, filepath, data=None):
    app.project_loaded = True
    if data:
        json_manager.project_data = data
        json_manager.ensure_group_structure()

    if hasattr(app, "winding_widget") and app.winding_widget is not None:
        app.winding_widget.connection.clear_for_new_project()

    update_status_bars(app)
    Clock.schedule_once(lambda _dt: diagram_service.draw_project_diagram(app, None), 0.05)

    cpp_args = _needs_coils_per_pole_prompt(json_manager.project_data)
    if cpp_args is not None:
        poles, coils_per_phase, existing = cpp_args

        def _open_single_layer_cpp(_dt, p=poles, cpp=coils_per_phase, ex=existing):
            draw_win = open_draw_style_form(app, start_minimized=True)
            on_cpp_apply = (
                getattr(draw_win, "_refresh_from_coils_per_pole", None)
                if draw_win is not None
                else None
            )
            open_coils_per_pole_form(
                poles=p,
                coils_per_phase=cpp,
                existing_values=ex,
                parent_form=draw_win,
                on_apply_callback=on_cpp_apply,
            )

        Clock.schedule_once(_open_single_layer_cpp, 0.12)


def open_main_menu(app):
    from forms.main_menu_form import show_main_menu

    show_main_menu(
        new_open=lambda: open_project_wizard(app),
        project_info=lambda: open_standalone_step(app, "project"),
        motor_settings=lambda: open_standalone_step(app, "motor"),
        paper_settings=lambda: open_standalone_step(app, "paper"),
        physical_settings=lambda: open_standalone_step(app, "physical"),
        zoom_toolbox=lambda: open_zoom_toolbox(app),
        draw_style=lambda: open_draw_style_form(app),
        edit_diagram=lambda: open_edit_toolbox(app),
        add_pattern=lambda: open_add_pattern(app),
        connection=lambda: open_connection_toolbox(app),
        export=lambda: open_export_form(app),
        import_=lambda: open_import_form(app),
        settings=lambda: open_jm_setup_form(app),
        log_manager=lambda: open_log_manager_form(app),
        motor_info=lambda: open_motor_info_form(app),
        app_info=lambda: open_app_info_form(app),
        diagnose=lambda: diagram_service.run_coordinate_diagnostic(app),
        exit=lambda: close_application(app),
    )


def open_project_wizard(app):
    if _has_active_mode(app):
        return None
    try:
        from forms.project_wizard_form import open_project_wizard as _open_wizard

        is_startup = json_manager.project_data is None
        return _open_wizard(
            main_app_callback=lambda filepath, data: _on_project_loaded(app, filepath, data),
            is_startup=is_startup,
        )
    except Exception as exc:
        show_error("Error: " + str(exc), 3)
        return None


def open_standalone_step(app, page_name):
    if _has_active_mode(app):
        return None
    try:
        from forms.project_wizard_form import open_standalone_step as _open_step

        def _on_saved():
            update_status_bars(app)
            Clock.schedule_once(lambda _dt: diagram_service.draw_project_diagram(app, None), 0.2)

        return _open_step(app, page_name, on_saved=_on_saved)
    except Exception as exc:
        show_error("Error: " + str(exc), 3)
        return None


def open_zoom_toolbox(app):
    from forms.toolbox_form import show_zoom_toolbox_form
    return show_zoom_toolbox_form(app)


def open_connection_toolbox(app):
    from forms.toolbox_form import show_connection_toolbox_form
    return show_connection_toolbox_form(app)


def open_edit_toolbox(app):
    from forms.toolbox_form import show_edit_toolbox_form
    return show_edit_toolbox_form(app)


def open_draw_style_form(app, start_minimized=False):
    if _has_active_mode(app):
        return None
    try:
        from forms.draw_style_form import show_draw_style_dialog

        return show_draw_style_dialog(
            on_apply_callback=lambda: Clock.schedule_once(
                lambda _dt: diagram_service.draw_project_diagram(app, None), 0.1
            ),
            start_minimized=start_minimized,
        )
    except Exception as exc:
        show_error("Error: " + str(exc), 3)
        return None


def open_coils_per_pole_form(
    poles=4,
    coils_per_phase=0,
    existing_values=None,
    parent_form=None,
    on_apply_callback=None,
):
    from forms.coils_per_pole_form import show_coils_per_pole_dialog
    return show_coils_per_pole_dialog(
        poles=poles,
        coils_per_phase=coils_per_phase,
        existing_values=existing_values,
        parent_form=parent_form,
        on_apply_callback=on_apply_callback,
    )


def open_comments_form(initial_text="", on_apply=None):
    from forms.comments_form import show_comments_dialog
    return show_comments_dialog(initial_text=initial_text, on_apply=on_apply)


def open_export_form(app):
    if _has_active_mode(app):
        return None
    widget = getattr(app, "winding_widget", None)
    if widget is None:
        return None
    from forms.export_form import show_export_dialog
    return show_export_dialog(widget)


def open_import_form(app):
    if _has_active_mode(app):
        return None
    try:
        from forms.import_form import show_import_dialog
        return show_import_dialog(on_import=lambda _filepath, _importer: None)
    except Exception as exc:
        show_error("Error: " + str(exc), 3)
        return None


def open_jm_setup_form(app):
    if _has_active_mode(app):
        return None
    try:
        from forms.jm_setup_form import show_jm_setup
        return show_jm_setup()
    except Exception as exc:
        show_error("Error: " + str(exc), 3)
        return None


def open_log_manager_form(app):
    if _has_active_mode(app):
        return None
    try:
        from forms.log_manager_form import show_log_manager
        return show_log_manager()
    except Exception as exc:
        show_error("Error: " + str(exc), 3)
        return None


def open_open_save_form(mode="open", project_data=None, on_complete=None):
    from forms.open_save_form import show_open_save_dialog
    return show_open_save_dialog(
        mode=mode,
        project_data=project_data,
        on_complete_callback=on_complete,
    )


def open_conflict_form(on_connect=None, on_pass_over=None, on_stop_before=None):
    from forms.conflict_form import show_conflict_dialog
    return show_conflict_dialog(
        on_connect=on_connect,
        on_pass_over=on_pass_over,
        on_stop_before=on_stop_before,
    )


def open_add_pattern(app):
    from forms.coming_soon_form import show_coming_soon
    return show_coming_soon(
        "Add Pattern",
        "Custom pattern editor will be available in a later version.",
    )


def open_motor_info_form(app):
    if _has_active_mode(app):
        return None
    if not json_manager.project_data:
        show_error("No project loaded", 2)
        return None

    project_data = json_manager.project_data
    try:
        from forms.motor_info_form import show_motor_info

        all_slots = int(project_data.get("all_slots", 0))
        poles = int(project_data.get("poles", 0))
        group_name = json_manager.get_active_group_name()
        group_data = project_data.get(group_name, {})
        coil_span = int(group_data.get("coil_span_chained", 0))
        return show_motor_info(all_slots, coil_span, poles, get_speed(poles))
    except Exception as exc:
        show_error("Error: " + str(exc), 2)
        return None


def open_app_info_form(app):
    if _has_active_mode(app):
        return None
    docs_mgr = getattr(app, "docs_manager", None)
    if docs_mgr is None:
        return None
    from forms.app_info_form import show_app_info

    return show_app_info(
        docs_mgr,
        on_open_docs=lambda cid: open_docs_category(app, cid),
        on_open_changelog=lambda: open_changelog_viewer_form(app),
    )


def _current_open_parent():
    from ui.form_builder import FormType, form_manager

    for win in reversed(form_manager._stack):
        if (
            not win._closed
            and not win.fullscreen
            and not win._is_minimized
            and win.form_type in (FormType.APP_INFO, FormType.CHANGELOG_VIEWER, FormType.DRAW_STYLE)
        ):
            return win
    return None


def open_docs_category(app, category_id):
    docs_mgr = getattr(app, "docs_manager", None)
    if docs_mgr is None:
        return None
    content = docs_mgr.get_category_content(category_id)
    cat = docs_mgr.get_category(category_id)
    title = cat.get("title", "Documentation") if cat else "Documentation"
    from forms.docs_viewer_form import show_docs_viewer
    return show_docs_viewer(title, content, docs_mgr, parent_form=_current_open_parent())


def open_docs_viewer_form(app, title="Documentation", markdown_text=""):
    docs_mgr = getattr(app, "docs_manager", None)
    from forms.docs_viewer_form import show_docs_viewer
    return show_docs_viewer(title, markdown_text, docs_mgr, parent_form=_current_open_parent())


def open_changelog_viewer_form(app):
    docs_mgr = getattr(app, "docs_manager", None)
    if docs_mgr is None:
        return None
    from forms.changelog_viewer_form import show_changelog_viewer
    return show_changelog_viewer(
        docs_mgr,
        on_open_version=lambda vid, fp=None: _open_version_doc(app, vid, fp),
        parent_form=_current_open_parent(),
    )


def _open_version_doc(app, version_id, file_path=None):
    docs_mgr = getattr(app, "docs_manager", None)
    if docs_mgr is None:
        return
    content = docs_mgr.get_version_changelog(version_id, file_path)
    from forms.docs_viewer_form import show_docs_viewer
    show_docs_viewer(f"Changelog - {version_id}", content, docs_mgr, parent_form=_current_open_parent())


def close_application(app):
    main_form = getattr(app, "main_form", None)
    if main_form is not None:
        main_form.close_form()
        return
    try:
        from services.debug_logger import debug_logger
        debug_logger.close()
    except Exception:
        pass
    Window.close()
