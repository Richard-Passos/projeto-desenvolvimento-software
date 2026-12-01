from collections.abc import Sequence
from typing import Protocol

from model.command import Command
from model.music import MusicTimeline


class MusicControl(Protocol):
    def clear(self) -> None: ...
    def add_voice(self) -> None: ...
    def timeline(self) -> MusicTimeline: ...


class Commander(Protocol):
    def commands(self, text: str) -> Sequence[Command]: ...


class TextParser:
    """Convert text into a music timeline by executing its parsed commands."""

    def __init__(self, control: MusicControl, commander: Commander) -> None:
        self._control = control
        self._commander = commander

    def parse(self, text: str) -> MusicTimeline:
        """Parse each line as a voice and return the resulting music timeline."""
        self._control.clear()

        for content in text.splitlines():
            self._control.add_voice()
            commands = self._commander.commands(content)

            for command in commands:
                command.execute()

        return self._control.timeline()
