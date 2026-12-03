from typing import Protocol

import pygame

from .root import Player, PlayerError


class PygameMusic(Protocol):
    """Describe the pygame music operations used by PygamePlayer."""

    def load(self, path: str, /) -> None: ...
    def play(self) -> None: ...
    def pause(self) -> None: ...
    def unpause(self) -> None: ...
    def stop(self) -> None: ...
    def get_pos(self) -> int: ...
    def get_busy(self) -> bool: ...


class PygamePlayer(Player):
    def __init__(self, music: PygameMusic) -> None:
        self._music = music

    def load(self, path: str) -> None:
        try:
            self._music.load(path)
        except FileNotFoundError, pygame.error:
            raise PlayerError()

    def play(self) -> None:
        try:
            self._music.play()
        except pygame.error:
            raise PlayerError()

    def pause(self) -> None:
        try:
            self._music.pause()
        except pygame.error:
            raise PlayerError()

    def unpause(self) -> None:
        try:
            self._music.unpause()
        except pygame.error:
            raise PlayerError()

    def stop(self) -> None:
        try:
            self._music.stop()
        except pygame.error:
            raise PlayerError()

    def position(self) -> float:
        try:
            return max(self._music.get_pos(), 0) / 1000
        except pygame.error:
            return 0.0

    def busy(self) -> bool:
        try:
            return self._music.get_busy()
        except pygame.error:
            return False
