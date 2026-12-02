from __future__ import annotations

import threading
from pathlib import Path
from typing import Protocol

from model.music import MusicTimeline
from model.player import FluidSynthEventPlayer

from .music_timeline_adapter import MusicTimelineEventAdapter
from .root import EventoMusical


class _EventPlayer(Protocol):
    def play(self, events: tuple[EventoMusical, ...]) -> threading.Thread: ...
    def pause(self) -> None: ...
    def resume(self) -> None: ...
    def stop(self) -> None: ...
    def close(self) -> None: ...


class MusicTimelineFluidSynthPlayback:
    def __init__(
        self,
        music: MusicTimeline,
        soundfont_path: str | Path,
        *,
        native_library_directory: str | Path | None = None,
        driver: str | None = None,
        player: _EventPlayer | None = None,
        close_player_on_close: bool = True,
    ) -> None:
        self._events = MusicTimelineEventAdapter().convert(music)
        self._close_player_on_close = close_player_on_close
        self._player = (
            FluidSynthEventPlayer(
                soundfont_path,
                native_library_directory=native_library_directory,
                driver=driver,
            )
            if player is None
            else player
        )

    def play(self) -> threading.Thread:
        return self._player.play(self._events)

    def pause(self) -> None:
        self._player.pause()

    def resume(self) -> None:
        self._player.resume()

    def stop(self) -> None:
        self._player.stop()

    def position(self) -> float:
        fn = getattr(self._player, 'position', None)
        if callable(fn):
            value = fn()
            if isinstance(value, (int, float)):
                return float(value)
        return 0.0

    def playing(self) -> bool:
        fn = getattr(self._player, 'playing', None)
        if callable(fn):
            value = fn()
            if isinstance(value, bool):
                return value
        return False

    def paused(self) -> bool:
        fn = getattr(self._player, 'paused', None)
        if callable(fn):
            value = fn()
            if isinstance(value, bool):
                return value
        return False

    def stopped(self) -> bool:
        return not self.playing() and not self.paused()

    def close(self) -> None:
        if self._close_player_on_close:
            self._player.close()
        else:
            self._player.stop()
