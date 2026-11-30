import re
from collections.abc import Callable

from model.command import Command
from utils.error import Error
from utils.type import Match


class Rule:
    PATTERN: str = r''

    def __init__(
        self, creator: Callable[[Match], Command], pattern: str | None = None
    ) -> None:
        self._creator = creator
        self._pattern = re.compile(pattern or self.PATTERN)
        self._match: Match | None = None

    def match(self, text: str) -> Match | None:
        match = self._pattern.match(text)
        if match is None or match.end() == 0:
            return None

        self._match = match
        return match

    def command(self) -> Command:
        if self._match is None:
            raise NoActiveMatchError()

        return self._creator(self._match)


class PatternMap[T]:
    """Builds a regex from alternatives and maps each match to its value."""

    def __init__(self, patterns: dict[str, T]) -> None:
        alternatives: list[str] = []
        self._values: dict[str, T] = {}

        for index, (pattern, value) in enumerate(patterns.items()):
            group = f'OPTION_{index}'
            alternatives.append(rf'(?P<{group}>{pattern})')
            self._values[group] = value

        self._pattern = '|'.join(alternatives) if alternatives else r'(?!)'

    def pattern(self) -> str:
        return self._pattern

    def value_for(self, match: Match) -> T:
        for group, value in self._values.items():
            if match[group] is not None:
                return value

        raise NoMappedPatternError(match[0])


class NoMappedPatternError(Error[str]): ...


class NoActiveMatchError(ValueError): ...
