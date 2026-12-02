# Motor Winding Diagram

Version 0.1.5

A Kivy-based application for drawing 3-phase motor winding diagrams.

## Features

- Two Layer and Single Layer windings
- Three coil patterns: Lap, Triangle, Concentric
- Connection Mode powered by a Port-Based Netlist engine (`core/connection/`)
- Box Select, Drag & Drop, Pencil with 2-button & 3-button conflict resolution
- 3-Pane Main Workspace with docked ToolBar & compact synced Toolbox Forms
- Unified FormBuilder (`forms/`) & consolidated `services/` architecture
- Mutually exclusive interactive diagram toggles
- Export: SVG, PDF, PNG, JPG, EPS, DXF
- Icon-based UI (PNG with text fallback)
- App Info with docs-driven content

## Installation

    pip install -r requirements.txt
    python main.py

## Project Structure

See `docs/structure.md` for full structure.

## License

All rights reserved — Zarin Tile Factory