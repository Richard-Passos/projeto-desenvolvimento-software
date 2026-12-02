import unittest
from unittest.mock import Mock

from model.command import music
from model.instrument import InstrumentId
from model.note import NoteId


# IA Code
class TestMusicCommands(unittest.TestCase):
    def setUp(self) -> None:
        self._handler = Mock(spec=music.MusicControl)

    def test_bpm_increase_command_increases_bpm(self) -> None:
        music.BpmIncreaseCommand(self._handler).execute()
        self._handler.increase_bpm.assert_called_once_with()

    def test_bpm_decrease_command_decreases_bpm(self) -> None:
        music.BpmDecreaseCommand(self._handler).execute()
        self._handler.decrease_bpm.assert_called_once_with()

    def test_instrument_add_command_forwards_the_instrument_id(self) -> None:
        music.InstrumentAddCommand(self._handler, InstrumentId.AGOGO).execute()
        self._handler.add_instrument.assert_called_once_with(InstrumentId.AGOGO)

    def test_instrument_shift_command_preserves_the_signed_amount(self) -> None:
        music.InstrumentShiftCommand(self._handler, -3).execute()
        self._handler.shift_instrument.assert_called_once_with(-3)

    def test_volume_double_command_doubles_the_volume(self) -> None:
        music.VolumeDoubleCommand(self._handler).execute()
        self._handler.double_volume.assert_called_once_with()

    def test_volume_halve_command_halves_the_volume(self) -> None:
        music.VolumeHalveCommand(self._handler).execute()
        self._handler.halve_volume.assert_called_once_with()

    def test_note_add_command_forwards_the_note_id_and_duration(self) -> None:
        music.NoteAddCommand(self._handler, NoteId.C, 4).execute()
        self._handler.add_note.assert_called_once_with(NoteId.C, 4)

    def test_octave_up_command_raises_the_octave(self) -> None:
        music.OctaveUpCommand(self._handler).execute()
        self._handler.up_octave.assert_called_once_with()

    def test_octave_down_command_lowers_the_octave(self) -> None:
        music.OctaveDownCommand(self._handler).execute()
        self._handler.down_octave.assert_called_once_with()

    def test_rest_command_forwards_the_duration(self) -> None:
        music.RestCommand(self._handler, 8).execute()
        self._handler.rest.assert_called_once_with(8)

    def test_redo_command_requests_redo(self) -> None:
        music.RedoCommand(self._handler).execute()
        self._handler.redo.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
