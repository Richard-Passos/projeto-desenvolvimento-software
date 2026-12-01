import unittest
from unittest.mock import MagicMock, Mock

from model.instrument import InstrumentId
from model.voice import Voice

from .root import Action, SelectInstrument, View, VoiceCollection, VoicesController


# IA Code
class TestVoicesController(unittest.TestCase):
    def setUp(self) -> None:
        self._view = Mock(spec=View)
        self._set_up_voice_collection()
        self._set_up_view_callbacks()
        self._controller = VoicesController(self._view, self._voices)

    def _set_up_voice_collection(self) -> None:
        self._voices = MagicMock(spec=VoiceCollection)
        self._details = [Mock(spec=Voice), Mock(spec=Voice)]
        self._updated_voice = Mock(spec=Voice)

        self._voices.__len__.return_value = len(self._details)
        self._voices.__getitem__.side_effect = self._details.__getitem__

    def _set_up_view_callbacks(self) -> None:
        self._select_instrument: dict[int, SelectInstrument] = {}
        self._decrease_octave: dict[int, Action] = {}
        self._increase_octave: dict[int, Action] = {}
        self._decrease_volume: dict[int, Action] = {}
        self._increase_volume: dict[int, Action] = {}

        self._view.on_select_instrument.side_effect = (
            self._select_instrument.__setitem__
        )
        self._view.on_octave_decrease.side_effect = self._decrease_octave.__setitem__
        self._view.on_octave_increase.side_effect = self._increase_octave.__setitem__
        self._view.on_volume_decrease.side_effect = self._decrease_volume.__setitem__
        self._view.on_volume_increase.side_effect = self._increase_volume.__setitem__

    def test_initialization_sends_each_voice_to_view_by_index(self) -> None:
        self.assertEqual(self._view.set_voice.call_count, 2)
        self._view.set_voice.assert_any_call(0, self._details[0])
        self._view.set_voice.assert_any_call(1, self._details[1])

    def test_registers_each_callback_for_both_voice_indices(self) -> None:
        self.assertEqual(set(self._select_instrument), {0, 1})
        self.assertEqual(set(self._decrease_octave), {0, 1})
        self.assertEqual(set(self._increase_octave), {0, 1})
        self.assertEqual(set(self._decrease_volume), {0, 1})
        self.assertEqual(set(self._increase_volume), {0, 1})

    def test_select_instrument_sets_instrument_and_sends_updated_voice_to_view(
        self,
    ) -> None:
        self._details[1] = self._updated_voice

        instrument_id = Mock(spec=InstrumentId)
        self._select_instrument[1](instrument_id)

        self._voices.set_instrument.assert_called_once_with(1, instrument_id)
        self._view.set_voice.assert_called_with(1, self._updated_voice)

    def test_decrease_octave_lowers_octave_and_sends_updated_voice_to_view(
        self,
    ) -> None:
        self._details[0] = self._updated_voice

        self._decrease_octave[0]()

        self._voices.down_octave.assert_called_once_with(0)
        self._view.set_voice.assert_called_with(0, self._updated_voice)

    def test_increase_octave_raises_octave_and_sends_updated_voice_to_view(
        self,
    ) -> None:
        self._details[1] = self._updated_voice

        self._increase_octave[1]()

        self._voices.up_octave.assert_called_once_with(1)
        self._view.set_voice.assert_called_with(1, self._updated_voice)

    def test_decrease_volume_lowers_volume_and_sends_updated_voice_to_view(
        self,
    ) -> None:
        self._details[0] = self._updated_voice

        self._decrease_volume[0]()

        self._voices.decrease_volume.assert_called_once_with(0)
        self._view.set_voice.assert_called_with(0, self._updated_voice)

    def test_increase_volume_raises_volume_and_sends_updated_voice_to_view(
        self,
    ) -> None:
        self._details[1] = self._updated_voice

        self._increase_volume[1]()

        self._voices.increase_volume.assert_called_once_with(1)
        self._view.set_voice.assert_called_with(1, self._updated_voice)


if __name__ == '__main__':
    unittest.main()
