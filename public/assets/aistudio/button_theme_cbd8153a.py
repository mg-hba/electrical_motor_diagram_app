class ButtonTheme:
    """Rounded button visual tokens: bg, fg, border, border_width, hover_bg, radius."""

    TYPES = {
        "primary": {
            "bg": (0.15, 0.45, 0.78, 1.0),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.08, 0.30, 0.56, 1.0),
            "border_width": 1.5,
            "hover_bg": (0.11, 0.38, 0.68, 1.0),
            "radius": 14,
        },
        "success": {
            "bg": (0.16, 0.56, 0.30, 1.0),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.09, 0.38, 0.18, 1.0),
            "border_width": 1.5,
            "hover_bg": (0.12, 0.47, 0.24, 1.0),
            "radius": 14,
        },
        "danger": {
            "bg": (0.74, 0.23, 0.24, 1.0),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.52, 0.12, 0.14, 1.0),
            "border_width": 1.5,
            "hover_bg": (0.63, 0.18, 0.19, 1.0),
            "radius": 14,
        },
        "warning": {
            "bg": (0.88, 0.48, 0.10, 1.0),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.68, 0.34, 0.05, 1.0),
            "border_width": 1.5,
            "hover_bg": (0.78, 0.41, 0.08, 1.0),
            "radius": 14,
        },
        "neutral": {
            "bg": (0.45, 0.49, 0.54, 1.0),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.31, 0.35, 0.39, 1.0),
            "border_width": 1.5,
            "hover_bg": (0.37, 0.41, 0.46, 1.0),
            "radius": 14,
        },
        "toggle_on": {
            "bg": (0.16, 0.62, 0.32, 1.0),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.98, 0.78, 0.12, 1.0),
            "border_width": 2.5,
            "hover_bg": (0.13, 0.53, 0.27, 1.0),
            "radius": 14,
        },
        "toggle_off": {
            "bg": (0.84, 0.87, 0.91, 1.0),
            "fg": (0.18, 0.24, 0.32, 1.0),
            "border": (0.64, 0.70, 0.78, 1.0),
            "border_width": 1.2,
            "hover_bg": (0.76, 0.80, 0.86, 1.0),
            "radius": 14,
        },
        "header_action": {
            "bg": (1.0, 1.0, 1.0, 0.18),
            "fg": (1.0, 1.0, 1.0, 1.0),
            "border": (1.0, 1.0, 1.0, 0.35),
            "border_width": 1.2,
            "hover_bg": (1.0, 1.0, 1.0, 0.32),
            "radius": 11,
        },
        "header_close": {
            "bg": (0.80, 0.20, 0.22, 0.95),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.60, 0.10, 0.12, 1.0),
            "border_width": 1.2,
            "hover_bg": (0.90, 0.24, 0.26, 1.0),
            "radius": 11,
        },
        "header_minimize": {
            "bg": (0.90, 0.68, 0.12, 0.95),
            "fg": (1.00, 1.00, 1.00, 1.0),
            "border": (0.70, 0.50, 0.06, 1.0),
            "border_width": 1.2,
            "hover_bg": (0.96, 0.74, 0.18, 1.0),
            "radius": 11,
        },
        "disabled": {
            "bg": (0.82, 0.84, 0.87, 1.0),
            "fg": (0.52, 0.55, 0.60, 1.0),
            "border": (0.70, 0.73, 0.77, 1.0),
            "border_width": 1.0,
            "hover_bg": (0.82, 0.84, 0.87, 1.0),
            "radius": 14,
        },
    }

    @classmethod
    def get_style(cls, button_type="primary"):
        return cls.TYPES.get(button_type, cls.TYPES["primary"])

    @classmethod
    def get_bg(cls, button_type="primary"):
        return cls.get_style(button_type)["bg"]

    @classmethod
    def get_fg(cls, button_type="primary"):
        return cls.get_style(button_type)["fg"]

    @classmethod
    def get_hover_bg(cls, button_type="primary"):
        return cls.get_style(button_type)["hover_bg"]

    @classmethod
    def get_radius(cls, button_type="primary"):
        return cls.get_style(button_type).get("radius", 14)
