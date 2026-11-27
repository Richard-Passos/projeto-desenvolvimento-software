import unittest
from unittest.mock import Mock

from model.shortcut import Shortcut, ShortcutItem

from .root import Shortcuts, ShortcutsController, View


# IA Code
class TestShortcutsController(unittest.TestCase):
    def setUp(self) -> None:
        self._view = Mock(spec=View)
        self._key = Mock(spec=Shortcut.Key)
        self._shortcut = Mock(spec=Shortcut)
        self._shortcuts = Mock(spec=Shortcuts)
        self._controller = ShortcutsController(self._view, self._shortcuts)

    def test_registers_shortcuts_as_load_callback(self) -> None:
        self._view.on_load.assert_called_once_with(self._controller.shortcuts)

    def test_registers_press_as_key_press_callback(self) -> None:
        self._view.on_press.assert_called_once_with(self._controller.press)

    def test_returns_provided_shortcuts(self) -> None:
        self.assertIs(self._controller.shortcuts(), self._shortcuts)

    def test_executes_shortcut_assigned_to_pressed_key(self) -> None:
        item = Mock(spec=ShortcutItem)
        item.shortcut.return_value = self._shortcut
        self._shortcuts.get.return_value = item

        self._controller.press(self._key)

        self._shortcuts.get.assert_called_once_with(self._key)
        self._shortcut.execute.assert_called_once()

    def test_ignores_key_without_assigned_shortcut(self) -> None:
        self._shortcuts.get.return_value = None

        self._controller.press(self._key)

        self._shortcuts.get.assert_called_once_with(self._key)
        self._shortcut.execute.assert_not_called()


if __name__ == '__main__':
    unittest.main()
