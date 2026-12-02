import threading
from collections.abc import Callable
from typing import Protocol, runtime_checkable

from model.midi_file import MidiFile
from model.music import MusicTimeline
from model.playback import LoadFailedError


class Playback(Protocol):
    def play(self) -> None | threading.Thread: ...
    def pause(self) -> None: ...
    def stop(self) -> None: ...


@runtime_checkable
class _ClosablePlayback(Protocol):
    def close(self) -> None: ...


class View(Protocol):
    def on_load(self, callback: Callable[[MidiFile], None]) -> None: ...
    def on_play(self, callback: Callable[[], None]) -> None: ...
    def on_pause(self, callback: Callable[[], None]) -> None: ...
    def on_stop(self, callback: Callable[[], None]) -> None: ...


class Feedback(Protocol):
    def show_error(self, text: str) -> None: ...


class PlaybackController:
    """Handles MIDI playback controls, reporting load failures"""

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
        if self._playback:
            self._playback.play()
        else:
            self._no_playback_error()

    def pause(self) -> None:
        if self._playback:
            self._playback.pause()
        else:
            self._no_playback_error()

    def stop(self) -> None:
        if self._playback:
            self._playback.stop()
        else:
            self._no_playback_error()

    def position(self) -> float | None:
        if self._playback is None:
            return None
        fn = getattr(self._playback, 'position', None)
        if callable(fn):
            val = fn()
            if isinstance(val, (int, float)):
                return float(val)
        return None

    def is_playing(self) -> bool | None:
        if self._playback is None:
            return False
        fn = getattr(self._playback, 'playing', None)
        if callable(fn):
            val = fn()
            if isinstance(val, bool):
                return val
        return None

    def is_paused(self) -> bool | None:
        if self._playback is None:
            return False
        fn = getattr(self._playback, 'paused', None)
        if callable(fn):
            val = fn()
            if isinstance(val, bool):
                return val
        return None

    def close(self) -> None:
        self._release_playback()

    def _release_playback(self) -> None:
        if self._playback is None:
            return

        if isinstance(self._playback, _ClosablePlayback):
            self._playback.close()
        elif callable(close := getattr(self._playback, 'close', None)):
            close()
        else:
            self._playback.stop()
        self._playback = None

    def _no_playback_error(self) -> None:
        self._feedback.show_error(
            'Nenhuma música carregada. Gere uma música para usar os controles de reprodução.'
        )
