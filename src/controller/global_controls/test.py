import unittest
from unittest.mock import Mock

from model.bpm import Bpm

from .root import GlobalControlsController, MusicControl, View


# IA Code
class TestGlobalControlsController(unittest.TestCase):
    def setUp(self) -> None:
        self._view = Mock(spec=View)
        self._control = Mock(spec=MusicControl)
        self._bpm = Mock(spec=Bpm)
        self._bpm.value.return_value = 140
        self._control.bpm.return_value = self._bpm

        self._controller = GlobalControlsController(self._view, self._control)

    def test_registers_decrease_and_increase_as_bpm_callbacks(self) -> None:
        self._view.on_bpm_decrease.assert_called_once_with(
            self._controller.decrease_bpm
        )
        self._view.on_bpm_increase.assert_called_once_with(
            self._controller.increase_bpm
        )

    def test_initialization_sends_current_bpm_to_view(self) -> None:
        self._control.bpm.assert_called_once_with()
        self._view.show_bpm.assert_called_once_with(140)

    def test_decrease_bpm_sends_updated_value_to_view(self) -> None:
        updated_bpm = Mock(spec=Bpm)
        updated_bpm.value.return_value = 130
        self._control.bpm.return_value = updated_bpm

        self._controller.decrease_bpm()

        self._control.decrease_bpm.assert_called_once_with()
        self._control.increase_bpm.assert_not_called()
        self._view.show_bpm.assert_called_with(130)
        self.assertEqual(self._view.show_bpm.call_count, 2)

    def test_increase_bpm_sends_updated_value_to_view(self) -> None:
        updated_bpm = Mock(spec=Bpm)
        updated_bpm.value.return_value = 150
        self._control.bpm.return_value = updated_bpm

        self._controller.increase_bpm()

        self._control.increase_bpm.assert_called_once_with()
        self._control.decrease_bpm.assert_not_called()
        self._view.show_bpm.assert_called_with(150)
        self.assertEqual(self._view.show_bpm.call_count, 2)


if __name__ == '__main__':
    unittest.main()
