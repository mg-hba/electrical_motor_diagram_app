"""
================================================================================
File: forms/changelog_viewer_form.py
Purpose: Version history list form.
Version: 0.1.4
================================================================================
"""

from ui.button_manager import button_manager
from ui.form_builder import FormAction, FormConfig, FormType, FormWindow, form_manager


def build_changelog_viewer_form(form: FormWindow):
    p = form.config.payload
    docs_manager = p.get("docs_manager")
    on_open_version = p.get("on_open_version")

    versions = docs_manager.get_versions() if docs_manager else []
    for v in versions:
        version_id = v.get("id", "")
        title = v.get("title", "")
        date = v.get("date", "")
        is_current = bool(v.get("current", False))
        fpath = v.get("file", "")

        label = f"{version_id} - {title}"
        if is_current:
            label += "  (current)"
        if date:
            label += f"  {date}"

        btn = button_manager.create_icon_text_button(
            text=label,
            icon_name="version_history",
            style="success" if is_current else "list_item",
            height=42,
            icon_size=20,
            font_size="12sp",
            align="left",
            bold=is_current,
            on_press=lambda _b, vid=version_id, fp=fpath: (
                on_open_version(vid, fp) if on_open_version else None
            ),
            name=f"changelog_{version_id}",
            scope=form.scope_id,
        )
        form.body_container.add_widget(btn)

    form.set_footer_actions(
        [
            FormAction(text="Back", icon="back", style="neutral"),
        ]
    )


def show_changelog_viewer(docs_manager, on_open_version=None, parent_form=None):
    return form_manager.open_form(
        FormType.CHANGELOG_VIEWER,
        FormConfig(
            title="VERSION HISTORY",
            icon="version_history",
            size_preset="default",
            scrollable_body=True,
            auto_dismiss=True,
            payload={
                "docs_manager": docs_manager,
                "on_open_version": on_open_version,
            },
        ),
        parent_form=parent_form,
    )
