"""
================================================================================
File: app/app_menu.py
Purpose: Main menu + FormBuilder dialog launchers for all actions.
================================================================================
"""

import os
from datetime import datetime
from kivy.clock import Clock

from app.app_actions import handle_draw, handle_export, handle_motor_info
from managers.json_manager import json_manager
from ui.main_menu import show_main_menu
from ui.notifications import show_error, show_info, show_success


def run_diagnose(app):
    report_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "diagnose_output.txt",
    )

    lines = [
        "=" * 70,
        f"COORDINATE DIAGNOSTIC — {datetime.now().strftime('%H:%M:%S')}",
        "=" * 70,
    ]

    if not hasattr(app, "winding_widget") or app.winding_widget is None:
        lines.append("ERROR: No winding widget")
        _write_file(report_path, lines)
        return

    w = app.winding_widget
    lines.append("\nDIAGRAM STATE:")
    lines.append(f"  SCREEN_scale:      {w.SCREEN_scale:.4f}")
    lines.append(f"  SCREEN_offset_x:   {w.SCREEN_offset_x:.2f}")
    lines.append(f"  SCREEN_offset_y:   {w.SCREEN_offset_y:.2f}")
    lines.append(f"  GRID_cell_size_px: {w.GRID_cell_size_px:.4f}")
    lines.append(f"  GRID_x_min/max:    {w.GRID_x_min} / {w.GRID_x_max}")
    lines.append(f"  GRID_y_min/max:    {w.GRID_y_min:.2f} / {w.GRID_y_max:.2f}")
    lines.append(f"  PAGE_width_px:     {w.PAGE_width_px}")
    lines.append(f"  PAGE_height_px:    {w.PAGE_height_px}")

    v = w.zoom_controller.view
    lines.append("\nVIEW STATE:")
    lines.append(f"  screen_scale:      {v.screen_scale:.4f}")
    lines.append(f"  offset_x:          {v.offset_x:.2f}")
    lines.append(f"  offset_y:          {v.offset_y:.2f}")
    lines.append(f"  cell_size_px:      {v.cell_size_px:.4f}")
    lines.append(f"  grid_x_min:        {v.grid_x_min}")
    lines.append(f"  grid_x_max:        {getattr(v, 'grid_x_max', 'MISSING')}")
    lines.append(f"  grid_y_min:        {v.grid_y_min:.2f}")
    lines.append(f"  grid_y_max:        {getattr(v, 'grid_y_max', 'MISSING')}")
    lines.append("=" * 70)

    _write_file(report_path, lines)
    show_success("Diagnostic saved to diagnose_output.txt", 3)


def _write_file(path, lines):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    except Exception as e:
        print(f"Write failed: {e}")


def show_main_menu_for_app(app):
    show_main_menu(
        new_open=lambda: open_project_setup(app),
        debug_overlay=lambda: toggle_debug_overlay(app),
        project_info=lambda: open_standalone_page(app, "project"),
        diagnose=lambda: run_diagnose(app),
        motor_settings=lambda: open_standalone_page(app, "motor"),
        paper_settings=lambda: open_standalone_page(app, "paper"),
        physical_settings=lambda: open_standalone_page(app, "physical"),
        draw_style=lambda: open_draw_style(app),
        edit_diagram=lambda: handle_edit_diagram_menu(app),
        add_pattern=lambda: open_add_pattern(app),
        connection=lambda: handle_connection_toggle_menu(app),
        export=lambda: handle_export(app),
        import_=lambda: open_import(app),
        settings=lambda: open_jm_setup(app),
        log_manager=lambda: open_log_manager(app),
        motor_info=lambda: handle_motor_info(app),
        app_info=lambda: open_app_info(app),
        exit=lambda: close_app_menu(app),
    )


def open_project_setup(app):
    if getattr(app, "connection_panel", None) is not None:
        return
    if getattr(app, "edit_diagram_panel", None) is not None:
        return
    try:
        from dialogs.project_setup import show_project_setup

        def on_finish(filepath, data):
            set_project_file_path(app, filepath, data)

        is_startup = json_manager.project_data is None
        show_project_setup(
            main_app_callback=on_finish,
            is_startup=is_startup,
        )
    except Exception as error:
        show_error("Error: " + str(error), 3)


def set_project_file_path(app, filepath, data=None):
    app.project_loaded = True

    if data:
        json_manager.project_data = data
        json_manager.ensure_group_structure()

    if hasattr(app, "winding_widget") and app.winding_widget is not None:
        app.winding_widget.connection.clear_for_new_project()

    from app.app_info_labels import update_info_labels
    update_info_labels(app)

    Clock.schedule_once(lambda _dt: handle_draw(app, None), 0.05)


def open_standalone_page(app, page_name):
    if getattr(app, "connection_panel", None) is not None:
        return
    if getattr(app, "edit_diagram_panel", None) is not None:
        return
    try:
        from dialogs.project_setup import open_standalone_page as _open

        def on_saved():
            from app.app_info_labels import update_info_labels
            update_info_labels(app)
            Clock.schedule_once(lambda _dt: handle_draw(app, None), 0.2)

        _open(app, page_name, on_saved=on_saved)
    except Exception as error:
        show_error("Error: " + str(error), 3)


def open_draw_style(app):
    if getattr(app, "connection_panel", None) is not None:
        return
    if getattr(app, "edit_diagram_panel", None) is not None:
        return
    try:
        from dialogs.draw_style_dialog import show_draw_style_dialog

        def on_apply():
            Clock.schedule_once(lambda _dt: handle_draw(app, None), 0.1)

        show_draw_style_dialog(on_apply_callback=on_apply)
    except Exception as error:
        show_error("Error: " + str(error), 3)


def open_jm_setup(app):
    if getattr(app, "connection_panel", None) is not None:
        return
    if getattr(app, "edit_diagram_panel", None) is not None:
        return
    try:
        from dialogs.jm_setup import show_jm_setup

        def on_save():
            try:
                from dialogs.project_setup import update_all_spinners
                update_all_spinners()
            except Exception:
                pass

        show_jm_setup(on_save)
    except Exception as error:
        show_error("Error: " + str(error), 3)


def open_log_manager(app):
    if getattr(app, "connection_panel", None) is not None:
        return
    if getattr(app, "edit_diagram_panel", None) is not None:
        return
    try:
        from dialogs.log_manager import show_log_manager
        show_log_manager()
    except Exception as error:
        show_error("Error: " + str(error), 3)


def open_add_pattern(app):
    from dialogs.coming_soon_dialog import show_coming_soon
    show_coming_soon(
        "Add Pattern",
        "Custom pattern editor will be available in a later version.",
    )


def open_import(app):
    if getattr(app, "connection_panel", None) is not None:
        return
    if getattr(app, "edit_diagram_panel", None) is not None:
        return
    try:
        from dialogs.import_dialog import show_import_dialog
        show_import_dialog(on_import=lambda _filepath, _importer: None)
    except Exception as error:
        show_error("Error: " + str(error), 3)


def handle_edit_diagram_menu(app):
    from app.app_edit_diagram import handle_edit_diagram
    handle_edit_diagram(app)


def handle_connection_toggle_menu(app):
    from app.app_connection import handle_connection_toggle
    handle_connection_toggle(app)


def open_app_info(app):
    from app.app_app_info import open_app_info_dialog
    open_app_info_dialog(app)


def close_app_menu(app):
    main_form = getattr(app, "main_form", None)
    if main_form is not None:
        main_form.close_form()
        return
    try:
        from managers.debug_logger import debug_logger
        debug_logger.close()
    except Exception:
        pass
    from kivy.core.window import Window
    Window.close()


def toggle_debug_overlay(app):
    show_info("Debug overlay disabled (module removed)", 2)
