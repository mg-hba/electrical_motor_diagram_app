"""
================================================================================
File: forms/project_wizard_form.py
Purpose: Multi-step Project Wizard and standalone settings forms with independent
         per-step size & coordinate persistence in forms_state.json.
Version: 0.1.4
================================================================================
"""

import json
import os

from forms.wizard_steps import (
    MotorStepPage,
    PaperStepPage,
    PhysicalStepPage,
    ProjectStepPage,
    SaveStepPage,
)
from services.debug_logger import debug_logger
from services.draft_service import DraftService
from services.json_manager import json_manager
from ui.form_builder import FormConfig, FormType, FormWindow, form_manager
from ui.notifications import show_confirm, show_error, show_success
from version import __version__

STEP_PROFILES = {
    "project": {
        "state_key": "wizard_project",
        "size_preset": "small",
        "height_dp": 245,
        "min_height_dp": 210,
    },
    "motor": {
        "state_key": "wizard_motor",
        "size_preset": "large",
        "height_dp": 540,
        "min_height_dp": 380,
    },
    "paper": {
        "state_key": "wizard_paper",
        "size_preset": "small",
        "height_dp": 245,
        "min_height_dp": 210,
    },
    "physical": {
        "state_key": "wizard_physical",
        "size_preset": "small",
        "height_dp": 245,
        "min_height_dp": 210,
    },
    "save": {
        "state_key": "wizard_save",
        "size_preset": "large",
        "height_dp": 520,
        "min_height_dp": 360,
    },
    "open": {
        "state_key": "wizard_open",
        "size_preset": "large",
        "height_dp": 520,
        "min_height_dp": 360,
    },
}

STANDALONE_PROFILES = {
    "project": {
        "state_key": "standalone_project",
        "size_preset": "small",
        "height_dp": 245,
        "min_height_dp": 210,
    },
    "motor": {
        "state_key": "standalone_motor",
        "size_preset": "large",
        "height_dp": 540,
        "min_height_dp": 380,
    },
    "paper": {
        "state_key": "standalone_paper",
        "size_preset": "small",
        "height_dp": 245,
        "min_height_dp": 210,
    },
    "physical": {
        "state_key": "standalone_physical",
        "size_preset": "small",
        "height_dp": 245,
        "min_height_dp": 210,
    },
}


class WizardController:
    """Controls wizard steps inside a FormWindow with independent step geometry."""

    def __init__(self, form: FormWindow, on_finish=None, on_cancel=None, project_root=None):
        self.form = form
        self.on_finish = on_finish
        self.on_cancel = on_cancel

        if project_root is None:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.draft = DraftService(project_root)

        self.collected_data = {}
        self.history = []
        self.current_page_name = None
        self.current_page = None

        self.form.config.on_cancel = lambda: self._on_cancel(self.current_page)
        self._load_draft_if_exists()
        self._goto_page("project")

    def _load_draft_if_exists(self):
        if self.draft.exists():
            data = self.draft.get_data()
            if data:
                self.collected_data = data

    def _save_draft(self):
        if not self.collected_data:
            return
        self.draft.save(self.collected_data, self._get_page_index())

    def _get_page_index(self):
        order = ["project", "motor", "paper", "physical", "save"]
        if self.current_page_name in order:
            return order.index(self.current_page_name) + 1
        return 1

    def _goto_page(self, page_name, add_to_history=True):
        if add_to_history and page_name not in self.history:
            self.history.append(page_name)

        self.current_page_name = page_name
        is_first = page_name == "project"
        is_last = page_name == "save"

        page = self._create_page(page_name, is_first, is_last)
        if page is None:
            show_error("Unknown page: " + page_name, 3)
            return

        profile = STEP_PROFILES.get(page_name, {})
        self.form.switch_state_profile(
            state_key=profile.get("state_key", f"wizard_{page_name}"),
            size_preset=profile.get("size_preset", "wizard"),
            height_dp=profile.get("height_dp"),
            min_height_dp=profile.get("min_height_dp"),
        )

        try:
            page.load_data(self.collected_data)
        except Exception as exc:
            debug_logger.log_error("WIZARD_LOAD_PAGE_FAIL", exc, "Wizard")

        if page_name == "save" and hasattr(page, "set_default_filename"):
            page.set_default_filename(
                self.collected_data.get("project_name", ""),
                self.collected_data.get("nominal_power", ""),
                self.collected_data.get("poles", 4),
            )

        page.on_next = self._on_next
        page.on_back = self._on_back
        page.on_cancel = self._on_cancel
        page.on_save = self._on_save
        page.on_open = self._on_open
        page.on_physical = self._on_physical

        if page_name == "open":
            page.on_open = lambda p: self._finalize_open(p)

        self.current_page = page
        self.form.set_title(page.title)
        self.form.set_body_widget(page)
        self.form.set_footer_actions(page.build_footer_actions())

    @staticmethod
    def _create_page(page_name, is_first, is_last):
        common = {
            "mode": "wizard",
            "is_first_page": is_first,
            "is_last_page": is_last,
        }
        if page_name == "project":
            return ProjectStepPage(**common)
        if page_name == "motor":
            return MotorStepPage(**common)
        if page_name == "paper":
            return PaperStepPage(**common)
        if page_name == "physical":
            return PhysicalStepPage(**common)
        if page_name == "save":
            return SaveStepPage(**common)
        if page_name == "open":
            return SaveStepPage(open_mode=True, **common)
        return None

    def _on_next(self, page):
        if not self._validate_and_collect(page):
            return
        self._save_draft()
        name = self.current_page_name
        if name == "project":
            self._goto_page("motor")
        elif name == "motor":
            self._goto_page("paper")
        elif name in ("paper", "physical"):
            self._goto_page("save")

    def _on_back(self, page):
        if not self._collect_data(page):
            return
        if self.history and self.history[-1] == self.current_page_name:
            self.history.pop()
        if self.history:
            prev = self.history.pop()
            self._goto_page(prev)

    def _on_cancel(self, _page):
        def do_cancel():
            self.draft.delete()
            self.form.close_form()
            if self.on_cancel:
                self.on_cancel()

        show_confirm(
            "Cancel project creation?\nAll unsaved data will be lost.",
            on_confirm=do_cancel,
            title="CANCEL WIZARD",
        )

    def _on_physical(self, page):
        if not self._validate_and_collect(page):
            return
        self._save_draft()
        self._goto_page("physical")

    def _on_open(self, page):
        self._collect_data(page)
        self._goto_page("open")

    def _on_save(self, page):
        if not self._validate_and_collect(page):
            return

        save_data = page.get_data()
        path = save_data.get("save_path", "").strip()
        filename = save_data.get("save_filename", "").strip()

        if not path or not filename:
            show_error("Please specify path and filename", 2)
            return

        if not filename.endswith(".json"):
            filename += ".json"

        try:
            os.makedirs(path, exist_ok=True)
        except Exception as exc:
            show_error("Cannot create folder: " + str(exc), 3)
            return

        folder_name = filename[:-5]
        project_folder = os.path.join(path, folder_name)
        full_path = os.path.join(project_folder, filename)

        if os.path.exists(full_path):
            show_confirm(
                f'Project "{folder_name}" already exists.\nDo you want to overwrite it?',
                on_confirm=lambda: self._finalize_save(full_path, filename, project_folder),
                title="OVERWRITE",
            )
            return

        self._finalize_save(full_path, filename, project_folder)

    def _finalize_open(self, page):
        if not page.validate():
            show_error("Please specify a valid path and filename", 2)
            return

        data = page.get_data()
        full_path = data.get("full_path", "")
        if not full_path or not os.path.exists(full_path):
            show_error("File not found: " + full_path, 3)
            return

        loaded = json_manager.load_project_data(full_path)
        if not loaded:
            show_error("Failed to load project", 3)
            return

        filename = os.path.basename(full_path)
        folder = os.path.dirname(full_path)

        json_manager.update_project_settings(
            file_path=full_path,
            file_name=filename,
            directory=folder,
            paper_size=loaded.get("paper_size", "A4"),
            orientation=loaded.get("orientation", "Portrait"),
        )

        self.draft.delete()
        show_success("Loaded: " + filename, 2)
        self.form.close_form()

        if self.on_finish:
            self.on_finish(full_path, loaded)

    def _finalize_save(self, full_path, filename, project_folder):
        self._ensure_full_structure()
        try:
            os.makedirs(project_folder, exist_ok=True)
            self.collected_data["file_path"] = full_path
            self.collected_data["directory"] = project_folder
            self.collected_data["version"] = __version__

            with open(full_path, "w", encoding="utf-8") as fp:
                json.dump(self.collected_data, fp, indent=4, ensure_ascii=False)

            self.draft.delete()
            json_manager.load_project_data(full_path)
            json_manager.update_project_settings(
                file_path=full_path,
                file_name=filename,
                directory=project_folder,
                paper_size=self.collected_data.get("paper_size", "A4"),
                orientation=self.collected_data.get("orientation", "Portrait"),
            )

            show_success("Saved: " + filename, 2)
            self.form.close_form()

            if self.on_finish:
                self.on_finish(full_path, self.collected_data)
        except Exception as exc:
            show_error("Failed to save: " + str(exc), 3)

    def _collect_data(self, page):
        try:
            data = page.get_data()
            if data:
                self.collected_data.update(data)
            return True
        except Exception as exc:
            debug_logger.log_error("WIZARD_COLLECT_FAIL", exc, "Wizard")
            return False

    def _validate_and_collect(self, page):
        try:
            if not page.validate():
                show_error("Please fix the highlighted fields", 2)
                return False
        except Exception as exc:
            show_error("Validation error: " + str(exc), 3)
            return False
        return self._collect_data(page)

    def _ensure_full_structure(self):
        data = self.collected_data
        for group_name in ("chained", "concentric"):
            if group_name not in data:
                data[group_name] = {}
            g = data[group_name]
            defaults = {
                "winding_type": data.get("winding_type", "two_layer"),
                "coil_pattern": "lap" if group_name == "chained" else "concentric",
                "coil_span_chained": data.get("coil_span_chained", 11),
                "coil_span_concentric": data.get("coil_span_concentric", 9),
                "coils_per_pole_values": [],
                "wire_points": [],
                "main_diagram_shift_y": 0.0,
                "phase_diagram_shift_y": 0.0,
            }
            for k, v in defaults.items():
                if k not in g:
                    g[k] = v
            conn_key = "chained_connection" if group_name == "chained" else "concentric_connection"
            if conn_key not in g:
                g[conn_key] = {
                    "junction_points": [],
                    "line_segments": [],
                    "phase_endpoints": {},
                }


def build_wizard_form(form: FormWindow):
    p = form.config.payload
    WizardController(
        form=form,
        on_finish=p.get("on_finish"),
        on_cancel=p.get("on_cancel"),
        project_root=p.get("project_root"),
    )


def build_standalone_form(form: FormWindow):
    p = form.config.payload
    page_name = p.get("page_name", "")
    on_saved = p.get("on_saved")

    if page_name == "project":
        page = ProjectStepPage()
    elif page_name == "motor":
        page = MotorStepPage()
    elif page_name == "paper":
        page = PaperStepPage()
    elif page_name == "physical":
        page = PhysicalStepPage()
    else:
        return

    page.mode = "standalone"
    page.is_first_page = False
    page.is_last_page = False
    page.load_data(json_manager.project_data)

    def on_save(page_instance):
        if not page_instance.validate():
            show_error("Please fix highlighted fields", 2)
            return
        page_data = page_instance.get_data()
        for k, v in page_data.items():
            json_manager.project_data[k] = v
            if k in ("winding_type", "coil_span_chained", "coil_span_concentric"):
                json_manager.set_group_field(k, v)
        filepath = json_manager.current_project_file
        if filepath:
            json_manager.save_project_data(filepath, json_manager.project_data)
            show_success("Saved", 2)
        form.close_form()
        if on_saved:
            on_saved()

    def on_cancel(_page_instance):
        form.close_form()

    page.on_save = on_save
    page.on_cancel = on_cancel
    page.on_physical = None

    form.set_title(page.title)
    form.set_body_widget(page)
    form.set_footer_actions(page.build_footer_actions())


def open_project_wizard(main_app_callback=None, is_startup=False):
    try:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        initial = STEP_PROFILES["project"]

        def on_finish(filepath, data):
            if main_app_callback:
                main_app_callback(filepath, data)

        def on_cancel():
            if is_startup:
                from kivy.clock import Clock
                from kivy.core.window import Window
                Clock.schedule_once(lambda _dt: Window.close(), 0.05)

        return form_manager.open_form(
            FormType.PROJECT_WIZARD,
            FormConfig(
                title="PROJECT",
                icon="new_project",
                size_preset=initial["size_preset"],
                height_dp=initial["height_dp"],
                min_height_dp=initial["min_height_dp"],
                state_key=initial["state_key"],
                auto_dismiss=False,
                allow_duplicate=False,
                payload={
                    "on_finish": on_finish,
                    "on_cancel": on_cancel,
                    "project_root": project_root,
                },
            ),
        )
    except Exception as exc:
        show_error("Error opening wizard: " + str(exc), 3)
        debug_logger.log_error("SHOW_WIZARD_FAIL", exc, "ProjectWizard")
        return None


def open_standalone_step(app, page_name, on_saved=None):
    if not json_manager.project_data:
        show_error("Please load a project first", 3)
        return None
    profile = STANDALONE_PROFILES.get(
        page_name,
        {
            "state_key": f"standalone_{page_name}",
            "size_preset": "large",
            "height_dp": None,
            "min_height_dp": 220,
        },
    )
    try:
        return form_manager.open_form(
            FormType.STANDALONE_PAGE,
            FormConfig(
                title=page_name.upper(),
                icon="settings",
                size_preset=profile["size_preset"],
                height_dp=profile["height_dp"],
                min_height_dp=profile["min_height_dp"],
                auto_dismiss=False,
                allow_duplicate=False,
                form_id=profile["state_key"],
                state_key=profile["state_key"],
                payload={
                    "app": app,
                    "page_name": page_name,
                    "on_saved": on_saved,
                },
            ),
        )
    except Exception as exc:
        show_error("Error: " + str(exc), 3)
        return None
