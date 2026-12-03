import unittest
from unittest.mock import Mock, patch

from model.bpm import Bpm
from model.instrument import InstrumentId
from model.note import NoteId
from model.voice import VoiceControl

from .control import MusicControl
from .root import Music
from .timeline import MusicTimeline


# IA Code
class TestMusicControl(unittest.TestCase):
    def setUp(self) -> None:
        self._music = Mock(spec=Music)
        self._music.bpm.return_value = Mock(spec=Bpm)
        self._music.voices.return_value = [Mock()]
        self._control = MusicControl(self._music)
        self._control.add_voice()
        self._voice = self._control.voice_control()

    def test_bpm_returns_music_default(self) -> None:
        self.assertIs(self._control.bpm(), self._music.bpm.return_value)

    def test_voice_control_returns_selected_voice(self) -> None:
        self.assertIsInstance(self._voice, VoiceControl)

    def test_add_voice_cycles_through_original_voices(self) -> None:
        voices = [Mock(), Mock()]
        self._music.voices.return_value = voices
        control = MusicControl(self._music)

        control.add_voice()
        first = control.voice_control().voice()
        control.add_voice()
        second = control.voice_control().voice()
        control.add_voice()
        third = control.voice_control().voice()

        self.assertIs(first, voices[0])
        self.assertIs(second, voices[1])
        self.assertIs(third, voices[0])

    def test_rest_adds_rest_to_voice(self) -> None:
        rest = self.enterContext(patch.object(self._voice, 'rest'))
        self._control.rest(2)
        rest.assert_called_once_with(2)

    def test_add_note_adds_note_to_voice(self) -> None:
        note_id = next(iter(NoteId))
        add_note = self.enterContext(patch.object(self._voice, 'add_note'))
        self._control.add_note(note_id, 2)
        add_note.assert_called_once_with(note_id, 2)

    def test_redo_repeats_last_note(self) -> None:
        note_id = next(iter(NoteId))
        add_note = self.enterContext(patch.object(self._voice, 'add_note'))

        self._control.add_note(note_id, 2)
        add_note.reset_mock()
        self._control.redo()

        add_note.assert_called_once_with(note_id, 2)

    def test_redo_adds_default_rest_without_previous_action(self) -> None:
        rest = self.enterContext(patch.object(self._voice, 'rest'))
        self._control.redo()
        rest.assert_called_once_with(1)

    def test_redo_repeats_most_recent_note(self) -> None:
        first_note, second_note = list(NoteId)[:2]
        add_note = self.enterContext(patch.object(self._voice, 'add_note'))

        self._control.add_note(first_note, 2)
        self._control.add_note(second_note, 3)
        self._control.redo()

        self.assertEqual(add_note.call_args.args, (second_note, 3))

    def test_add_bpm_clears_previous_note_action(self) -> None:
        note_id = next(iter(NoteId))
        self.enterContext(patch.object(self._voice, 'add_note'))
        rest = self.enterContext(patch.object(self._voice, 'rest'))

        self._control.add_note(note_id, 2)
        self._control.add_bpm(Mock(spec=Bpm))
        self._control.redo()

        rest.assert_called_once_with(1)

    def test_add_instrument_updates_voice(self) -> None:
        add_instrument = self.enterContext(patch.object(self._voice, 'add_instrument'))

        self._control.add_instrument(InstrumentId.BRIGHT_ACOUSTIC_PIANO)

        instrument = add_instrument.call_args.args[0]
        self.assertEqual(
            instrument.id(),
            InstrumentId.BRIGHT_ACOUSTIC_PIANO,
        )

    def test_timeline_returns_music_timeline(self) -> None:
        self.assertIsInstance(self._control.timeline(), MusicTimeline)


if __name__ == '__main__':
    unittest.main()
