Features - v0.1.5

Winding Diagrams

- Two Layer and Single Layer windings
- Three coil patterns: Lap, Triangle, Concentric
- Chained <-> Concentric conversion preserves first and second arms
- Lap <-> Triangle switching automatically shifts existing connection nodes & wires (`delta_y` sync)
- Coils are cut at x = 0.5 and x = all_slots + 0.5
- Grid range is 0.5 .. all_slots + 0.5
- Independent Chained / Concentric groups
- Two independent coil spans & automatic span recomputation
- Automatic speed calculation (6000 / Poles = RPM)
- 90-degree diagram rotation
- Edit Diagram mode (main and phase shift) with diamonds at x = -1

Connection Mode (Port-Based Netlist Architecture)

- Clean 6-module netlist engine (`core/connection/`: models, graph, operations, selection, renderer, layer)
- Unified `ConnectionNode` (`■` source `N_s_001`.. bottom-port-only vs `□` node `N_001`.. 4 ports t/b/l/r)
- Port-addressed lines (`L_001=N_s_001b,N_001t`) stored cleanly in v0.1.5 JSON schema
- Downward Pull branches from free bottom port on L/T-corners without error dialogs
- 2-button (`Connect` / `Delete`) dialog for `cross_node` collisions & 3-button (`Connect` / `Pass Over` / `Stop Before`) dialog for `cross_line` crossings (in both Pull and Pencil modes)
- Full-net stroke-width highlight preserves R (orange), U (purple), and unassigned (blue) colors
- Short-circuit protection (R + U cannot connect), Undo / Redo / Reset (30 levels), Box Select & Node Drag

Zoom and Pan

- Pinch zoom (2 fingers), single-finger pan, bounds auto-fit to 100x
- Anchored zoom, toggle zoom box, 4-level zoom history
- Docked Zoom tab + compact 1-row floating Zoom Tools form

Main Workspace & Form Architecture

- 3-pane workspace: ActionBar (top, max 25%), Layout/DrawBar (middle), CommentBar (bottom)
- Docked left ToolBar palette (max 20%) + compact floating Toolbox forms (1-row Zoom & Edit, 7x2 square-grid Connection)
- Unified FormBuilder engine (`forms/`) with per-form & per-step geometry persistence (`forms_state.json`)
- Unified `services/` package separated cleanly from `app/main_app.py`

Export, UI & Project Management

- 6 export formats (SVG, PDF, PNG, JPG, EPS, DXF) at 300 DPI with zarin.png logo
- App Info with 6 docs-driven categories and in-app changelog viewer
- JSON storage with multi-step project wizard & standalone settings pages
