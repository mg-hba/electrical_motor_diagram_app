"""
================================================================================
File: exporters/__init__.py
Purpose: Exporters package initializer (lazy-loaded on demand).
Version: 0.1.4
================================================================================
"""

__all__ = ['VectorExporter', 'ExportDialog', 'build_export_dialog']


def __getattr__(name):
    if name == 'VectorExporter':
        from services.exporters.vector_exporter import VectorExporter
        return VectorExporter
    if name == 'ExportDialog':
        from forms.export_form import show_export_dialog
        return show_export_dialog
    if name == 'build_export_dialog':
        from forms.export_form import build_export_form
        return build_export_form
    raise AttributeError(f"module 'exporters' has no attribute {name!r}")
