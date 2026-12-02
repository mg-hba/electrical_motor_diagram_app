Architecture - v0.1.5

Layered Structure

main.py (entry point)

- app/                                  (application bootstrapper only)
  - main_app.py                         (MotorWindingApp entry coordinator)

- services/                             (all background application & persistence services)
  - diagram_service.py                  (widget creation, draw/reset/rotate, zoom, diagnostics)
  - connection_service.py               (connection session, conflict modal routing & wire ops)
  - edit_mode_service.py                (Edit Diagram shift lifecycle)
  - mode_coordinator.py                 (mutually exclusive toggles & tab/form sync)
  - status_service.py                   (MainForm subtitle & comment_bar updates)
  - draft_service.py                    (wizard/settings shared project draft builder)
  - json_manager.py                     (central config & v0.1.5 project data manager)
  - docs_manager.py                     (changelog & documentation loader)
  - debug_logger.py                     (structured runtime logger)
  - exporters/                          (vector_exporter.py)
  - importers/                          (importer_registry & format importers)

- main/                                 (MainWorkspace 3-pane UI)
  - main_form.py                        (MainWorkspace, MainBodyStack, CenterGripBar, MainPaneWrapper)
  - action_bar.py                       (quick actions + minimized form dock)
  - drow_bar.py                         (ToolBar + VerticalSplitter + clipped diagram container)
  - tool_bar.py                         (tabbed palette host)
  - comment_bar.py                      (bottom status bar)
  - tool_tabs/                          (docked vertical & floating compact tool views)
    - host.py
    - registry.py
    - action_dispatcher.py
    - zoom_tab.py
    - connection_tab.py
    - edit_tab.py

- forms/                                (all dialogs, wizards, menus & toolbox forms via FormBuilder)
  - form_launcher.py                    (central orchestration)
  - project_wizard_form.py              (wizard & standalone pages with per-step geometry)
  - wizard_steps.py
  - form_helpers.py
  - main_menu_form.py
  - toolbox_form.py                     (Compact Zoom, Connection 7x2 Grid, and Edit Diagram forms)
  - app_info_form.py
  - docs_viewer_form.py
  - changelog_viewer_form.py
  - motor_info_form.py
  - draw_style_form.py
  - coils_per_pole_form.py
  - comments_form.py
  - conflict_form.py                    (2-button cross_node & 3-button cross_line resolution)
  - open_save_form.py
  - export_form.py
  - import_form.py
  - jm_setup_form.py
  - log_manager_form.py
  - coming_soon_form.py

- core/                                 (core domain & netlist logic)
  - base_diagram_core.py
  - view_transform.py
  - connection/                         (6-module Port-Based Netlist Engine)
    - models.py                         (ConnectionNode, WireLine, ConflictInfo, ConnectionMode)
    - graph.py                          (ConnectionGraph port indexing, BFS net, split, cleanup)
    - operations.py                     (Pull, Pencil, Connect, Crossing, Move, Shrink, Conflicts)
    - selection.py                      (SelectionState, HitTester, box_select)
    - renderer.py                       (Filled ■ source, hollow □ nodes, net stroke highlight)
    - layer.py                          (ConnectionLayer facade, Undo/Redo, v0.1.5 JSON I/O)
  - rendering/
    - layer_stack.py
    - spatial_hash.py
    - canvas_backend.py

- diagrams/                             (winding diagrams)
  - base/
    - diagram_base.py
    - zoom_controller.py
    - touch_handler.py
    - layer_renderer.py
    - drawing_layer.py
  - motor_common/
    - base_diagram.py
    - diagram_cutting.py
    - diagram_edit_mode.py
    - diagram_labels.py
    - diagram_table.py
    - diagram_connection.py
  - single_layer/
  - two_layer/
  - patterns/

- ui/                                   (core UI primitives & themes)
  - form_builder.py                     (FormWindow, FormManager, FormStateStore)
  - button_manager.py                   (AppButton, ButtonManager, toggle groups)
  - notifications.py
  - components.py
  - icon_button.py

- backends/                             (render backends)
  - base.py
  - vector_backend.py
  - null_backend.py

- utils/                                (helpers, themes & constants)
  - errors.py
  - constants/
  - theme/

Key Design Patterns

- Port-Based Netlist Addressing (`L_001=N_s_001b,N_001t` with `t/b/l/r` port occupancy)
- Unified Services Package (`services/`) separated from bootstrapper (`app/main_app.py`)
- Unified Form Architecture (`FormWindow` + `FormManager` + `FormStateStore`)
- Shared Tool Views supporting both narrow vertical ToolBar tabs and compact floating grid/strip Toolbox forms
- Per-Form & Per-Step Independent Geometry Persistence (`forms_state.json`)
- Stencil-Clipped 3-Pane MainWorkspace with Throttled Splitter Drag
- Net-wide Stroke Highlighting preserving R/U phase colors
