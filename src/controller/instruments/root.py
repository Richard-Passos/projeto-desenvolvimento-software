from collections.abc import Callable, Iterator
from typing import Protocol

from model.instrument import InstrumentItem


class Instruments(Protocol):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[InstrumentItem]: ...


class View(Protocol):
    def show_error(self, text: str) -> None: ...

    def on_load(self, callback: Callable[[], Instruments]) -> None: ...


class InstrumentsController:
    """Provides instrument collection and reports when it is empty."""

    def __init__(self, view: View, instruments: Instruments) -> None:
        self._view = view
        self._instruments = instruments

        view.on_load(self.instruments)

    def instruments(self) -> Instruments:
        if len(self._instruments) == 0:
            self._view.show_error('Nenhum instrumento disponível.')

        return self._instruments
