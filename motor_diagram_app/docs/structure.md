Project Structure - v0.1.5

motor_diagram_app/
    main.py
    version.py
    TODO.md
    README.md
    config.json
    forms_state.json

    assets/
        icons/
            main/
            menu/
            zoom/
            connection/
            conflict/
            app_info/
            docs/
            setup/
            file_ops/
            common/
            misc/
        zarin.png
        app_icon.png
        lap.png
        triangle.png
        concentric.png

    app/                                  (application bootstrapper only)
        __init__.py
        main_app.py

    services/                             (all platform & persistence services)
        __init__.py
        diagram_service.py
        connection_service.py
        edit_mode_service.py
        mode_coordinator.py
        status_service.py
        draft_service.py
        json_manager.py
        docs_manager.py
        debug_logger.py
        exporters/
            __init__.py
            vector_exporter.py
        importers/
            __init__.py
            base_importer.py
            importer_registry.py
            svg_importer.py
            dxf_importer.py
            pdf_importer.py
            raster_importer.py

    main/                                 (main 3-pane workspace)
        __init__.py
        main_form.py
        action_bar.py
        drow_bar.py
        tool_bar.py
        comment_bar.py
        tool_tabs/
            __init__.py
            host.py
            registry.py
            action_dispatcher.py
            zoom_tab.py
            connection_tab.py
            edit_tab.py

    forms/                                (unified FormBuilder dialogs & forms)
        __init__.py
        form_launcher.py
        project_wizard_form.py
        wizard_steps.py
        form_helpers.py
        main_menu_form.py
        toolbox_form.py
        app_info_form.py
        docs_viewer_form.py
        changelog_viewer_form.py
        motor_info_form.py
        draw_style_form.py
        coils_per_pole_form.py
        comments_form.py
        conflict_form.py
        open_save_form.py
        export_form.py
        import_form.py
        jm_setup_form.py
        log_manager_form.py
        coming_soon_form.py

    backends/
        __init__.py
        base.py
        vector_backend.py
        null_backend.py

    core/
        __init__.py
        base_diagram_core.py
        view_transform.py
        connection/                       (6-module Port-Based Netlist Engine)
            __init__.py
            models.py
            graph.py
            operations.py
            selection.py
            renderer.py
            layer.py
        rendering/
            __init__.py
            layer_stack.py
            spatial_hash.py
            canvas_backend.py

    diagrams/
        __init__.py
        base/
            __init__.py
            diagram_base.py
            zoom_controller.py
            touch_handler.py
            layer_renderer.py
            drawing_layer.py
        motor_common/
            __init__.py
            base_diagram.py
            diagram_cutting.py
            diagram_edit_mode.py
            diagram_labels.py
            diagram_table.py
            diagram_connection.py
        single_layer/
            __init__.py
            single_layer.py
        two_layer/
            __init__.py
            two_layer.py
        patterns/
            __init__.py
            base_pattern.py
            lap_pattern.py
            triangle_pattern.py
            concentric_pattern.py
            registry.py

    ui/
        __init__.py
        form_builder.py
        button_manager.py
        notifications.py
        components.py
        icon_button.py

    utils/
        __init__.py
        errors.py
        constants/
            __init__.py
            paper.py
            colors.py
            layout.py
            patterns.py
            connection.py
            form_fields.py
            export.py
        theme/
            __init__.py
            theme.py
            color_palette.py
            button_theme.py
            dialog_theme.py
            icon_paths.py

    docs/
        index.json
        todo.md
        structure.md
        features.md
        architecture.md
        credits.md
        icon_list.md
        changelog/
            v0.0.1.md ... v0.1.5.md

    logs/

Project Folder Layout (per user project)

    project_name/
        project_name.json
        data/
            diagram (encrypted PNG, no extension)
            diagram.hash (MD5 of content)
