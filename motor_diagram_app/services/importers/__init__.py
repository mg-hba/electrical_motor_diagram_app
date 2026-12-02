"""
================================================================================
File: importers/__init__.py
Purpose: Importers package initializer (lazy-loaded on demand).
Version: 0.1.5
================================================================================
"""

__all__ = ['ImporterRegistry', 'get_importer']


def __getattr__(name):
    if name in ('ImporterRegistry', 'get_importer'):
        from services.importers import importer_registry
        return getattr(importer_registry, name)
    raise AttributeError(f"module 'importers' has no attribute {name!r}")
