from collections.abc import Callable
from typing import Protocol

from model.shortcut import Shortcut, ShortcutItem


class Shortcuts(Protocol):
    def get(self, key: Shortcut.Key) -> ShortcutItem | None: ...


class View(Protocol):
    def on_press(self, callback: Callable[[Shortcut.Key], None]) -> None: ...


class ShortcutsController:
    """Provides shortcut collection and executes the shortcut assigned to a pressed key."""

    def __init__(self, view: View, shortcuts: Shortcuts) -> None:
        self._shortcuts = shortcuts

        view.on_press(self.press)

    def press(self, key: Shortcut.Key) -> None:
        item = self._shortcuts.get(key)
        if item:
            item.shortcut().execute()
