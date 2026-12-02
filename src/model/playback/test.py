import unittest
from unittest.mock import Mock

from model.midi_file import MidiFile
from model.player.root import Player, PlayerError

from .root import LoadFailedError, Playback


# IA Code
class TestPlayback(unittest.TestCase):
    def setUp(self) -> None:
        self._player = Mock(spec_set=Player)
        self._player.busy.return_value = True
        self._playback = Playback(self._player)

    def _midi_file(self, path: str, duration: float) -> Mock:
        file = Mock(spec_set=MidiFile)
        file.path.return_value.full.return_value = path
        file.duration.return_value = duration
        return file

    def _start_playback(self) -> None:
        self._playback.load(self._midi_file('song.mid', 10.0))
        self._playback.play()

    def test_starts_stopped_with_zero_duration(self) -> None:
        self.assertTrue(self._playback.stopped())
        self.assertEqual(self._playback.duration(), 0.0)
        self._player.load.assert_not_called()

    def test_load_updates_duration_and_stops_playback(self) -> None:
        self._start_playback()
        file = self._midi_file('next.mid', 24.5)

        self._playback.load(file)

        self._player.load.assert_called_with('next.mid')
        self.assertEqual(self._playback.duration(), 24.5)
        self.assertTrue(self._playback.stopped())

    def test_failed_load_raises_load_failed_error_and_keeps_the_current_track(
        self,
    ) -> None:
        self._start_playback()
        self._player.load.side_effect = PlayerError()
        file = self._midi_file('invalid.mid', 20.0)

        with self.assertRaises(LoadFailedError):
            self._playback.load(file)

        self.assertEqual(self._playback.duration(), 10.0)
        self.assertTrue(self._playback.playing())
        file.duration.assert_not_called()

    def test_play_starts_the_player_only_once(self) -> None:
        self._playback.load(self._midi_file('song.mid', 10.0))

        self._playback.play()
        self._playback.play()

        self._player.play.assert_called_once_with()
        self._player.unpause.assert_not_called()
        self.assertTrue(self._playback.playing())

    def test_failed_play_keeps_playback_stopped(self) -> None:
        self._player.play.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.play()

        self.assertTrue(self._playback.stopped())

    def test_pause_does_nothing_when_stopped(self) -> None:
        self._playback.pause()

        self._player.pause.assert_not_called()
        self.assertTrue(self._playback.stopped())

    def test_pause_pauses_the_player_only_once(self) -> None:
        self._start_playback()

        self._playback.pause()
        self._playback.pause()

        self._player.pause.assert_called_once_with()
        self.assertTrue(self._playback.paused())

    def test_failed_pause_keeps_playback_playing(self) -> None:
        self._start_playback()
        self._player.pause.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.pause()

        self.assertTrue(self._playback.playing())

    def test_play_resumes_a_paused_track(self) -> None:
        self._start_playback()
        self._playback.pause()

        self._playback.play()

        self._player.unpause.assert_called_once_with()
        self._player.play.assert_called_once_with()
        self.assertTrue(self._playback.playing())

    def test_failed_resume_keeps_playback_paused(self) -> None:
        self._start_playback()
        self._playback.pause()
        self._player.unpause.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.play()

        self.assertTrue(self._playback.paused())

    def test_stop_stops_the_player(self) -> None:
        self._start_playback()

        self._playback.stop()

        self._player.stop.assert_called_once_with()
        self.assertTrue(self._playback.stopped())

    def test_failed_stop_keeps_playback_playing(self) -> None:
        self._start_playback()
        self._player.stop.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.stop()

        self.assertTrue(self._playback.playing())

    def test_playback_stops_when_the_track_ends(self) -> None:
        self._start_playback()
        self._player.busy.return_value = False

        self.assertTrue(self._playback.stopped())

    def test_paused_track_stays_paused_when_the_player_is_idle(self) -> None:
        self._start_playback()
        self._playback.pause()
        self._player.busy.return_value = False

        self.assertTrue(self._playback.paused())

    def test_position_returns_the_player_position(self) -> None:
        self._player.position.return_value = 2.5
        self.assertEqual(self._playback.position(), 2.5)


if __name__ == '__main__':
    unittest.main()
