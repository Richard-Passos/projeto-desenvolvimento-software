from typing import Protocol

import pygame

from .root import Player


class _MusicBackend(Protocol):
    def load(self, filename: str, /) -> None: ...
    def play(self) -> None: ...
    def pause(self) -> None: ...
    def unpause(self) -> None: ...
    def stop(self) -> None: ...
    def get_pos(self) -> int: ...
    def get_busy(self) -> bool: ...


class PygamePlayer(Player):
    def __init__(self, music: _MusicBackend) -> None:
        self._music = music

    def load(self, path: str) -> bool:
        try:
            self._music.load(path)
        except FileNotFoundError, pygame.error:
            return False

        return True

    def play(self) -> None:
        self._music.play()

    def pause(self) -> None:
        self._music.pause()

    def unpause(self) -> None:
        self._music.unpause()

    def stop(self) -> None:
        self._music.stop()

    def position(self) -> float:
        return max(self._music.get_pos(), 0) / 1000

    def busy(self) -> bool:
        return self._music.get_busy()
