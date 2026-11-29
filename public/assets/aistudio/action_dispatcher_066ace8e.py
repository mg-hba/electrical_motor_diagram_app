from typing import Callable, Dict


class _ActionDispatcher:
    def __init__(self):
        self._handlers: Dict[str, Callable] = {}

    def register(self, action_key: str, handler: Callable):
        self._handlers[action_key] = handler

    def dispatch(self, action_key: str, host):
        handler = self._handlers.get(action_key)
        if callable(handler):
            return handler(host)
        return None


ActionDispatcher = _ActionDispatcher()


def register_action(action_key: str):
    def _decorator(fn: Callable):
        ActionDispatcher.register(action_key, fn)
        return fn

    return _decorator
