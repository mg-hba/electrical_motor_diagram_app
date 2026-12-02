"""
================================================================================
File: forms/wizard_steps.py
Purpose: Modular wizard & standalone step pages (Project, Motor, Paper,
         Physical, Save/Open) rendered inside FormBuilder windows.
Version: 0.1.4
================================================================================
"""

import os
from typing import List

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from forms import form_helpers as fh
from forms.browser_helpers import (
    add_indented_row,
    find_valid_project_json,
    populate_folder_headers,
)
from services.json_manager import json_manager
from ui.button_manager import button_manager
from ui.form_builder import FormAction, form_manager
from ui.notifications import show_error, show_success
from utils.constants import (
    DEFAULT_UNIT,
    FORM_INPUT_HEIGHT,
    FORM_LABEL_HEIGHT,
    UNIT_OPTIONS,
)
from utils.theme import DialogTheme, Theme


class BaseWizardStep(BoxLayout):
    """Base class for wizard and standalone setup pages."""

    title = "PAGE"

    def __init__(self, mode="wizard", is_first_page=False, is_last_page=False, **kwargs):
        super().__init__(orientation="vertical", spacing=0, **kwargs)
        self.mode = mode
        self.is_first_page = is_first_page
        self.is_last_page = is_last_page

        self.on_next = None
        self.on_back = None
        self.on_cancel = None
        self.on_save = None
        self.on_open = None
        self.on_physical = None

        scroll = ScrollView(size_hint=(1, 1))
        self.content = BoxLayout(
            orientation="vertical",
            spacing=dp(DialogTheme.BODY_SPACING_DP),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            size_hint_y=None,
        )
        self.content.bind(minimum_height=self.content.setter("height"))
        self.build_content()
        scroll.add_widget(self.content)
        self.add_widget(scroll)

    def build_content(self):
        pass

    def build_extra_footer_actions(self) -> List[FormAction]:
        actions: List[FormAction] = []
        if self.mode == "wizard" and hasattr(self, "_do_physical"):
            actions.append(
                FormAction(
                    text="Physical",
                    icon="settings",
                    style="neutral",
                    close_on_press=False,
                    on_press=lambda _f: self._do_physical(),
                )
            )
        return actions

    def build_footer_actions(self) -> List[FormAction]:
        actions: List[FormAction] = []
        actions.extend(self.build_extra_footer_actions())

        if self.mode == "wizard":
            if self.is_first_page:
                actions.append(
                    FormAction(
                        text="Open",
                        icon="open",
                        style="success",
                        close_on_press=False,
                        on_press=lambda _f: self._do_open(),
                    )
                )
            if not self.is_first_page:
                actions.append(
                    FormAction(
                        text="Back",
                        icon="back",
                        style="neutral",
                        close_on_press=False,
                        on_press=lambda _f: self._do_back(),
                    )
                )
            if self.is_last_page:
                actions.append(
                    FormAction(
                        text="Save",
                        icon="save",
                        style="primary",
                        close_on_press=False,
                        on_press=lambda _f: self._do_save(),
                    )
                )
            else:
                actions.append(
                    FormAction(
                        text="Next",
                        icon="go",
                        style="primary",
                        close_on_press=False,
                        on_press=lambda _f: self._do_next(),
                    )
                )
            actions.append(
                FormAction(
                    text="Cancel",
                    icon="cancel",
                    style="danger",
                    close_on_press=False,
                    on_press=lambda _f: self._do_cancel(),
                )
            )
        else:
            actions.append(
                FormAction(
                    text="Cancel",
                    icon="cancel",
                    style="neutral",
                    close_on_press=False,
                    on_press=lambda _f: self._do_cancel(),
                )
            )
            actions.append(
                FormAction(
                    text="Save",
                    icon="save",
                    style="primary",
                    close_on_press=False,
                    on_press=lambda _f: self._do_save(),
                )
            )
        return actions

    def _do_next(self):
        if self.on_next:
            self.on_next(self)

    def _do_back(self):
        if self.on_back:
            self.on_back(self)

    def _do_cancel(self):
        if self.on_cancel:
            self.on_cancel(self)

    def _do_save(self):
        if self.on_save:
            self.on_save(self)

    def _do_open(self):
        if self.on_open:
            self.on_open(self)

    def validate(self):
        return True

    def get_data(self):
        return {}

    def load_data(self, _data):
        pass


class ProjectStepPage(BaseWizardStep):
    title = "PROJECT"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.load_data({})

    def build_content(self):
        section = fh.make_section("PROJECT INFORMATION")
        row = BoxLayout(
            orientation="horizontal",
            spacing=dp(3),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 2),
        )

        name_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.42)
        name_col.add_widget(fh.make_label("Name:"))
        self.name_input = fh.make_input("project")
        name_col.add_widget(self.name_input)

        power_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.28)
        power_col.add_widget(fh.make_label("Power:"))
        self.power_input = fh.make_input("kW", input_filter="float")
        power_col.add_widget(self.power_input)

        conn_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.30)
        conn_col.add_widget(fh.make_label("Conn:"))
        self.conn_spinner = fh.make_spinner("Star", ("Star", "Delta", "Star-Delta"))
        conn_col.add_widget(self.conn_spinner)

        row.add_widget(name_col)
        row.add_widget(power_col)
        row.add_widget(conn_col)
        section.add_widget(row)
        section.height = dp(44)
        self.content.add_widget(section)

    def validate(self):
        ok = True
        if not self.name_input.text.strip():
            self.name_input.background_color = Theme.INPUT_ERROR_BG
            ok = False
        else:
            self.name_input.background_color = Theme.INPUT_BG
        try:
            p = float(self.power_input.text.strip())
            if p <= 0:
                raise ValueError
            self.power_input.background_color = Theme.INPUT_BG
        except Exception:
            self.power_input.background_color = Theme.INPUT_ERROR_BG
            ok = False
        return ok

    def get_data(self):
        return {
            "project_name": self.name_input.text.strip(),
            "nominal_power": self.power_input.text.strip(),
            "connection_type": self.conn_spinner.text,
        }

    def load_data(self, data):
        self.name_input.text = data.get("project_name", "")
        self.power_input.text = data.get("nominal_power", "")
        self.conn_spinner.text = data.get("connection_type", "Star")


class MotorStepPage(BaseWizardStep):
    title = "MOTOR SETTINGS"

    def __init__(self, **kwargs):
        self.wire_items = []
        self.turns_items = []
        self.span_active_type = "chained"
        super().__init__(**kwargs)
        self._bind_events()
        self.load_data({})

    def build_content(self):
        self._build_motor_section()
        self._build_diagram_section()
        self._build_coil_section()

    def _build_motor_section(self):
        section = fh.make_section("MOTOR SETTINGS")
        row = BoxLayout(
            orientation="horizontal",
            spacing=dp(3),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 2),
        )

        slots_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.22)
        slots_col.add_widget(fh.make_label("Slots:"))
        self.all_slots_input = fh.make_input(input_filter="int")
        self.all_slots_input.text = "60"
        slots_col.add_widget(self.all_slots_input)

        poles_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.22)
        poles_col.add_widget(fh.make_label("Poles:"))
        self.poles_spinner = fh.make_spinner("4", ("2", "4", "6"))
        poles_col.add_widget(self.poles_spinner)

        speed_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.56)
        speed_col.add_widget(fh.make_label("Speed:"))
        self.speed_value_label = Label(
            text="---",
            font_size="12sp",
            bold=True,
            color=Theme.TEXT_SECONDARY,
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT),
            halign="center",
            valign="middle",
        )
        speed_col.add_widget(self.speed_value_label)

        row.add_widget(slots_col)
        row.add_widget(poles_col)
        row.add_widget(speed_col)
        section.add_widget(row)
        section.height = dp(44)
        self.content.add_widget(section)

    def _build_diagram_section(self):
        section = fh.make_section("DIAGRAM SETTINGS")

        row_winding = BoxLayout(
            orientation="horizontal",
            spacing=dp(3),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 2),
        )
        winding_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=1)
        winding_col.add_widget(fh.make_label("Winding:"))
        self.layer_spinner = fh.make_spinner("Two Layer", ("Two Layer", "Single Layer"))
        winding_col.add_widget(self.layer_spinner)
        row_winding.add_widget(winding_col)
        section.add_widget(row_winding)

        row_spans = BoxLayout(
            orientation="horizontal",
            spacing=dp(4),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 6),
        )

        chained_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.5)
        chained_col.add_widget(fh.make_label("Span Chained:"))
        chained_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(2),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + 4),
        )
        self.chained_span_btn = button_manager.create_icon_text_button(
            text="Chain",
            icon_name="span_chained",
            mode="toggle",
            is_active=True,
            group="wizard_span_mode",
            active_style="success",
            inactive_style="primary",
            height=FORM_INPUT_HEIGHT + 2,
            width=64,
            icon_size=14,
            font_size="10sp",
            on_press=lambda _b: self._on_span_btn_click("chained"),
            scope="wizard_motor_step",
        )
        chained_row.add_widget(self.chained_span_btn)
        self.chained_span_input = fh.make_input(input_filter="int")
        self.chained_span_input.size_hint_x = 1
        self.chained_span_input.bind(focus=self._on_chained_span_focus)
        chained_row.add_widget(self.chained_span_input)
        chained_col.add_widget(chained_row)

        concentric_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.5)
        concentric_col.add_widget(fh.make_label("Span Concentric:"))
        concentric_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(2),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + 4),
        )
        self.concentric_span_btn = button_manager.create_icon_text_button(
            text="Conc",
            icon_name="span_concentric",
            mode="toggle",
            is_active=False,
            group="wizard_span_mode",
            active_style="success",
            inactive_style="primary",
            height=FORM_INPUT_HEIGHT + 2,
            width=64,
            icon_size=14,
            font_size="10sp",
            on_press=lambda _b: self._on_span_btn_click("concentric"),
            scope="wizard_motor_step",
        )
        concentric_row.add_widget(self.concentric_span_btn)
        self.concentric_span_input = fh.make_input(input_filter="int", disabled=True)
        self.concentric_span_input.size_hint_x = 1
        self.concentric_span_input.bind(focus=self._on_concentric_span_focus)
        concentric_row.add_widget(self.concentric_span_input)
        concentric_col.add_widget(concentric_row)

        row_spans.add_widget(chained_col)
        row_spans.add_widget(concentric_col)
        section.add_widget(row_spans)
        section.height = dp(92)
        self.content.add_widget(section)

    def _build_coil_section(self):
        section = fh.make_section("COIL SPECIFICATIONS")
        coil_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(6),
            size_hint_y=None,
            height=dp(200),
        )

        left = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_x=0.5)
        left.add_widget(
            Label(
                text="WIRE GAUGE (mm)",
                font_size="10sp",
                bold=True,
                color=Theme.TEXT_SECONDARY,
                size_hint_y=None,
                height=dp(FORM_LABEL_HEIGHT),
            )
        )
        wire_scroll = ScrollView(size_hint_y=None, height=dp(105))
        self.wire_container = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_y=None)
        self.wire_container.bind(minimum_height=self.wire_container.setter("height"))
        wire_scroll.add_widget(self.wire_container)
        left.add_widget(wire_scroll)

        left.add_widget(
            button_manager.create_icon_text_button(
                text="Add Wire",
                icon_name="add_wire",
                style="primary",
                height=26,
                icon_size=16,
                font_size="11sp",
                on_press=lambda _x: self.add_wire_item(),
                scope="wizard_motor_step",
            )
        )

        self.wire_sum_input = TextInput(
            text="0.00 mm",
            font_size="10sp",
            disabled=True,
            background_color=Theme.INPUT_DISABLED_BG,
            foreground_color=Theme.TEXT_SECONDARY,
            halign="center",
            size_hint_y=None,
            height=dp(22),
        )
        left.add_widget(self.wire_sum_input)

        right = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_x=0.5)
        right.add_widget(
            Label(
                text="NUMBER OF TURNS",
                font_size="10sp",
                bold=True,
                color=Theme.TEXT_SECONDARY,
                size_hint_y=None,
                height=dp(FORM_LABEL_HEIGHT),
            )
        )
        turns_scroll = ScrollView(size_hint_y=None, height=dp(105))
        self.turns_container = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_y=None)
        self.turns_container.bind(minimum_height=self.turns_container.setter("height"))
        turns_scroll.add_widget(self.turns_container)
        right.add_widget(turns_scroll)

        right.add_widget(
            button_manager.create_icon_text_button(
                text="Add Turns",
                icon_name="add_turns",
                style="primary",
                height=26,
                icon_size=16,
                font_size="11sp",
                on_press=lambda _x: self.add_turns_item(),
                scope="wizard_motor_step",
            )
        )

        self.turns_sum_input = TextInput(
            text="0 turns",
            font_size="10sp",
            disabled=True,
            background_color=Theme.INPUT_DISABLED_BG,
            foreground_color=Theme.TEXT_SECONDARY,
            halign="center",
            size_hint_y=None,
            height=dp(22),
        )
        right.add_widget(self.turns_sum_input)

        coil_row.add_widget(left)
        coil_row.add_widget(right)
        section.add_widget(coil_row)
        section.height = dp(235)
        self.content.add_widget(section)

    def add_wire_item(self, instance=None, value=None, focus_new=True):
        fh.add_wire_item(self, instance, value, focus_new)

    def add_turns_item(self, instance=None, value=None, focus_new=True):
        fh.add_turns_item(self, instance, value, focus_new)

    def update_wire_sum(self):
        fh.update_wire_sum(self)

    def update_turns_sum(self):
        fh.update_turns_sum(self)

    def update_speed_display(self, *args):
        fh.update_speed_display(self, *args)

    def update_span_state(self):
        fh.update_span_state(self)

    def _on_span_btn_click(self, span_type):
        self.span_active_type = span_type
        fh.update_span_state(self)

    def _on_chained_span_focus(self, _instance, focused):
        if not focused:
            fh.recompute_other_span(self, "chained")

    def _on_concentric_span_focus(self, _instance, focused):
        if not focused:
            fh.recompute_other_span(self, "concentric")

    def _bind_events(self):
        self.poles_spinner.bind(text=lambda _s, _t: self._on_poles_change())
        self.layer_spinner.bind(text=lambda _s, _t: self.update_span_state())

    def _on_poles_change(self):
        self.update_speed_display()
        fh.recompute_other_span(self, self.span_active_type)

    def validate(self):
        ok = True
        slots = 0
        poles = 0
        try:
            slots = int(self.all_slots_input.text.strip())
            if slots < 6:
                raise ValueError
            self.all_slots_input.background_color = Theme.INPUT_BG
        except Exception:
            self.all_slots_input.background_color = Theme.INPUT_ERROR_BG
            ok = False

        try:
            poles = int(self.poles_spinner.text.strip())
            if poles <= 0:
                raise ValueError
        except Exception:
            ok = False

        if slots > 0 and poles > 0 and slots % poles != 0:
            self.all_slots_input.background_color = Theme.INPUT_ERROR_BG
            ok = False

        wire_ok, wire_has = self._check_rows(self.wire_items)
        if not (wire_ok and wire_has):
            ok = False

        turns_ok, turns_has = self._check_rows(self.turns_items)
        if not (turns_ok and turns_has):
            ok = False

        return ok

    @staticmethod
    def _check_rows(rows):
        is_valid = True
        has_value = False
        for row in rows:
            for child in row.children:
                if isinstance(child, TextInput):
                    if child.text.strip():
                        child.background_color = Theme.INPUT_BG
                        has_value = True
                    else:
                        child.background_color = Theme.INPUT_ERROR_BG
                        is_valid = False
        return is_valid, has_value

    def get_data(self):
        wire_gauges = []
        for row in self.wire_items:
            for child in row.children:
                if isinstance(child, TextInput) and child.text.strip():
                    wire_gauges.append(child.text.strip())

        turns_counts = []
        for row in self.turns_items:
            for child in row.children:
                if isinstance(child, TextInput) and child.text.strip():
                    turns_counts.append(child.text.strip())

        winding_type = (
            "two_layer" if self.layer_spinner.text == "Two Layer" else "single_layer"
        )
        try:
            all_slots_value = int(self.all_slots_input.text.strip())
        except Exception:
            all_slots_value = 60
        try:
            poles_value = int(self.poles_spinner.text.strip())
        except Exception:
            poles_value = 4

        active_pattern = "lap"
        if winding_type == "two_layer":
            active_pattern = "lap" if self.span_active_type == "chained" else "concentric"
            try:
                chained_value = int(self.chained_span_input.text.strip() or "11")
            except Exception:
                chained_value = 11
            try:
                concentric_value = int(self.concentric_span_input.text.strip() or "9")
            except Exception:
                concentric_value = 9
        else:
            chained_value = 0
            concentric_value = 0

        return {
            "winding_type": winding_type,
            "active_pattern": active_pattern,
            "wire_gauges": wire_gauges,
            "turns_counts": turns_counts,
            "all_slots": all_slots_value,
            "poles": poles_value,
            "coil_span_chained": chained_value,
            "coil_span_concentric": concentric_value,
        }

    def load_data(self, data):
        self.all_slots_input.text = str(data.get("all_slots", 60))
        self.poles_spinner.text = str(data.get("poles", 4))

        wt = data.get("winding_type", "two_layer")
        self.layer_spinner.text = "Single Layer" if wt == "single_layer" else "Two Layer"

        self.chained_span_input.text = str(data.get("coil_span_chained", "11"))
        self.concentric_span_input.text = str(data.get("coil_span_concentric", "9"))

        ap = data.get("active_pattern", "lap")
        self.span_active_type = "concentric" if ap == "concentric" else "chained"

        self._clear_dynamic_rows()
        for w in data.get("wire_gauges", []) or ["1"]:
            self.add_wire_item(value=w, focus_new=False)
        for t in data.get("turns_counts", []) or ["1"]:
            self.add_turns_item(value=t, focus_new=False)

        self.update_wire_sum()
        self.update_turns_sum()
        self.update_speed_display()
        self.update_span_state()

    def _clear_dynamic_rows(self):
        for row in list(self.wire_items):
            if row in self.wire_container.children:
                self.wire_container.remove_widget(row)
        self.wire_items = []
        for row in list(self.turns_items):
            if row in self.turns_container.children:
                self.turns_container.remove_widget(row)
        self.turns_items = []


class PaperStepPage(BaseWizardStep):
    title = "PAPER"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.load_data({})

    def build_content(self):
        section = fh.make_section("PAPER")
        row = BoxLayout(
            orientation="horizontal",
            spacing=dp(3),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 2),
        )

        paper_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.50)
        paper_col.add_widget(fh.make_label("Paper:"))
        self.paper_spinner = fh.make_spinner(
            "A4",
            ("A0", "A1", "A2", "A3", "A4", "A5", "Letter", "Legal", "Tabloid"),
        )
        paper_col.add_widget(self.paper_spinner)

        orient_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.50)
        orient_col.add_widget(fh.make_label("Orient:"))
        self.orient_spinner = fh.make_spinner("Landscape", ("Portrait", "Landscape"))
        orient_col.add_widget(self.orient_spinner)

        row.add_widget(paper_col)
        row.add_widget(orient_col)
        section.add_widget(row)
        section.height = dp(44)
        self.content.add_widget(section)

    def _do_physical(self):
        if self.on_physical:
            self.on_physical(self)

    def validate(self):
        return bool(self.paper_spinner.text and self.orient_spinner.text)

    def get_data(self):
        return {
            "paper_size": self.paper_spinner.text,
            "orientation": self.orient_spinner.text,
        }

    def load_data(self, data):
        self.paper_spinner.text = data.get("paper_size", "A4")
        self.orient_spinner.text = data.get("orientation", "Landscape")


class PhysicalStepPage(BaseWizardStep):
    title = "PHYSICAL"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.load_data({})

    def build_content(self):
        section = fh.make_section("PHYSICAL")
        row = BoxLayout(
            orientation="horizontal",
            spacing=dp(3),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 2),
        )

        slot_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.33)
        slot_col.add_widget(fh.make_label("Slot Length (mm):"))
        self.slot_length_input = fh.make_input(input_filter="int")
        slot_col.add_widget(self.slot_length_input)

        core_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.33)
        core_col.add_widget(fh.make_label("Core Diameter (mm):"))
        self.core_diameter_input = fh.make_input(input_filter="int")
        core_col.add_widget(self.core_diameter_input)

        unit_col = BoxLayout(orientation="vertical", spacing=dp(1), size_hint_x=0.34)
        unit_col.add_widget(fh.make_label("Unit:"))
        self.unit_spinner = fh.make_spinner(DEFAULT_UNIT, UNIT_OPTIONS)
        unit_col.add_widget(self.unit_spinner)

        row.add_widget(slot_col)
        row.add_widget(core_col)
        row.add_widget(unit_col)
        section.add_widget(row)
        section.height = dp(44)
        self.content.add_widget(section)

    def validate(self):
        slot = self.slot_length_input.text.strip()
        core = self.core_diameter_input.text.strip()
        if not slot and not core:
            return True

        ok = True
        for inp, val in ((self.slot_length_input, slot), (self.core_diameter_input, core)):
            if val:
                try:
                    if int(val) <= 0:
                        raise ValueError
                    inp.background_color = Theme.INPUT_BG
                except Exception:
                    inp.background_color = Theme.INPUT_ERROR_BG
                    ok = False
            else:
                inp.background_color = Theme.INPUT_ERROR_BG
                ok = False
        return ok

    def get_data(self):
        try:
            slot = int(self.slot_length_input.text.strip() or "0")
        except Exception:
            slot = 0
        try:
            core = int(self.core_diameter_input.text.strip() or "0")
        except Exception:
            core = 0
        return {
            "slot_length": slot,
            "core_diameter": core,
            "unit": self.unit_spinner.text,
        }

    def load_data(self, data):
        self.slot_length_input.text = str(data.get("slot_length", ""))
        self.core_diameter_input.text = str(data.get("core_diameter", ""))
        self.unit_spinner.text = data.get("unit", DEFAULT_UNIT)


class SaveStepPage(BaseWizardStep):
    title = "SAVE PROJECT"

    def __init__(self, open_mode=False, **kwargs):
        self.open_mode = open_mode
        if open_mode:
            self.title = "OPEN PROJECT"
        self.current_browse_path = None
        self.selected_file_name = None
        super().__init__(**kwargs)
        self.load_data({})
        if self.open_mode:
            self._apply_auto_select(self.path_input.text.strip())
        self._refresh_file_list()

    def build_content(self):
        self.content.add_widget(self._build_path_section())
        self.content.add_widget(self._build_file_browser_section())
        self.content.add_widget(self._build_info_label())

    def _build_path_section(self):
        section = fh.make_section("PROJECT LOCATION")

        path_row = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 4),
        )
        path_row.add_widget(fh.make_label("Path:"))

        path_input_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(4),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT),
        )
        self.path_input = fh.make_input("")
        self.path_input.size_hint_x = 1
        self.path_input.bind(on_text_validate=lambda _i: self._refresh_file_list())
        path_input_row.add_widget(self.path_input)

        for icon_name, label_txt, fn in (
            ("go", "Go", self._go_to_path),
            ("home", "Home", self._go_home),
            ("set_default", "Set Default", self._set_default),
        ):
            path_input_row.add_widget(
                button_manager.create_icon_button(
                    icon_name=icon_name,
                    text=label_txt,
                    style="primary",
                    size=(34, FORM_INPUT_HEIGHT),
                    on_press=lambda _x, cb=fn: cb(),
                    scope="wizard_save_step",
                )
            )

        path_row.add_widget(path_input_row)
        section.add_widget(path_row)

        name_row = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint_y=None,
            height=dp(FORM_INPUT_HEIGHT + FORM_LABEL_HEIGHT + 4),
        )
        name_row.add_widget(fh.make_label("File Name:"))
        self.filename_input = fh.make_input("project.json")
        name_row.add_widget(self.filename_input)
        section.add_widget(name_row)

        section.height = dp(96)
        return section

    def _build_file_browser_section(self):
        section = fh.make_section("BROWSE FILES")
        nav = BoxLayout(
            orientation="horizontal",
            spacing=dp(6),
            size_hint_y=None,
            height=dp(36),
        )
        nav.add_widget(
            button_manager.create_icon_text_button(
                text="Back",
                icon_name="back",
                style="neutral",
                height=34,
                icon_size=16,
                font_size=Theme.FONT_SMALL,
                on_press=lambda _x: self._go_back(),
                scope="wizard_save_step",
            )
        )
        nav.add_widget(
            button_manager.create_icon_text_button(
                text="New Folder",
                icon_name="new_folder",
                style="primary",
                height=34,
                icon_size=16,
                font_size=Theme.FONT_SMALL,
                on_press=lambda _x: self._new_folder(),
                scope="wizard_save_step",
            )
        )
        section.add_widget(nav)

        scroll = ScrollView(size_hint_y=None, height=dp(180))
        self.file_list = GridLayout(
            cols=1,
            spacing=dp(3),
            size_hint_y=None,
            padding=[dp(2), dp(2), dp(2), dp(2)],
        )
        self.file_list.bind(minimum_height=self.file_list.setter("height"))
        scroll.add_widget(self.file_list)
        section.add_widget(scroll)
        section.height = dp(264)
        return section

    def _build_info_label(self):
        info_text = (
            "Click a folder to navigate, or a .json file to open it."
            if self.open_mode
            else "Navigate to the save location. The project will be saved as a folder containing the .json file."
        )
        info = Label(
            text=info_text,
            font_size=Theme.FONT_SMALL,
            color=Theme.TEXT_MUTED,
            size_hint_y=None,
            height=dp(28),
            halign="center",
            valign="middle",
        )
        info.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        return info

    def _apply_auto_select(self, path):
        auto_file = find_valid_project_json(path)
        if auto_file:
            self.selected_file_name = auto_file
            self.filename_input.text = auto_file
        else:
            self.selected_file_name = None
            if self.open_mode:
                self.filename_input.text = ""

    def _refresh_file_list(self):
        if not hasattr(self, "file_list") or self.file_list is None:
            return
        button_manager.clear_scope("wizard_save_list")
        self.file_list.clear_widgets()

        path = self.path_input.text.strip() if hasattr(self, "path_input") else ""
        if not path or not os.path.isdir(path):
            self.file_list.add_widget(
                Label(
                    text="[ Invalid path ]",
                    font_size=Theme.FONT_BODY,
                    color=Theme.ERROR_TEXT,
                    size_hint_y=None,
                    height=dp(32),
                    halign="center",
                    valign="middle",
                )
            )
            return

        self.current_browse_path = path
        try:
            items = os.listdir(path)
        except Exception as exc:
            self.file_list.add_widget(
                Label(
                    text=f"Cannot read folder: {exc}",
                    font_size=Theme.FONT_SMALL,
                    color=Theme.ERROR_TEXT,
                    size_hint_y=None,
                    height=dp(32),
                )
            )
            return

        content_indent = populate_folder_headers(
            self.file_list,
            path,
            on_navigate_parent=lambda p: self._navigate_to(p, auto_select=False),
            on_refresh_current=self._refresh_file_list,
            scope="wizard_save_list",
            row_height=32,
        )

        dirs = sorted(
            [d for d in items if os.path.isdir(os.path.join(path, d))],
            key=str.lower,
        )
        files = sorted(
            [f for f in items if os.path.isfile(os.path.join(path, f)) and f.endswith(".json")],
            key=str.lower,
        )

        for d in dirs:
            full = os.path.join(path, d)
            btn = button_manager.create_list_button(
                text=f"[DIR] {d}/",
                icon_name="open",
                style="list_item_dir",
                height=32,
                on_press=lambda _x, p=full: self._navigate_to(p, auto_select=True),
                scope="wizard_save_list",
            )
            add_indented_row(self.file_list, btn, indent_dp=content_indent, row_height_dp=dp(32))

        for f in files:
            full = os.path.join(path, f)
            is_sel = f == self.selected_file_name
            btn = button_manager.create_list_button(
                text=f"[JSON] {f}",
                icon_name="save",
                style="list_item_selected" if is_sel else "list_item",
                height=32,
                on_press=lambda _x, fp=full, fn=f: self._select_file(fp, fn),
                scope="wizard_save_list",
            )
            add_indented_row(self.file_list, btn, indent_dp=content_indent, row_height_dp=dp(32))

        if not dirs and not files:
            empty_lbl = Label(
                text="[ Empty folder ]",
                font_size=Theme.FONT_SMALL,
                color=Theme.TEXT_MUTED,
                size_hint_y=None,
                height=dp(30),
                halign="center",
                valign="middle",
            )
            add_indented_row(self.file_list, empty_lbl, indent_dp=content_indent, row_height_dp=dp(30))

    def _navigate_to(self, path, auto_select=True):
        if os.path.isdir(path):
            self.path_input.text = path
            if auto_select:
                self._apply_auto_select(path)
            else:
                self.selected_file_name = None
                if self.open_mode:
                    self.filename_input.text = ""
            self._refresh_file_list()

    def _go_back(self):
        cur = self.current_browse_path or self.path_input.text.strip()
        if not cur:
            return
        norm = os.path.normpath(cur)
        parent = os.path.dirname(norm)
        if parent and parent != norm and os.path.isdir(parent):
            self._navigate_to(parent, auto_select=False)

    def _new_folder(self):
        base = self.current_browse_path or self.path_input.text.strip()
        if not base or not os.path.isdir(base):
            show_error("Invalid path", 2)
            return

        def _submit(name, _prompt_form):
            if not name:
                show_error("Enter folder name", 2)
                return False
            try:
                os.makedirs(os.path.join(base, name), exist_ok=True)
                self._refresh_file_list()
                show_success("Folder created: " + name, 2)
                return True
            except Exception as exc:
                show_error("Failed: " + str(exc), 2)
                return False

        form_manager.open_prompt(
            title="NEW FOLDER",
            label="Folder name:",
            confirm_text="Create",
            icon="new_folder",
            on_submit=_submit,
        )

    def _select_file(self, full_path, filename):
        self.path_input.text = os.path.dirname(full_path)
        self.selected_file_name = filename
        self.filename_input.text = filename
        self._refresh_file_list()

    def _go_to_path(self):
        path = self.path_input.text.strip()
        if not path or not os.path.isdir(path):
            show_error("Path does not exist", 2)
            return
        self._navigate_to(path, auto_select=True)

    def _go_home(self):
        home = json_manager.get_default_directory()
        if not home or not os.path.isdir(home):
            for p in (
                "/storage/emulated/0/Documents",
                os.path.expanduser("~/Documents"),
                os.getcwd(),
            ):
                if os.path.isdir(p):
                    home = p
                    break
        if home:
            self._navigate_to(home, auto_select=self.open_mode)

    def _set_default(self):
        path = self.path_input.text.strip()
        if path and os.path.isdir(path):
            json_manager.set_default_directory(path)
            show_success("Default: " + os.path.basename(path), 2)
        else:
            show_error("Invalid path", 2)

    def build_footer_actions(self):
        if self.open_mode:
            actions = []
            if not self.is_first_page:
                actions.append(
                    FormAction(
                        text="Back",
                        icon="back",
                        style="neutral",
                        close_on_press=False,
                        on_press=lambda _f: self._do_back(),
                    )
                )
            actions.append(
                FormAction(
                    text="Open",
                    icon="open",
                    style="success",
                    close_on_press=False,
                    on_press=lambda _f: self._do_open(),
                )
            )
            actions.append(
                FormAction(
                    text="Cancel",
                    icon="cancel",
                    style="danger",
                    close_on_press=False,
                    on_press=lambda _f: self._do_cancel(),
                )
            )
            return actions
        return super().build_footer_actions()

    def validate(self):
        ok = True
        path = self.path_input.text.strip()
        if not path or not os.path.isdir(path):
            self.path_input.background_color = Theme.INPUT_ERROR_BG
            ok = False
        else:
            self.path_input.background_color = Theme.INPUT_BG

        name = self.filename_input.text.strip()
        if not name or not name.endswith(".json"):
            self.filename_input.background_color = Theme.INPUT_ERROR_BG
            ok = False
        else:
            full = os.path.join(path, name) if path else ""
            if self.open_mode and not os.path.exists(full):
                self.filename_input.background_color = Theme.INPUT_ERROR_BG
                ok = False
            else:
                self.filename_input.background_color = Theme.INPUT_BG
        return ok

    def get_data(self):
        path = self.path_input.text.strip()
        name = self.filename_input.text.strip()
        return {
            "save_path": path,
            "save_filename": name,
            "full_path": os.path.join(path, name) if path and name else "",
        }

    def load_data(self, data):
        default_dir = json_manager.get_default_directory() or ""
        if not default_dir or not os.path.isdir(default_dir):
            for p in (
                "/storage/emulated/0/Documents",
                os.path.expanduser("~/Documents"),
                os.getcwd(),
            ):
                if os.path.isdir(p):
                    default_dir = p
                    break
        self.path_input.text = data.get("save_path", default_dir)
        self.filename_input.text = data.get("save_filename", "project.json")

    def set_default_filename(self, project_name, power, poles):
        try:
            speed = 6000 // int(poles)
        except Exception:
            speed = 0
        name = str(project_name).strip().replace(" ", "_") if project_name else "project"
        pw = str(power).strip() if power else "0"
        self.filename_input.text = f"{name}_{pw}kw_{speed}rpm.json"
