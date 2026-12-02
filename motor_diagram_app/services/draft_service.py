"""
================================================================================
File: forms/draft_service.py
Purpose: Manage temporary wizard draft file during project setup workflow.
Version: 0.1.4
================================================================================
"""

from datetime import datetime
import json
import os

from services.debug_logger import debug_logger


class DraftService:
    """Handles temporary project_draft.json persistence during wizard workflow."""

    DRAFTS_FOLDER = "drafts"
    DRAFT_FILENAME = "project_draft.json"

    def __init__(self, project_root):
        self.project_root = project_root
        self.drafts_dir = os.path.join(project_root, self.DRAFTS_FOLDER)
        self.draft_path = os.path.join(self.drafts_dir, self.DRAFT_FILENAME)

    def save(self, data, current_page=1):
        try:
            os.makedirs(self.drafts_dir, exist_ok=True)
            now = datetime.now().isoformat(timespec="seconds")
            existing = self.load() or {}
            created = existing.get("created_at", now)
            payload = {
                "created_at": created,
                "updated_at": now,
                "current_page": int(current_page),
                "data": dict(data),
            }
            with open(self.draft_path, "w", encoding="utf-8") as fp:
                json.dump(payload, fp, indent=4, ensure_ascii=False)
            debug_logger.log_config("DRAFT_SAVE", self.draft_path, f"page={current_page}")
            return True
        except Exception as exc:
            debug_logger.log_error("DRAFT_SAVE_FAIL", exc, "DraftService")
            return False

    def load(self):
        if not os.path.exists(self.draft_path):
            return None
        try:
            with open(self.draft_path, "r", encoding="utf-8") as fp:
                return json.load(fp)
        except Exception as exc:
            debug_logger.log_error("DRAFT_LOAD_FAIL", exc, "DraftService")
            return None

    def get_data(self):
        payload = self.load()
        if not payload:
            return {}
        return payload.get("data", {})

    def get_current_page(self):
        payload = self.load()
        if not payload:
            return 1
        return payload.get("current_page", 1)

    def delete(self):
        if os.path.exists(self.draft_path):
            try:
                os.remove(self.draft_path)
                debug_logger.log_config("DRAFT_DELETE", self.draft_path)
                return True
            except Exception as exc:
                debug_logger.log_error("DRAFT_DELETE_FAIL", exc, "DraftService")
                return False
        return True

    def exists(self):
        return os.path.exists(self.draft_path)

    def transfer_to_project(self, final_path):
        payload = self.load()
        if not payload:
            debug_logger.log_error("DRAFT_TRANSFER_NO_DRAFT", None, "DraftService")
            return False
        data = payload.get("data", {})
        if not data:
            debug_logger.log_error("DRAFT_TRANSFER_EMPTY", None, "DraftService")
            return False
        try:
            os.makedirs(os.path.dirname(final_path), exist_ok=True)
            with open(final_path, "w", encoding="utf-8") as fp:
                json.dump(data, fp, indent=4, ensure_ascii=False)
            debug_logger.log_config("DRAFT_TRANSFER", final_path)
            self.delete()
            return True
        except Exception as exc:
            debug_logger.log_error("DRAFT_TRANSFER_FAIL", exc, "DraftService")
            return False
