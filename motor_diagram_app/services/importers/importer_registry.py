"""
================================================================================
File: importers/importer_registry.py
Purpose: Registry mapping file extensions to importers (lazy initialized).
Version: 0.1.5
================================================================================
"""


class ImporterRegistry:

    _importers = {}
    _initialized = False

    @classmethod
    def initialize(cls):
        if cls._initialized:
            return
        from services.importers.svg_importer import SvgImporter
        from services.importers.dxf_importer import DxfImporter
        from services.importers.pdf_importer import PdfImporter
        from services.importers.raster_importer import RasterImporter

        cls._importers = {}
        for imp_class in (SvgImporter, DxfImporter, PdfImporter, RasterImporter):
            imp = imp_class()
            for ext in imp.supported_formats():
                cls._importers[ext.lower()] = imp
        cls._initialized = True

    @classmethod
    def get(cls, extension):
        if not cls._initialized:
            cls.initialize()
        return cls._importers.get(extension.lower().lstrip('.'))

    @classmethod
    def all_extensions(cls):
        if not cls._initialized:
            cls.initialize()
        return list(cls._importers.keys())


def get_importer(extension):
    return ImporterRegistry.get(extension)
