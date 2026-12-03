import re
from abc import ABC, abstractmethod
from collections.abc import Callable

from model.command import Command
from utils.type import Match


class Rule(ABC):
    """Define a rule that recognizes text and produces a command."""

    @abstractmethod
    def pattern(self) -> str: ...

    @abstractmethod
    def command(self) -> Command:
        """Create a command from the most recent successful match.

        Raises:
            NoActiveMatchError: If no successful match has been stored.
        """

    def __init__(self) -> None:
        self._match: Match | None = None

    def match(self, text: str) -> Match | None:
        """Match the beginning of the text against this rule's pattern."""

        match = re.match(self.pattern(), text)
        if match is None or match.end() == 0:
            return None

        self._match = match
        return match

    def _internal_match(self) -> Match:
        """Return the match stored by the most recent successful match call.

        Raises:
            NoActiveMatchError: If no successful match has been stored.
        """
        if self._match is None:
            raise NoActiveMatchError()

        return self._match


class BasicRule(Rule):
    def __init__(self, command: Command) -> None:
        self._command = command
        super().__init__()

    def command(self) -> Command:
        return self._command


class CreatorRule[**Params](Rule):
    def __init__(self, creator: Callable[Params, Command]) -> None:
        self._creator = creator
        super().__init__()


class NoActiveMatchError(ValueError): ...
