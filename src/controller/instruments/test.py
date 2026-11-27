import unittest
from unittest.mock import MagicMock, Mock

from .root import Instruments, InstrumentsController, View


# IA Code
class TestInstrumentsController(unittest.TestCase):
    def setUp(self) -> None:
        self._view = Mock(spec=View)
        self._instruments = MagicMock(spec=Instruments)
        self._controller = InstrumentsController(self._view, self._instruments)

    def test_registers_instruments_as_load_callback(self) -> None:
        self._view.on_load.assert_called_once_with(self._controller.instruments)

    def test_returns_available_instruments_without_showing_error(self) -> None:
        self._instruments.__len__.return_value = 1
        self.assertIs(self._controller.instruments(), self._instruments)
        self._view.show_error.assert_not_called()

    def test_shows_error_and_returns_empty_instruments(self) -> None:
        self._instruments.__len__.return_value = 0
        self.assertIs(self._controller.instruments(), self._instruments)
        self._view.show_error.assert_called_once()


if __name__ == '__main__':
    unittest.main()
