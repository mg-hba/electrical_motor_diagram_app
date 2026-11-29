"""
================================================================================
File: exporters/__init__.py
Purpose: Exporters package initializer (lazy-loaded on demand).
Version: 0.1.5
================================================================================
"""

__all__ = ['VectorExporter', 'ExportDialog', 'build_export_dialog']


def __getattr__(name):
    if name == 'VectorExporter':
        from exporters.vector_exporter import VectorExporter
        return VectorExporter
    if name in ('ExportDialog', 'build_export_dialog'):
        from exporters import export_dialog
        return getattr(export_dialog, name)
    raise AttributeError(f"module 'exporters' has no attribute {name!r}")
