from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass
class TabDescriptor:
    tab_id: str
    title: str
    icon_name: str
    builder: Callable
    order: int = 100


class _TabRegistry:
    def __init__(self):
        self._tabs: Dict[str, TabDescriptor] = {}

    def register(self, descriptor: TabDescriptor):
        self._tabs[descriptor.tab_id] = descriptor

    def get_all(self) -> List[TabDescriptor]:
        return sorted(self._tabs.values(), key=lambda item: (item.order, item.title))

    def get(self, tab_id: str):
        return self._tabs.get(tab_id)


TabRegistry = _TabRegistry()


def register_tab(tab_id: str, title: str, icon_name: str, builder: Callable = None, order: int = 100):
    def _decorator(cls_or_fn):
        actual_builder = cls_or_fn if callable(cls_or_fn) else builder
        TabRegistry.register(
            TabDescriptor(
                tab_id=tab_id,
                title=title,
                icon_name=icon_name,
                builder=actual_builder,
                order=order,
            )
        )
        return cls_or_fn

    return _decorator
