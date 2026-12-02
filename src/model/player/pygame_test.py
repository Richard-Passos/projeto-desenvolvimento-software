import unittest
from unittest.mock import Mock

import pygame

from .pygame import PygameMusic, PygamePlayer
from .root import PlayerError


# IA Code
class TestPygamePlayer(unittest.TestCase):
    def setUp(self) -> None:
        self._music = Mock(spec_set=PygameMusic)
        self._player = PygamePlayer(self._music)

    def test_load_passes_the_path_to_music(self) -> None:
        self._player.load('song.mid')
        self._music.load.assert_called_once_with('song.mid')

    def test_load_raises_player_error_when_the_file_is_missing(self) -> None:
        self._music.load.side_effect = FileNotFoundError('missing.mid')

        with self.assertRaises(PlayerError):
            self._player.load('missing.mid')

    def test_load_raises_player_error_when_pygame_cannot_read_the_file(self) -> None:
        self._music.load.side_effect = pygame.error('Invalid music file')

        with self.assertRaises(PlayerError):
            self._player.load('invalid.mid')

    def test_play_starts_the_music(self) -> None:
        self._player.play()
        self._music.play.assert_called_once_with()

    def test_play_raises_player_error_when_playback_cannot_start(self) -> None:
        self._music.play.side_effect = pygame.error('Music not loaded')

        with self.assertRaises(PlayerError):
            self._player.play()

    def test_pause_pauses_the_music(self) -> None:
        self._player.pause()
        self._music.pause.assert_called_once_with()

    def test_pause_raises_player_error_when_pygame_cannot_pause(self) -> None:
        self._music.pause.side_effect = pygame.error('Cannot pause')

        with self.assertRaises(PlayerError):
            self._player.pause()

    def test_unpause_resumes_the_music(self) -> None:
        self._player.unpause()
        self._music.unpause.assert_called_once_with()

    def test_unpause_raises_player_error_when_pygame_cannot_resume(self) -> None:
        self._music.unpause.side_effect = pygame.error('Cannot resume')

        with self.assertRaises(PlayerError):
            self._player.unpause()

    def test_stop_stops_the_music(self) -> None:
        self._player.stop()
        self._music.stop.assert_called_once_with()

    def test_stop_raises_player_error_when_pygame_cannot_stop(self) -> None:
        self._music.stop.side_effect = pygame.error('Cannot stop')

        with self.assertRaises(PlayerError):
            self._player.stop()

    def test_position_converts_milliseconds_to_seconds(self) -> None:
        self._music.get_pos.return_value = 1250
        self.assertEqual(self._player.position(), 1.25)

    def test_position_returns_zero_when_pygame_reports_a_negative_position(
        self,
    ) -> None:
        self._music.get_pos.return_value = -1
        self.assertEqual(self._player.position(), 0.0)

    def test_busy_returns_true_when_music_is_playing(self) -> None:
        self._music.get_busy.return_value = True
        self.assertIs(self._player.busy(), True)

    def test_busy_returns_false_when_music_is_idle(self) -> None:
        self._music.get_busy.return_value = False
        self.assertIs(self._player.busy(), False)


if __name__ == '__main__':
    unittest.main()
