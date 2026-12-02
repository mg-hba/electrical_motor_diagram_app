"""
================================================================================
File: app/main_app.py
Purpose: MotorWindingApp coordinator integrated with MainWorkspace & FormBuilder.
Version: 0.1.4
================================================================================
"""

import os
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window

from main.main_form import MainWorkspace
from services.diagram_service import create_diagram_widget
from services.docs_manager import DocsManager
from services.status_service import update_status_bars
from utils.theme import Theme

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(BASE_DIR, "docs")

Window.clearcolor = Theme.MAIN_BG


class MotorWindingApp(App):

    def build(self):
        self.title = "Motor Winding Diagram"
        self.current_winding_type = "two_layer"
        self.project_loaded = False
        self.connection_panel = None
        self.zoom_panel = None
        self.edit_diagram_panel = None
        self.zoom_views = []
        self.connection_views = []
        self.edit_views = []
        self._saved_snapshot = None
        self._sync_clock = None
        self.docs_manager = DocsManager(DOCS_DIR)

        self.root = MainWorkspace(app=self)
        self.main_form = self.root.main_form
        self.body_stack = self.root.body_stack
        self.action_bar = self.body_stack.action_section if self.body_stack else None
        self.drow_bar = self.body_stack.drow_section if self.body_stack else None
        self.tool_bar = self.body_stack.tool_bar if self.body_stack else None
        self.comment_bar = self.body_stack.comment_section if self.body_stack else None

        if self.tool_bar is not None:
            self.zoom_panel = self.tool_bar.get_tab_widget("zoom")
            if self.zoom_panel is not None and self.zoom_panel not in self.zoom_views:
                self.zoom_views.append(self.zoom_panel)

        self.winding_widget = create_diagram_widget(self)
        if self.drow_bar is not None:
            self.drow_bar.set_diagram_widget(self.winding_widget)

        Clock.schedule_once(lambda _dt: self._initial_state(), 0.15)
        Clock.schedule_once(lambda _dt: self._open_initial_project_wizard(), 0.35)
        return self.root

    def _initial_state(self):
        if hasattr(self, "winding_widget") and self.winding_widget is not None:
            self.winding_widget.clear_diagram()
        update_status_bars(self)

    def _open_initial_project_wizard(self):
        from forms.form_launcher import open_project_wizard
        open_project_wizard(self)
