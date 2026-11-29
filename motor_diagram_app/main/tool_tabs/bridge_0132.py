from kivy.app import App

from utils.theme import IconPaths


class TabAppHost:
    """Adapter presenting the live app/diagram/tab references expected by app.* handlers."""

    def __init__(self, context=None):
        self.context = context or {}
        self.connection_tab = None
        self.zoom_tab = None
        self.edit_tab = None

    @property
    def app(self):
        a = self.context.get("app")
        if a is not None:
            return a
        return App.get_running_app()

    @property
    def root(self):
        a = self.app
        return getattr(a, "root", None) if a is not None else None

    @property
    def winding_widget(self):
        drow_sec = self.context.get("drow_section")
        if drow_sec is not None and getattr(drow_sec, "winding_widget", None) is not None:
            return drow_sec.winding_widget
        a = self.app
        return getattr(a, "winding_widget", None) if a is not None else None

    @property
    def connection_panel(self):
        if self.connection_tab is not None:
            return self.connection_tab
        a = self.app
        return getattr(a, "connection_panel", None) if a is not None else None

    @property
    def zoom_panel(self):
        if self.zoom_tab is not None:
            return self.zoom_tab
        a = self.app
        return getattr(a, "zoom_panel", None) if a is not None else None

    @property
    def edit_diagram_panel(self):
        if self.edit_tab is not None:
            return self.edit_tab
        a = self.app
        return getattr(a, "edit_diagram_panel", None) if a is not None else None

    @property
    def _saved_snapshot(self):
        a = self.app
        return getattr(a, "_saved_snapshot", None) if a is not None else None

    @_saved_snapshot.setter
    def _saved_snapshot(self, value):
        a = self.app
        if a is not None:
            a._saved_snapshot = value


def resolve_icon(category: str, name: str):
    path = IconPaths.get_icon_path(name)
    if path:
        return path
    return ""


def get_zoom_actions_module():
    try:
        import app.app_zoom as mod
        return mod
    except ImportError:
        return None


def get_connection_actions_module():
    try:
        import app.app_connection_actions as mod
        return mod
    except ImportError:
        return None
