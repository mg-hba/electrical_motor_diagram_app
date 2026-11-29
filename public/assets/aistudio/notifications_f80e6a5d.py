from ui.dialog_manager import dialog_manager


class NotificationType:
    INFO = 'info'
    SUCCESS = 'success'
    WARNING = 'warning'
    ERROR = 'error'
    CONFIRM = 'confirm'


def show_info(message, duration=3, title=None):
    return dialog_manager.open_notification(
        message, notif_type=NotificationType.INFO, duration=duration, title=title
    )


def show_success(message, duration=2, title=None):
    return dialog_manager.open_notification(
        message, notif_type=NotificationType.SUCCESS, duration=duration, title=title
    )


def show_warning(message, duration=4, title=None):
    return dialog_manager.open_notification(
        message, notif_type=NotificationType.WARNING, duration=duration, title=title
    )


def show_error(message, duration=4, title=None):
    return dialog_manager.open_notification(
        message, notif_type=NotificationType.ERROR, duration=duration, title=title
    )


def show_confirm(message, on_confirm=None, on_cancel=None, title=None):
    return dialog_manager.open_confirm(
        message,
        on_confirm=on_confirm,
        on_cancel=on_cancel,
        title=title or 'CONFIRM',
    )
