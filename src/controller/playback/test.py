import unittest
from unittest.mock import Mock

from model.midi_file import MidiFile
from model.playback import LoadFailedError, PlayerError

from .root import Feedback, Playback, PlaybackController, View


# IA Code
class TestPlaybackController(unittest.TestCase):
    def setUp(self) -> None:
        self._view = Mock(spec=View)
        self._feedback = Mock(spec=Feedback)
        self._playback = Mock(spec=Playback)

        self._file = Mock(spec=MidiFile)
        self._file.path.return_value = 'song.mid'

        self._controller = PlaybackController(
            self._view, self._feedback, self._playback
        )

    def test_registers_the_playback_callbacks(self) -> None:
        self._view.on_load.assert_called_once_with(self._controller.load)
        self._view.on_play.assert_called_once_with(self._controller.play)
        self._view.on_pause.assert_called_once_with(self._controller.pause)
        self._view.on_stop.assert_called_once_with(self._controller.stop)

    def test_load_passes_the_file_to_playback(self) -> None:
        self._controller.load(self._file)
        self._playback.load.assert_called_once_with(self._file)
        self._feedback.show_error.assert_not_called()

    def test_failed_load_shows_error(self) -> None:
        self._playback.load.side_effect = LoadFailedError('song.mid')
        self._controller.load(self._file)
        self._feedback.show_error.assert_called_once()

    def test_play_starts_playback(self) -> None:
        self._controller.play()
        self._playback.play.assert_called_once_with()
        self._feedback.show_error.assert_not_called()

    def test_failed_play_shows_error(self) -> None:
        self._playback.play.side_effect = PlayerError()
        self._controller.play()
        self._feedback.show_error.assert_called_once()

    def test_pause_pauses_playback(self) -> None:
        self._controller.pause()
        self._playback.pause.assert_called_once_with()
        self._feedback.show_error.assert_not_called()

    def test_failed_pause_shows_error(self) -> None:
        self._playback.pause.side_effect = PlayerError()
        self._controller.pause()
        self._feedback.show_error.assert_called_once()

    def test_stop_stops_playback(self) -> None:
        self._controller.stop()
        self._playback.stop.assert_called_once_with()
        self._feedback.show_error.assert_not_called()

    def test_failed_stop_shows_error(self) -> None:
        self._playback.stop.side_effect = PlayerError()
        self._controller.stop()
        self._feedback.show_error.assert_called_once()

    def test_playback_controls_do_not_reload_the_file(self) -> None:
        self._controller.load(self._file)
        self._controller.play()
        self._controller.pause()
        self._controller.play()
        self._controller.stop()
        self._playback.load.assert_called_once_with(self._file)


if __name__ == '__main__':
    unittest.main()
