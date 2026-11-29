"""
================================================================================
File: backends/__init__.py
Purpose: Render backends package initializer (lazy VectorBackend).
Version: 0.1.5
================================================================================
"""

from backends.base import RenderBackend
from backends.null_backend import NullBackend

__all__ = ['RenderBackend', 'VectorBackend', 'NullBackend']


def __getattr__(name):
    if name == 'VectorBackend':
        from backends.vector_backend import VectorBackend
        return VectorBackend
    raise AttributeError(f"module 'backends' has no attribute {name!r}")
