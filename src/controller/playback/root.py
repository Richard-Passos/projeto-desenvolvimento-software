import threading
from collections.abc import Callable
from typing import Protocol

from model.midi_file import MidiFile
from model.music import MusicTimeline
from model.playback import LoadFailedError, PlayerError


class Playback(Protocol):
    def play(self) -> None | threading.Thread: ...
    def pause(self) -> None: ...
    def stop(self) -> None: ...
    def close(self) -> None: ...
    def position(self) -> float: ...
    def playing(self) -> bool: ...
    def paused(self) -> bool: ...


class View(Protocol):
    def on_load(self, callback: Callable[[MidiFile], None]) -> None: ...
    def on_play(self, callback: Callable[[], None]) -> None: ...
    def on_pause(self, callback: Callable[[], None]) -> None: ...
    def on_stop(self, callback: Callable[[], None]) -> None: ...


class Feedback(Protocol):
    def show_error(self, text: str) -> None: ...


class PlaybackController:
    """Handles MIDI playback controls, reporting load and player failures."""

    def __init__(
        self,
        view: View,
        feedback: Feedback,
        creator: Callable[[MidiFile], Playback],
        *,
        music_creator: Callable[[MusicTimeline], Playback] | None = None,
    ) -> None:
        self._view = view
        self._feedback = feedback
        self._creator = creator
        self._music_creator = music_creator
        self._playback: Playback | None = None

        view.on_load(self.load)
        view.on_play(self.play)
        view.on_pause(self.pause)
        view.on_stop(self.stop)

    def load(self, file: MidiFile) -> None:
        self._release_playback()
        try:
            self._playback = self._creator(file)
        except LoadFailedError:
            self._playback = None
            self._feedback.show_error(
                f'Não foi possível carregar o arquivo “{file.path()}”.'
                ' Tente novamente ou escolha outro arquivo.'
            )

    def load_music(self, music: MusicTimeline) -> None:
        self._release_playback()
        if self._music_creator is None:
            self._feedback.show_error(
                'A reprodução FluidSynth não está configurada.'
            )
            return

        try:
            self._playback = self._music_creator(music)
        except (OSError, RuntimeError, ValueError) as error:
            self._feedback.show_error(
                f'Não foi possível preparar a reprodução da música: {error}'
            )

    def play(self) -> None:
        if self._playback is None:
            self._no_playback_error()
            return
        try:
            self._playback.play()
        except PlayerError:
            self._player_error('reproduzir')

    def pause(self) -> None:
        if self._playback is None:
            self._no_playback_error()
            return
        try:
            self._playback.pause()
        except PlayerError:
            self._player_error('pausar')

    def stop(self) -> None:
        if self._playback is None:
            self._no_playback_error()
            return
        try:
            self._playback.stop()
        except PlayerError:
            self._player_error('parar')

    def position(self) -> float | None:
        return None if self._playback is None else self._playback.position()

    def is_playing(self) -> bool:
        return self._playback is not None and self._playback.playing()

    def is_paused(self) -> bool:
        return self._playback is not None and self._playback.paused()

    def close(self) -> None:
        self._release_playback()

    def _release_playback(self) -> None:
        if self._playback is not None:
            self._playback.close()
            self._playback = None

    def _no_playback_error(self) -> None:
        self._feedback.show_error(
            'Nenhuma música carregada. Gere uma música para usar os controles de reprodução.'
        )

    def _player_error(self, action: str) -> None:
        self._feedback.show_error(
            f'Não foi possível {action} a música. Tente novamente.'
        )
