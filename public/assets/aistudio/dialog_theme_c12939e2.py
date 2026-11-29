class DialogTheme:
    """Centralized dialog and floating panel layout & color tokens."""

    # ---- Size presets (width_ratio, height_ratio or None for auto) ----
    SIZE_PRESETS = {
        'small': (0.82, 0.50),
        'compact': (0.88, 0.58),
        'default': (0.94, 0.85),
        'large': (0.96, 0.92),
        'wizard': (0.95, 0.62),
        'prompt': (0.78, 0.36),
        'conflict': (0.86, 0.44),
        'notification': (0.86, None),
    }

    DEFAULT_WIDTH_RATIO = 0.94
    DEFAULT_HEIGHT_RATIO = 0.85
    SMALL_WIDTH_RATIO = 0.82
    SMALL_HEIGHT_RATIO = 0.50
    LARGE_WIDTH_RATIO = 0.96
    LARGE_HEIGHT_RATIO = 0.92
    MIN_WIDTH_DP = 280
    MIN_HEIGHT_DP = 180

    # ---- Card & Backdrop ----
    OVERLAY_DIM = (0.04, 0.08, 0.14, 0.45)
    CARD_RADIUS = 10
    CARD_BORDER_COLOR = (0.14, 0.32, 0.56, 0.85)
    CARD_BORDER_WIDTH = 1.5

    # ---- Header ----
    HEADER_HEIGHT_DP = 44
    HEADER_PADDING = (10, 6, 10, 6)
    HEADER_SPACING_DP = 6
    HEADER_BG = (0.14, 0.34, 0.60, 1.0)
    HEADER_TEXT_COLOR = (1.0, 1.0, 1.0, 1.0)
    HEADER_FONT_SIZE = '14sp'
    HEADER_FONT_BOLD = True
    HEADER_ICON_SIZE_DP = 22
    HEADER_BUTTON_SIZE = (32, 30)
    HEADER_BUTTON_SPACING = 4

    # ---- Body ----
    BODY_BG = (0.96, 0.97, 0.98, 1.0)
    BODY_PADDING = (10, 8, 10, 8)
    BODY_SPACING_DP = 6

    # ---- Footer ----
    FOOTER_HEIGHT_DP = 56
    FOOTER_PADDING = (10, 6, 10, 6)
    FOOTER_SPACING_DP = 8
    FOOTER_BG = (0.92, 0.94, 0.96, 1.0)
    FOOTER_DIVIDER_COLOR = (0.80, 0.84, 0.89, 1.0)
    FOOTER_BUTTON_HEIGHT_DP = 42

    # ---- Section ----
    SECTION_PADDING = (8, 6, 8, 6)
    SECTION_SPACING_DP = 4
    SECTION_BG = (0.93, 0.95, 0.97, 1.0)
    SECTION_BORDER_COLOR = (0.82, 0.86, 0.91, 1.0)
    SECTION_TITLE_COLOR = (0.15, 0.35, 0.60, 1.0)
    SECTION_TITLE_FONT = '12sp'
    SECTION_TITLE_HEIGHT_DP = 22

    # ---- Standard header button types ----
    CLOSE_BUTTON_TYPE = 'header_close'
    MINIMIZE_BUTTON_TYPE = 'header_minimize'
    ACTION_BUTTON_TYPE = 'header_action'

    # ---- Notification presets ----
    NOTIFICATION_WIDTH_RATIO = 0.86
    NOTIFICATION_HEIGHT_DP = 210
    NOTIFICATION_HEADER_HEIGHT_DP = 42
    NOTIFICATION_BODY_PADDING = (16, 12, 16, 12)

    NOTIFICATION_THEMES = {
        'info': {
            'bg': (0.92, 0.95, 0.99, 1.0),
            'accent': (0.15, 0.45, 0.78, 1.0),
            'text_color': (0.12, 0.22, 0.38, 1.0),
            'title': 'INFORMATION',
            'icon': 'info',
            'button_style': 'primary',
        },
        'success': {
            'bg': (0.91, 0.97, 0.92, 1.0),
            'accent': (0.16, 0.56, 0.30, 1.0),
            'text_color': (0.10, 0.34, 0.18, 1.0),
            'title': 'SUCCESS',
            'icon': 'ok',
            'button_style': 'success',
        },
        'warning': {
            'bg': (0.99, 0.96, 0.89, 1.0),
            'accent': (0.86, 0.48, 0.10, 1.0),
            'text_color': (0.46, 0.28, 0.04, 1.0),
            'title': 'WARNING',
            'icon': 'info',
            'button_style': 'warning',
        },
        'error': {
            'bg': (0.99, 0.92, 0.92, 1.0),
            'accent': (0.74, 0.22, 0.22, 1.0),
            'text_color': (0.52, 0.12, 0.12, 1.0),
            'title': 'ERROR',
            'icon': 'cancel',
            'button_style': 'danger',
        },
        'confirm': {
            'bg': (0.94, 0.95, 0.98, 1.0),
            'accent': (0.20, 0.38, 0.66, 1.0),
            'text_color': (0.16, 0.22, 0.38, 1.0),
            'title': 'CONFIRM',
            'icon': 'info',
            'button_style': 'primary',
        },
    }

    # ---- Floating Panels ----
    PANEL_HEADER_HEIGHT_DP = 30
    PANEL_HEADER_BG = (0.14, 0.34, 0.60, 1.0)
    PANEL_BG = (0.95, 0.96, 0.98, 0.98)
    PANEL_BORDER_COLOR = (0.14, 0.34, 0.60, 0.85)
    PANEL_RADIUS = 8
    PANEL_BUTTON_SIZE = (24, 22)
    RESIZE_HANDLE_SIZE_DP = 22
    RESIZE_HANDLE_COLOR = (0.45, 0.50, 0.58, 0.7)
    DRAG_MIN_MOVE_DP = 5

    # ---- Popup background alias ----
    POPUP_BG_COLOR = OVERLAY_DIM

    @classmethod
    def get_size(cls, size_type='default'):
        return cls.SIZE_PRESETS.get(
            size_type, (cls.DEFAULT_WIDTH_RATIO, cls.DEFAULT_HEIGHT_RATIO)
        )

    @classmethod
    def get_notification_theme(cls, notif_type='info'):
        return cls.NOTIFICATION_THEMES.get(
            notif_type, cls.NOTIFICATION_THEMES['info']
        )
