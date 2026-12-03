import unittest
from unittest.mock import Mock

from model.midi_file import MidiFile
from model.music import MusicTimeline
from model.playback import LoadFailedError, PlayerError

from .root import Feedback, Playback, PlaybackController, View


# IA Code
class TestPlaybackController(unittest.TestCase):
    def setUp(self) -> None:
        self._view = Mock(spec=View)
        self._feedback = Mock(spec=Feedback)
        self._playback = Mock(spec=Playback)
        self._creator = Mock(return_value=self._playback)
        self._music = Mock(spec_set=MusicTimeline)
        self._music_creator = Mock(return_value=self._playback)

        self._file = Mock(spec=MidiFile)
        self._file.path.return_value = 'song.mid'

        self._controller = PlaybackController(
            self._view,
            self._feedback,
            self._creator,
            music_creator=self._music_creator,
        )

    def test_registers_the_playback_callbacks(self) -> None:
        self._view.on_load.assert_called_once_with(self._controller.load)
        self._view.on_play.assert_called_once_with(self._controller.play)
        self._view.on_pause.assert_called_once_with(self._controller.pause)
        self._view.on_stop.assert_called_once_with(self._controller.stop)

    def test_load_creates_playback_for_the_given_file(self) -> None:
        self._controller.load(self._file)
        self._creator.assert_called_once_with(self._file)
        self._feedback.show_error.assert_not_called()

    def test_load_music_creates_playback_for_the_given_timeline(self) -> None:
        self._controller.load_music(self._music)
        self._music_creator.assert_called_once_with(self._music)

    def test_loading_music_releases_the_previous_playback(self) -> None:
        self._controller.load(self._file)
        self._controller.load_music(self._music)

        self._playback.close.assert_called_once()

    def test_loading_new_music_closes_a_fluid_synth_playback(self) -> None:
        playback = Mock(spec=Playback)
        self._music_creator.return_value = playback
        self._controller.load_music(self._music)

        self._controller.load_music(self._music)

        playback.close.assert_called_once()
        playback.stop.assert_not_called()

    def test_load_music_reports_unconfigured_fluid_synth(self) -> None:
        controller = PlaybackController(self._view, self._feedback, self._creator)

        controller.load_music(self._music)

        self._feedback.show_error.assert_called_once()

    def test_load_music_reports_initialization_failure(self) -> None:
        self._music_creator.side_effect = FileNotFoundError('soundfont.sf2')

        self._controller.load_music(self._music)

        self._feedback.show_error.assert_called_once()
        self._controller.play()
        self._playback.play.assert_not_called()

    def test_failed_load_shows_error(self) -> None:
        self._creator.side_effect = LoadFailedError('song.mid')
        self._controller.load(self._file)
        self._feedback.show_error.assert_called_once()

    def test_play_starts_playback(self) -> None:
        self._controller.load(self._file)
        self._controller.play()
        self._playback.play.assert_called_once_with()
        self._feedback.show_error.assert_not_called()

    def test_failed_play_shows_error(self) -> None:
        self._controller.load(self._file)
        self._playback.play.side_effect = PlayerError()
        self._controller.play()
        self._feedback.show_error.assert_called_once()

    def test_pause_pauses_playback(self) -> None:
        self._controller.load(self._file)
        self._controller.pause()
        self._playback.pause.assert_called_once_with()
        self._feedback.show_error.assert_not_called()

    def test_failed_pause_shows_error(self) -> None:
        self._controller.load(self._file)
        self._playback.pause.side_effect = PlayerError()
        self._controller.pause()
        self._feedback.show_error.assert_called_once()

    def test_stop_stops_playback(self) -> None:
        self._controller.load(self._file)
        self._controller.stop()
        self._playback.stop.assert_called_once_with()
        self._feedback.show_error.assert_not_called()

    def test_failed_stop_shows_error(self) -> None:
        self._controller.load(self._file)
        self._playback.stop.side_effect = PlayerError()
        self._controller.stop()
        self._feedback.show_error.assert_called_once()

    def test_play_without_a_loaded_file_shows_error(self) -> None:
        self._controller.play()
        self._feedback.show_error.assert_called_once()

    def test_pause_without_a_loaded_file_shows_error(self) -> None:
        self._controller.pause()
        self._feedback.show_error.assert_called_once()

    def test_stop_without_a_loaded_file_shows_error(self) -> None:
        self._controller.stop()
        self._feedback.show_error.assert_called_once()

    def test_playback_controls_do_not_reload_the_file(self) -> None:
        self._controller.load(self._file)
        self._controller.play()
        self._controller.pause()
        self._controller.play()
        self._controller.stop()
        self._creator.assert_called_once_with(self._file)

    def test_play_cannot_restart_the_previous_file_after_a_failed_load(self) -> None:
        self._controller.load(self._file)

        new_file = Mock(spec=MidiFile)
        new_file.path.return_value = 'other.mid'
        self._creator.side_effect = LoadFailedError('other.mid')
        self._controller.load(new_file)
        self._controller.play()

        self._playback.play.assert_not_called()


if __name__ == '__main__':
    unittest.main()
