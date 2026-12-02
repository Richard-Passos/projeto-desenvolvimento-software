from collections.abc import Callable

from model.path import TextPath

from .root import TextFile


class TextFileReader:
    def __init__(self, creator: Callable[[TextPath], TextFile] | None = None) -> None:
        self._creator = creator or TextFile

    def read(self, path: TextPath) -> str:
        return self._creator(path).read()
