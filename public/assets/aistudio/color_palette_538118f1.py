class ColorPalette:
    """Preset color palette for application and diagram elements."""

    BLACK = (0.0, 0.0, 0.0, 1.0)
    WHITE = (1.0, 1.0, 1.0, 1.0)
    RED = (1.0, 0.0, 0.0, 1.0)
    GREEN = (0.0, 0.6, 0.0, 1.0)
    BLUE = (0.2, 0.6, 0.85, 1.0)
    YELLOW = (1.0, 0.9, 0.0, 1.0)
    ORANGE = (1.0, 0.55, 0.0, 1.0)
    PURPLE = (0.6, 0.2, 0.8, 1.0)
    PINK = (1.0, 0.4, 0.7, 1.0)
    GRAY = (0.5, 0.5, 0.5, 1.0)

    # Phase colors
    PHASE_R = (1.0, 0.55, 0.0, 1.0)
    PHASE_U = (0.6, 0.2, 0.8, 1.0)
    PHASE_1 = (0.0, 0.0, 0.0, 1.0)
    PHASE_2 = (0.2, 0.6, 0.8, 1.0)
    PHASE_3 = (0.9, 0.2, 0.2, 1.0)

    # Connection colors
    WIRE_BASE = (0.1, 0.4, 0.9, 1.0)
    WIRE_SELECTED = (0.1, 0.8, 0.3, 1.0)
    WIRE_DELETE = (1.0, 0.0, 0.0, 1.0)
    JUNCTION = (0.9, 0.5, 0.0, 1.0)
    LINE_BASE = (0.1, 0.4, 0.9, 1.0)
    LINE_SELECTED = (0.1, 0.8, 0.3, 1.0)


def hex_to_rgba(hex_str, alpha=1.0):
    if not hex_str:
        return (0.0, 0.0, 0.0, alpha)
    hex_str = hex_str.strip().lstrip('#')
    if len(hex_str) == 3:
        hex_str = ''.join(c * 2 for c in hex_str)
    if len(hex_str) == 6:
        return (
            int(hex_str[0:2], 16) / 255.0,
            int(hex_str[2:4], 16) / 255.0,
            int(hex_str[4:6], 16) / 255.0,
            alpha,
        )
    if len(hex_str) == 8:
        return (
            int(hex_str[0:2], 16) / 255.0,
            int(hex_str[2:4], 16) / 255.0,
            int(hex_str[4:6], 16) / 255.0,
            int(hex_str[6:8], 16) / 255.0,
        )
    return (0.0, 0.0, 0.0, alpha)


def rgba_to_hex(rgba):
    if not rgba or len(rgba) < 3:
        return '#000000'
    r = int(round(max(0.0, min(1.0, rgba[0])) * 255))
    g = int(round(max(0.0, min(1.0, rgba[1])) * 255))
    b = int(round(max(0.0, min(1.0, rgba[2])) * 255))
    return '#{:02X}{:02X}{:02X}'.format(r, g, b)


def darken(rgba, factor=0.2):
    if not rgba or len(rgba) < 3:
        return rgba
    a = rgba[3] if len(rgba) > 3 else 1.0
    return (
        max(0.0, rgba[0] - factor),
        max(0.0, rgba[1] - factor),
        max(0.0, rgba[2] - factor),
        a,
    )


def lighten(rgba, factor=0.2):
    if not rgba or len(rgba) < 3:
        return rgba
    a = rgba[3] if len(rgba) > 3 else 1.0
    return (
        min(1.0, rgba[0] + factor),
        min(1.0, rgba[1] + factor),
        min(1.0, rgba[2] + factor),
        a,
    )


def with_alpha(rgba, alpha):
    if not rgba or len(rgba) < 3:
        return (0.0, 0.0, 0.0, alpha)
    return (rgba[0], rgba[1], rgba[2], alpha)
