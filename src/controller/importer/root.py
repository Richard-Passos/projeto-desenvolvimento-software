from collections.abc import Callable
from typing import Protocol

from model.path.text import TextPath
from model.text_file import ReadFailedError


class View(Protocol):
    def on_import_text(self, callback: Callable[[TextPath], str]) -> None: ...


class Feedback(Protocol):
    def show_error(self, text: str) -> None: ...


class TextReader(Protocol):
    def read(self, path: TextPath) -> str: ...


class ImporterController:
    """Import files by reading text and reporting read failures."""

    def __init__(self, view: View, feddback: Feedback, reader: TextReader) -> None:
        self._view = view
        self._feedback = feddback
        self._reader = reader

        view.on_import_text(self.load)

    def load(self, path: TextPath) -> str:
        try:
            return self._reader.read(path)
        except ReadFailedError:
            self._feedback.show_error(
                f'Não foi possível ler o arquivo “{path.name()}”.'
                ' Tente novamente ou escolha outro arquivo.'
            )

        return ''
