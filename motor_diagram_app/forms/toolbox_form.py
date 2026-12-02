"""
================================================================================
File: forms/toolbox_form.py
Purpose: Compact, independent movable/resizable FormWindow wrappers for Zoom,
         Connection (2-row square icon grid), and Edit Diagram toolboxes
         invoked from the main menu, bidirectionally synced with tool_bar.
Version: 0.1.5
================================================================================
"""

from kivy.app import App

from main.tool_tabs.connection_tab import ConnectionTabView
from main.tool_tabs.edit_tab import EditTabView
from main.tool_tabs.host import TabAppHost
from main.tool_tabs.zoom_tab import ZoomTabView
from services import connection_service, edit_mode_service
from services.mode_coordinator import (
    register_connection_view,
    register_edit_view,
    register_zoom_view,
    sync_tool_views,
    unregister_connection_view,
    unregister_edit_view,
    unregister_zoom_view,
)
from ui.button_manager import button_manager
from ui.form_builder import FormConfig, FormType, FormWindow, form_manager


def _resolve_app(payload):
    return payload.get("app") or App.get_running_app()


def build_zoom_toolbox_form(form: FormWindow):
    app = _resolve_app(form.config.payload)
    host = TabAppHost(context={"app": app})
    view = ZoomTabView(
        host=host,
        scope=f"{form.scope_id}:zoom",
        show_header=False,
        button_height=34,
        font_size="10sp",
        layout_mode="compact",
    )
    host.zoom_tab = view
    form.body_container.add_widget(view)
    register_zoom_view(app, view)

    prev_on_dismiss = form.config.on_dismiss

    def _cleanup():
        unregister_zoom_view(app, view)
        button_manager.clear_scope(view.scope)
        if callable(prev_on_dismiss):
            prev_on_dismiss()

    form.config.on_dismiss = _cleanup


def build_connection_toolbox_form(form: FormWindow):
    app = _resolve_app(form.config.payload)
    host = TabAppHost(context={"app": app})
    view = ConnectionTabView(
        host=host,
        scope=f"{form.scope_id}:conn",
        show_header=False,
        button_height=34,
        font_size="10sp",
        layout_mode="compact",
    )
    host.connection_tab = view
    form.body_container.add_widget(view)
    register_connection_view(app, view)

    prev_on_dismiss = form.config.on_dismiss

    def _cleanup():
        unregister_connection_view(app, view)
        button_manager.clear_scope(view.scope)
        if callable(prev_on_dismiss):
            prev_on_dismiss()

    form.config.on_dismiss = _cleanup


def build_edit_toolbox_form(form: FormWindow):
    app = _resolve_app(form.config.payload)
    host = TabAppHost(context={"app": app})
    view = EditTabView(
        host=host,
        scope=f"{form.scope_id}:edit",
        show_header=False,
        button_height=34,
        font_size="10sp",
        layout_mode="compact",
    )
    host.edit_tab = view
    form.body_container.add_widget(view)
    register_edit_view(app, view)

    prev_on_dismiss = form.config.on_dismiss

    def _cleanup():
        unregister_edit_view(app, view)
        button_manager.clear_scope(view.scope)
        if callable(prev_on_dismiss):
            prev_on_dismiss()

    form.config.on_dismiss = _cleanup


def show_zoom_toolbox_form(app):
    win = form_manager.open_form(
        FormType.TOOLBOX_ZOOM,
        FormConfig(
            title="ZOOM TOOLS",
            comment="Compact zoom controls synced with toolbar",
            icon="zoom_in",
            size_dp=(298, 116),
            min_height_dp=110,
            modal=False,
            auto_dismiss=False,
            allow_minimize=True,
            show_version=False,
            allow_duplicate=False,
            state_key="toolbox_zoom",
            body_padding=(6, 4, 6, 4),
            body_spacing_dp=4,
            payload={"app": app},
        ),
    )
    sync_tool_views(app)
    return win


def show_connection_toolbox_form(app):
    if getattr(app, "edit_diagram_panel", None) is not None:
        return None
    if getattr(app, "connection_panel", None) is None:
        connection_service.open_connection_mode(app)
    win = form_manager.open_form(
        FormType.TOOLBOX_CONNECTION,
        FormConfig(
            title="CONNECTION TOOLS",
            comment="Wire editing & phase group controls",
            icon="connection",
            size_dp=(302, 184),
            min_height_dp=170,
            modal=False,
            auto_dismiss=False,
            allow_minimize=True,
            show_version=False,
            allow_duplicate=False,
            state_key="toolbox_connection",
            body_padding=(6, 4, 6, 4),
            body_spacing_dp=4,
            payload={"app": app},
        ),
    )
    sync_tool_views(app)
    return win


def show_edit_toolbox_form(app):
    if getattr(app, "connection_panel", None) is not None:
        return None
    if getattr(app, "edit_diagram_panel", None) is None:
        edit_mode_service.enter_edit_mode(app)
    win = form_manager.open_form(
        FormType.TOOLBOX_EDIT,
        FormConfig(
            title="EDIT DIAGRAM",
            comment="Drag shift diamonds on the canvas",
            icon="edit_diagram",
            size_dp=(304, 134),
            min_height_dp=124,
            modal=False,
            auto_dismiss=False,
            allow_minimize=True,
            show_version=False,
            allow_duplicate=False,
            state_key="toolbox_edit",
            body_padding=(6, 4, 6, 4),
            body_spacing_dp=4,
            payload={"app": app},
        ),
    )
    sync_tool_views(app)
    return win
