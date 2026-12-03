import unittest
from unittest.mock import Mock

from model.instrument import Instrument
from model.note import Note, NoteId
from model.octave import Octave
from model.volume import Volume

from .control import NonPositiveDurationError, VoiceControl
from .root import Voice


# IA Code
class TestVoiceControl(unittest.TestCase):
    def setUp(self) -> None:
        self._instrument = Mock(spec=Instrument)
        self._voice = Mock(spec=Voice)
        self._voice.instrument.return_value = self._instrument
        self._voice.volume.return_value = Mock(spec=Volume)
        self._voice.octave.return_value = Mock(spec=Octave)
        self._control = VoiceControl(self._voice)

    def test_starts_at_time_zero_with_the_given_voice_and_instrument(self) -> None:
        self.assertEqual(self._control.time(), 0)
        self.assertIs(self._control.voice(), self._voice)
        self.assertIs(self._control.timeline().instruments().get(0), self._instrument)

    def test_consecutive_rests_add_their_durations(self) -> None:
        self._control.rest(2)
        self._control.rest(3)
        self.assertEqual(self._control.time(), 5)

    def test_rest_rejects_zero_duration(self) -> None:
        with self.assertRaises(NonPositiveDurationError):
            self._control.rest(0)

        self.assertEqual(self._control.time(), 0)

    def test_rest_rejects_negative_duration(self) -> None:
        with self.assertRaises(NonPositiveDurationError):
            self._control.rest(-1)

        self.assertEqual(self._control.time(), 0)

    def test_add_note_records_a_note_at_the_current_time_and_advances(self) -> None:
        self._control.rest(3)
        self._control.add_note(NoteId.C, 1)

        self.assertIsInstance(self._control.timeline().notes().get(3), Note)
        self.assertEqual(self._control.time(), 7.0)

    def test_add_note_rejects_zero_duration(self) -> None:
        with self.assertRaises(NonPositiveDurationError):
            self._control.add_note(NoteId.C, 0)

        self.assertEqual(self._control.time(), 0)

    def test_add_note_rejects_negative_duration(self) -> None:
        with self.assertRaises(NonPositiveDurationError):
            self._control.add_note(NoteId.C, -1)

        self.assertEqual(self._control.time(), 0)

    def test_add_instrument_changes_the_instrument_at_the_current_time(self) -> None:
        new_instrument = Mock(spec=Instrument)
        self._control.rest(2)
        self._control.add_instrument(new_instrument)

        instruments = self._control.timeline().instruments()
        self.assertIs(instruments.get(0), self._instrument)
        self.assertIs(instruments.get(2), new_instrument)
        self.assertEqual(self._control.time(), 2)

    def test_set_voice_replaces_the_current_voice(self) -> None:
        new_voice = Mock(spec=Voice)
        self._control.set_voice(new_voice)
        self.assertIs(self._control.voice(), new_voice)


if __name__ == '__main__':
    unittest.main()
