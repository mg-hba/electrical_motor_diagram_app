import os

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
ICONS_DIR = os.path.join(BASE_DIR, "assets", "icons")

ICON_SUBFOLDERS = (
    "main",
    "menu",
    "zoom",
    "connection",
    "conflict",
    "app_info",
    "docs",
    "setup",
    "file_ops",
    "common",
    "misc",
    "forms",
    "actions",
)


class IconPaths:
    """Resolve icon names or direct file paths to asset paths with caching."""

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

        if icon_name.lower().endswith((".png", ".svg")):
            direct = os.path.join(cls.BASE_DIR, icon_name)
            if os.path.exists(direct):
                cls._cache[icon_name] = direct
                return direct

        for ext in (".png", ".svg"):
            for sub in cls.SUBFOLDERS:
                path = os.path.join(cls.ICONS_DIR, sub, icon_name + ext)
                if os.path.exists(path):
                    cls._cache[icon_name] = path
                    return path
            root_path = os.path.join(cls.ICONS_DIR, icon_name + ext)
            if os.path.exists(root_path):
                cls._cache[icon_name] = root_path
                return root_path

        cls._cache[icon_name] = ""
        return ""

    @classmethod
    def icon_exists(cls, icon_name):
        return bool(cls.get_icon_path(icon_name))

    @classmethod
    def list_all_icons(cls):
        result = {}
        for sub in cls.SUBFOLDERS:
            folder = os.path.join(cls.ICONS_DIR, sub)
            if os.path.isdir(folder):
                icons = [
                    os.path.splitext(f)[0]
                    for f in os.listdir(folder)
                    if f.endswith((".png", ".svg"))
                ]
                result[sub] = sorted(icons)
        return result
