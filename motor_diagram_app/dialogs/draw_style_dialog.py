import os
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

from diagrams.patterns.registry import PatternRegistry
from managers.json_manager import json_manager
from ui.button_manager import button_manager
from ui.components import PatternRadioOption
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager
from utils.theme import Theme


def build_draw_style_dialog(form: FormWindow):
    on_apply_callback = form.config.payload.get("on_apply_callback")

    state = {
        "selected_pattern": json_manager.get_active_pattern(),
        "chained_span": str(json_manager.get_group_coil_span_chained()),
        "concentric_span": str(json_manager.get_group_coil_span_concentric()),
        "pattern_radios": {},
        "span_rows": {},
    }
    state["span_active_type"] = (
        "concentric" if state["selected_pattern"] == "concentric" else "chained"
    )

    def _get_coils_in_pole():
        pd = json_manager.project_data
        if pd:
            values = pd.get("coils_per_pole_values")
            if isinstance(values, list):
                filtered = [int(v) for v in values if v > 0]
                if filtered:
                    return sum(filtered) / len(filtered)
        try:
            all_slots = int(pd.get("all_slots", 60)) if pd else 60
            poles = int(pd.get("poles", 4)) if pd else 4
            return (all_slots / (3 * poles)) if poles > 0 else 1
        except Exception:
            return 1

    def _recompute_other_span(source):
        cpp = _get_coils_in_pole()
        if cpp <= 0:
            return
        try:
            if source == "chained":
                c_val = int(state["chained_span"]) - cpp + 1
                state["concentric_span"] = str(int(c_val))
                state["span_rows"]["concentric"]["input"].text = state["concentric_span"]
            else:
                ch_val = int(state["concentric_span"]) + cpp - 1
                state["chained_span"] = str(int(ch_val))
                state["span_rows"]["chained"]["input"].text = state["chained_span"]
        except Exception:
            pass

    def _on_span_select(span_id):
        state["span_active_type"] = span_id
        for sid, info in state["span_rows"].items():
            active = sid == span_id
            info["btn"].set_style("success" if active else "primary")
            info["input"].disabled = not active
            info["input"].background_color = (
                Theme.INPUT_BG if active else Theme.INPUT_DISABLED_BG
            )

    def _on_pattern_select(_group, pattern_id):
        if pattern_id is None:
            return
        state["selected_pattern"] = pattern_id
        for pid, opt in state["pattern_radios"].items():
            if pid != pattern_id:
                opt.set_active(False)
        _on_span_select("concentric" if pattern_id == "concentric" else "chained")

    form.add_section_title("Coil Pattern")
    groups, ungrouped = PatternRegistry.get_grouped()
    for _gid, group_data in groups.items():
        grp_lbl = Label(
            text=group_data["display"] + ":",
            font_size=Theme.FONT_SMALL,
            bold=True,
            color=Theme.TEXT_SECONDARY,
            size_hint_y=None,
            height=dp(22),
            halign="left",
            valign="middle",
        )
        grp_lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        form.body_container.add_widget(grp_lbl)
        for pattern_class in group_data["items"]:
            pid = pattern_class.pattern_id
            opt = PatternRadioOption(
                group_name="pattern",
                option_id=pid,
                label_text=pattern_class.display_name,
                icon_name=pid + ".png",
                on_select=_on_pattern_select,
                is_selected=(pid == state["selected_pattern"]),
            )
            state["pattern_radios"][pid] = opt
            form.body_container.add_widget(opt)

    for pattern_class in ungrouped:
        pid = pattern_class.pattern_id
        opt = PatternRadioOption(
            group_name="pattern",
            option_id=pid,
            label_text=pattern_class.display_name,
            icon_name=pid + ".png",
            on_select=_on_pattern_select,
            is_selected=(pid == state["selected_pattern"]),
        )
        state["pattern_radios"][pid] = opt
        form.body_container.add_widget(opt)

    form.add_section_title("Span")
    for sid, label, init_val, icon_name in [
        ("chained", "Chained", state["chained_span"], "span_chained"),
        ("concentric", "Concentric", state["concentric_span"], "span_concentric"),
    ]:
        row = BoxLayout(orientation="horizontal", spacing=dp(6), size_hint_y=None, height=dp(42))
        btn = button_manager.create_icon_text_button(
            text=label,
            icon_name=icon_name,
            style="primary",
            width=120,
            height=38,
            icon_size=18,
            font_size=Theme.FONT_SMALL,
            on_press=lambda _b, s=sid: _on_span_select(s),
            name=f"{form.form_id}_span_{sid}",
            scope=form.scope_id,
        )
        inp = TextInput(
            text=str(init_val),
            multiline=False,
            font_size=Theme.FONT_BODY,
            size_hint_x=1,
            input_filter="int",
            background_color=Theme.INPUT_BG,
            foreground_color=Theme.INPUT_TEXT,
        )

        def _on_focus(inst, focused, s=sid):
            if not focused and inst.text.strip():
                key = "chained_span" if s == "chained" else "concentric_span"
                state[key] = inst.text.strip()
                _recompute_other_span(s)

        inp.bind(focus=_on_focus)
        row.add_widget(btn)
        row.add_widget(inp)
        state["span_rows"][sid] = {"btn": btn, "input": inp}
        form.body_container.add_widget(row)

    def _open_coils_per_pole(_btn):
        filepath = json_manager.current_project_file
        if filepath and os.path.exists(filepath):
            json_manager.load_project_data(filepath)
        pd = json_manager.project_data
        if not pd:
            return
        try:
            all_slots = int(pd.get("all_slots", 60))
            poles = int(pd.get("poles", 4))
        except Exception:
            return
        from dialogs.coils_per_pole_dialog import show_coils_per_pole_dialog
        show_coils_per_pole_dialog(
            poles=poles,
            coils_per_phase=int((all_slots / 3) / 2),
            existing_values=json_manager.get_coils_per_pole_values(),
        )

    form.body_container.add_widget(
        button_manager.create_icon_text_button(
            text="Coils per Pole",
            icon_name="coils_per_pole",
            style="card_action",
            height=44,
            icon_size=22,
            font_size=Theme.FONT_TITLE,
            on_press=_open_coils_per_pole,
            name=f"{form.form_id}_coils_per_pole",
            scope=form.scope_id,
        )
    )

    _on_span_select(state["span_active_type"])

    def _apply(_f):
        json_manager.set_active_pattern(state["selected_pattern"])
        json_manager.update_project_field("active_pattern", state["selected_pattern"])
        try:
            v_ch = int(state["span_rows"]["chained"]["input"].text.strip())
            json_manager.set_group_coil_span_chained(v_ch)
            json_manager.update_project_field("coil_span_chained", v_ch)
        except Exception:
            pass
        try:
            v_co = int(state["span_rows"]["concentric"]["input"].text.strip())
            json_manager.set_group_coil_span_concentric(v_co)
            json_manager.update_project_field("coil_span_concentric", v_co)
        except Exception:
            pass
        if on_apply_callback:
            on_apply_callback()

    form.set_footer_actions(
        [
            FormAction(text="Cancel", icon="cancel", style="danger"),
            FormAction(text="Apply", icon="apply", style="success", on_press=_apply),
        ]
    )


def show_draw_style_dialog(on_apply_callback=None):
    return form_manager.open_form(
        FormType.DRAW_STYLE,
        FormConfig(
            title="DRAW STYLE",
            icon="draw_style",
            size_preset="default",
            scrollable_body=True,
            auto_dismiss=False,
            payload={"on_apply_callback": on_apply_callback},
        ),
    )
