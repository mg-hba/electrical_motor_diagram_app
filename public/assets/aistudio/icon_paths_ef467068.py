import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ICONS_DIR = os.path.join(BASE_DIR, "assets", "icons")

ICON_SUBFOLDERS = (
    "main",
    "menu",
    "common",
    "forms",
    "actions",
)


class IconPaths:
    """Resolve icon names or direct PNG paths to existing files."""

    BASE_DIR = BASE_DIR
    ICONS_DIR = ICONS_DIR
    SUBFOLDERS = ICON_SUBFOLDERS
    _cache = {}

    @classmethod
    def clear_cache(cls):
        cls._cache.clear()

    @classmethod
    def get_icon_path(cls, icon_name):
        if not icon_name:
            return ""
        if icon_name in cls._cache:
            return cls._cache[icon_name]

        if os.path.isabs(icon_name) and os.path.exists(icon_name):
            cls._cache[icon_name] = icon_name
            return icon_name

        if icon_name.lower().endswith(".png"):
            direct = os.path.join(cls.BASE_DIR, icon_name)
            if os.path.exists(direct):
                cls._cache[icon_name] = direct
                return direct

        for sub in cls.SUBFOLDERS:
            candidate = os.path.join(cls.ICONS_DIR, sub, f"{icon_name}.png")
            if os.path.exists(candidate):
                cls._cache[icon_name] = candidate
                return candidate

        root_candidate = os.path.join(cls.ICONS_DIR, f"{icon_name}.png")
        if os.path.exists(root_candidate):
            cls._cache[icon_name] = root_candidate
            return root_candidate

        cls._cache[icon_name] = ""
        return ""

    @classmethod
    def icon_exists(cls, icon_name):
        return bool(cls.get_icon_path(icon_name))
