from collections.abc import Callable
from typing import Protocol

from model.path import MidiPath, Path, TextPath

type Export[T: Path] = Callable[[T, T], bool]


class View(Protocol):
    def on_export_text(self, callback: Export[TextPath]) -> None: ...
    def on_export_midi(self, callback: Export[MidiPath]) -> None: ...


class Feedback(Protocol):
    def show_error(self, text: str) -> None: ...
    def show_success(self, text: str) -> None: ...


class Copier(Protocol):
    def copy[T: Path](self, current: T, destiny: T) -> bool: ...


class ExporterController:
    """Copies a file of the app to a path."""

    def __init__(self, view: View, feedback: Feedback, copier: Copier) -> None:
        self._view = view
        self._feedback = feedback
        self._copier = copier

        view.on_export_text(self.export)
        view.on_export_midi(self.export)

    def export[T: Path](self, current: T, destiny: T) -> bool:
        if not self._copier.copy(current, destiny):
            self._feedback.show_error(
                f'Não foi possivel salvar “{destiny.name()}”. '
                'Tente novamente ou escolha outra pasta.'
            )
            return False

        self._feedback.show_success(
            f'Arquivo "{destiny.full()}" exportado com sucesso!'
        )
        return True
