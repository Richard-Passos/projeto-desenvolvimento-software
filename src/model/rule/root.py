import re
from abc import ABC, abstractmethod
from collections.abc import Callable

from model.command import Command
from utils.type import Match


class Rule(ABC):
    @abstractmethod
    def pattern(self) -> str: ...

    @abstractmethod
    def command(self) -> Command: ...

    def match(self, text: str) -> Match | None:
        match = re.match(self.pattern(), text)
        if match is None or match.end() == 0:
            return None

        self._match = match
        return match

    def _internal_match(self) -> Match:
        if self._match is None:
            raise NoActiveMatchError()

        return self._match


class BasicRule(Rule):
    def __init__(self, command: Command) -> None:
        self._command = command

    def command(self) -> Command:
        return self._command


class CreatorRule[**Params](Rule):
    def __init__(self, creator: Callable[Params, Command]) -> None:
        self._creator = creator


class NoActiveMatchError(ValueError): ...
