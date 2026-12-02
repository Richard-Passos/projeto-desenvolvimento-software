from collections.abc import Callable
from typing import Protocol

from model.midi_file import MidiFile
from model.playback import LoadFailedError, PlayerError


class Playback(Protocol):
    def load(self, file: MidiFile) -> None: ...
    def play(self) -> None: ...
    def pause(self) -> None: ...
    def stop(self) -> None: ...


class View(Protocol):
    def on_load(self, callback: Callable[[MidiFile], None]) -> None: ...
    def on_play(self, callback: Callable[[], None]) -> None: ...
    def on_pause(self, callback: Callable[[], None]) -> None: ...
    def on_stop(self, callback: Callable[[], None]) -> None: ...


class Feedback(Protocol):
    def show_error(self, text: str) -> None: ...


class PlaybackController:
    """Handles MIDI playback controls, reporting load failures"""

    def __init__(self, view: View, feedback: Feedback, playback: Playback) -> None:
        self._view = view
        self._feedback = feedback
        self._playback = playback

        view.on_load(self.load)
        view.on_play(self.play)
        view.on_pause(self.pause)
        view.on_stop(self.stop)

    def load(self, file: MidiFile) -> None:
        try:
            self._playback.load(file)
        except LoadFailedError:
            self._feedback.show_error(
                f'Não foi possível carregar o arquivo “{file.path()}”.'
                ' Tente novamente ou escolha outro arquivo.'
            )

    def play(self) -> None:
        try:
            self._playback.play()
        except PlayerError:
            self._player_error('reproduzir')

    def pause(self) -> None:
        try:
            self._playback.pause()
        except PlayerError:
            self._player_error('pausar')

    def stop(self) -> None:
        try:
            self._playback.stop()
        except PlayerError:
            self._player_error('parar')

    def _player_error(self, action: str) -> None:
        self._feedback.show_error(
            f'Não foi possível {action} a música. Tente novamente.'
        )
