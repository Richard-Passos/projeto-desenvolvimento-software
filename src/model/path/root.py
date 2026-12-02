import pathlib
from abc import ABC, abstractmethod

from utils.error import ExpectError


class Path(ABC):
    def __init__(self, path: str) -> None:
        target = pathlib.Path(path)

        if not target.suffix:
            raise NoExtensionError()

        if target.suffix != self.extension():
            raise InvalidExtensionError(target.suffix, self.extension())

        self._path = target

    def name(self) -> str:
        return self._path.name

    def exists(self) -> bool:
        return self._path.exists()

    def full(self) -> str:
        return str(self._path)

    def __str__(self) -> str:
        return self.name()

    @abstractmethod
    def extension(self) -> str: ...


class NoExtensionError(Exception): ...


class InvalidExtensionError(ExpectError[str]): ...
