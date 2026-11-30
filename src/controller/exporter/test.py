import unittest
from unittest.mock import Mock

from model.path import Path

from .root import Copier, ExporterController, Feedback, View


# IA Code
class TestExporterController(unittest.TestCase):
    def setUp(self) -> None:
        self._view = Mock(spec=View)
        self._feedback = Mock(spec=Feedback)
        self._copier = Mock(spec=Copier)
        self._current = Mock(spec=Path)
        self._destiny = Mock(spec=Path)
        self._destiny.name.return_value = 'destiny.txt'

        self._controller = ExporterController(self._view, self._feedback, self._copier)

    def test_registers_export_as_the_export_callback(self) -> None:
        self._view.on_export_text.assert_called_once_with(self._controller.export)
        self._view.on_export_midi.assert_called_once_with(self._controller.export)

    def test_export_returns_true_and_shows_success_when_copy_works(self) -> None:
        self._copier.copy.return_value = True

        self.assertTrue(self._controller.export(self._current, self._destiny))
        self._copier.copy.assert_called_once_with(self._current, self._destiny)
        self._feedback.show_success.assert_called_once()
        self._feedback.show_error.assert_not_called()

    def test_export_returns_false_and_shows_error_when_copy_fails(self) -> None:
        self._copier.copy.return_value = False

        self.assertFalse(self._controller.export(self._current, self._destiny))
        self._copier.copy.assert_called_once()
        self._feedback.show_error.assert_called_once()
        self._feedback.show_success.assert_not_called()


if __name__ == '__main__':
    unittest.main()
