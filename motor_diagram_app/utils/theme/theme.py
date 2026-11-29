class Theme:
    """Application-wide color, typography, input, divider, and panel tokens."""

    # ---- Backgrounds ----
    MAIN_BG = (0.90, 0.93, 0.96, 1.0)
    DIALOG_BG = (0.96, 0.97, 0.98, 1.0)
    CONTENT_BG = (1.00, 1.00, 1.00, 1.0)
    SECTION_BG = (0.93, 0.95, 0.97, 1.0)
    SECTION_ALT_BG = (0.89, 0.92, 0.96, 1.0)
    SECTION_ALT2_BG = (0.85, 0.89, 0.94, 1.0)
    OVERLAY_BG = (0.04, 0.08, 0.14, 0.45)

    # ---- Inputs ----
    INPUT_BG = (1.00, 1.00, 1.00, 1.0)
    INPUT_DISABLED_BG = (0.87, 0.89, 0.91, 1.0)
    INPUT_TEXT = (0.08, 0.10, 0.14, 1.0)
    INPUT_ERROR_BG = (1.00, 0.84, 0.84, 1.0)
    INPUT_BORDER = (0.72, 0.76, 0.82, 1.0)
    INPUT_BORDER_FOCUSED = (0.15, 0.45, 0.78, 1.0)

    # ---- Header ----
    HEADER_BG = (0.14, 0.34, 0.60, 1.0)
    HEADER_TEXT = (1.00, 1.00, 1.00, 1.0)
    HEADER_HEIGHT_DP = 56
    HEADER_HEIGHT_SMALL_DP = 32

    # ---- Text ----
    TEXT_PRIMARY = (0.10, 0.13, 0.18, 1.0)
    TEXT_SECONDARY = (0.16, 0.36, 0.58, 1.0)
    TEXT_MUTED = (0.42, 0.47, 0.54, 1.0)
    TEXT_DANGER = (0.76, 0.16, 0.18, 1.0)
    TEXT_SUCCESS = (0.12, 0.52, 0.26, 1.0)
    TEXT_WARNING = (0.82, 0.45, 0.08, 1.0)
    TEXT_DISABLED = (0.58, 0.61, 0.65, 1.0)

    # ---- Dividers ----
    DIVIDER_COLOR = (0.76, 0.80, 0.85, 1.0)
    SECTION_DIVIDER_COLOR = (0.84, 0.87, 0.91, 1.0)
    DIVIDER_HEIGHT_DP = 2
    DIVIDER_THICKNESS = 1

    # ---- Status ----
    ERROR_TEXT = (0.82, 0.14, 0.16, 1.0)
    SUCCESS_TEXT = (0.12, 0.56, 0.28, 1.0)
    WARNING_TEXT = (0.86, 0.48, 0.08, 1.0)
    INFO_TEXT = (0.15, 0.45, 0.78, 1.0)

    # ---- Fonts ----
    FONT_TITLE_16 = "16sp"
    FONT_COMMENT_12 = "12sp"
    FONT_HEADER = "15sp"
    FONT_TITLE = "14sp"
    FONT_BODY = "13sp"
    FONT_SMALL = "12sp"
    FONT_TINY = "11sp"
    FONT_TINY_EXTRA = "10sp"
    FONT_INFO_LANDSCAPE = "15sp"
    FONT_INFO_PORTRAIT = "13sp"

    # ---- Rounded corners & borders ----
    ROUNDED_RADIUS = [10]
    ROUNDED_RADIUS_SMALL = [6]
    ROUNDED_RADIUS_LARGE = [14]
    BORDER_COLOR = (0.75, 0.79, 0.84, 1.0)
    BORDER_WIDTH = 1
    FOCUS_BORDER_COLOR = (0.15, 0.45, 0.78, 1.0)
    FOCUS_BORDER_WIDTH = 2

    # ---- Panels ----
    PANEL_BG = (0.95, 0.96, 0.98, 0.98)
    PANEL_HEADER_BG = (0.14, 0.34, 0.60, 1.0)
    PANEL_HEADER_TEXT = (1.00, 1.00, 1.00, 1.0)

    # ---- Backward-compat aliases ----
    BUTTON_PRIMARY_BG = (0.15, 0.45, 0.78, 1.0)
    BUTTON_SUCCESS_BG = (0.16, 0.56, 0.30, 1.0)
    BUTTON_DANGER_BG = (0.74, 0.23, 0.24, 1.0)
    BUTTON_NEUTRAL_BG = (0.45, 0.49, 0.54, 1.0)
    BUTTON_TEXT = (1.00, 1.00, 1.00, 1.0)

    @staticmethod
    def refresh_from_config(json_manager):
        """Refresh theme tokens from json_manager config and propagate."""
        try:
            config = json_manager.config.get("window_settings", {})
            if "main_bg_color" in config:
                Theme.MAIN_BG = tuple(config["main_bg_color"])
            if "header_bg_color" in config:
                hdr = tuple(config["header_bg_color"])
                Theme.HEADER_BG = hdr
                Theme.PANEL_HEADER_BG = hdr
                from utils.theme.dialog_theme import DialogTheme
                DialogTheme.HEADER_BG = hdr
                DialogTheme.PANEL_HEADER_BG = hdr
            if "button_bg_color" in config:
                Theme.BUTTON_PRIMARY_BG = tuple(config["button_bg_color"])
            if "error_bg_color" in config:
                Theme.INPUT_ERROR_BG = tuple(config["error_bg_color"])
        except Exception:
            pass
