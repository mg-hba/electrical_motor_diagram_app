import os
import sys
from kivy.app import App

LEGACY_PATH = '/storage/emulated/0/python/Kivy/motor_diagram_app/0.1.3.2'
ICONS_PATH = os.path.join(LEGACY_PATH, "assets", "icons")


class TabAppHost:
    def __init__(self, context=None):
        self.context = context or {}
        self._saved_snapshot = None
        self.connection_panel = None
        self.zoom_panel = None

    @property
    def root(self):
        app = App.get_running_app()
        return getattr(app, "root", None)

    @property
    def winding_widget(self):
        drow_sec = self.context.get("drow_section")
        if drow_sec is not None and hasattr(drow_sec, "winding_widget"):
            return drow_sec.winding_widget
        sheet = self.context.get("a4_sheet")
        if sheet is not None and hasattr(sheet, "winding_widget"):
            return sheet.winding_widget
        app = App.get_running_app()
        return getattr(app, "winding_widget", None)


def ensure_legacy_path():
    if os.path.isdir(LEGACY_PATH) and LEGACY_PATH not in sys.path:
        sys.path.insert(0, LEGACY_PATH)


def resolve_icon(category: str, name: str):
    ensure_legacy_path()
    candidate = os.path.join(ICONS_PATH, category, f"{name}.png")
    if os.path.exists(candidate):
        return candidate
    fallback = os.path.join(ICONS_PATH, "common", f"{name}.png")
    if os.path.exists(fallback):
        return fallback
    return ""


def get_zoom_actions_module():
    ensure_legacy_path()
    try:
        import app.app_zoom as mod
        return mod
    except ImportError:
        return None


def get_connection_actions_module():
    ensure_legacy_path()
    try:
        import app.app_connection_actions as mod
        return mod
    except ImportError:
        return None
