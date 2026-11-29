import os

from managers.json_manager import json_manager
from managers.debug_logger import debug_logger
from ui.dialog_host import DialogConfig, DialogHost, DialogType
from ui.dialog_manager import dialog_manager
from ui.notifications import show_error, show_success


def show_project_setup(main_app_callback=None, is_startup=False):
    try:
        project_root = os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        ))

        def on_finish(filepath, data):
            if main_app_callback:
                main_app_callback(filepath, data)

        def on_cancel():
            if is_startup:
                from kivy.clock import Clock
                from kivy.core.window import Window
                Clock.schedule_once(lambda dt: Window.close(), 0.05)

        return dialog_manager.open_dialog(
            DialogType.PROJECT_WIZARD,
            DialogConfig(
                title='PROJECT SETUP',
                icon='new_project',
                size_preset='wizard',
                auto_dismiss=False,
                allow_duplicate=False,
                payload={
                    'on_finish': on_finish,
                    'on_cancel': on_cancel,
                    'project_root': project_root,
                },
            ),
        )
    except Exception as e:
        show_error('Error opening wizard: ' + str(e), 3)
        debug_logger.log_error("SHOW_WIZARD_FAIL", e, "ProjectSetup")
        return None


def update_all_spinners():
    pass


def build_standalone_dialog(host: DialogHost):
    p = host.config.payload
    page_name = p.get('page_name', '')
    on_saved = p.get('on_saved')

    if page_name == "project":
        from dialogs.project_setup.page_project import PageProject
        page = PageProject()
    elif page_name == "motor":
        from dialogs.project_setup.page_motor import PageMotor
        page = PageMotor()
    elif page_name == "paper":
        from dialogs.project_setup.page_paper import PagePaper
        page = PagePaper()
    elif page_name == "physical":
        from dialogs.project_setup.page_physical import PagePhysical
        page = PagePhysical()
    else:
        return

    page.mode = "standalone"
    page.is_first_page = False
    page.is_last_page = False
    page.load_data(json_manager.project_data)

    def on_save(page_instance):
        if not page_instance.validate():
            show_error('Please fix highlighted fields', 2)
            return
        page_data = page_instance.get_data()
        for k, v in page_data.items():
            json_manager.project_data[k] = v
            if k in ('winding_type', 'coil_span_chained', 'coil_span_concentric'):
                json_manager.set_group_field(k, v)
        filepath = json_manager.current_project_file
        if filepath:
            json_manager.save_project_data(filepath, json_manager.project_data)
            show_success('Saved', 2)
        host.dismiss()
        if on_saved:
            on_saved()

    def on_cancel(_page_instance):
        host.dismiss()

    page.on_save = on_save
    page.on_cancel = on_cancel
    page.on_physical = None

    host.set_title(page.title)
    host.set_body_widget(page)
    host.set_footer_actions(page.build_footer_actions())


def open_standalone_page(app, page_name, on_saved=None):
    if not json_manager.project_data:
        show_error("Please load a project first", 3)
        return None

    try:
        return dialog_manager.open_dialog(
            DialogType.STANDALONE_PAGE,
            DialogConfig(
                title=page_name.upper(),
                icon='settings',
                size_preset='large',
                auto_dismiss=False,
                allow_duplicate=False,
                payload={
                    'app': app,
                    'page_name': page_name,
                    'on_saved': on_saved,
                },
            ),
        )
    except Exception as e:
        show_error('Error: ' + str(e), 3)
        return None
