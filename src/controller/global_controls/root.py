from collections.abc import Callable
from typing import Protocol

from model.bpm import Bpm

type Action = Callable[[], None]
type OnChange = Callable[[], None]


class View(Protocol):
    def on_bpm_decrease(self, action: Action) -> None: ...
    def on_bpm_increase(self, action: Action) -> None: ...
    def show_bpm(self, bpm: int) -> None: ...


class MusicControl(Protocol):
    def bpm(self) -> Bpm: ...
    def decrease_bpm(self) -> None: ...
    def increase_bpm(self) -> None: ...


class GlobalControlsController:
    """Displays the current global controls and updates them from the footer buttons."""

    def __init__(self, view: View, control: MusicControl, on_change: OnChange) -> None:
        self._view = view
        self._control = control
        self._on_change = on_change

        view.on_bpm_decrease(self.decrease_bpm)
        view.on_bpm_increase(self.increase_bpm)
        self._bpm_change()

    def decrease_bpm(self) -> None:
        self._control.decrease_bpm()
        self._bpm_change()

    def increase_bpm(self) -> None:
        self._control.increase_bpm()
        self._bpm_change()

    def _bpm_change(self) -> None:
        self._view.show_bpm(self._control.bpm().value())
        self._on_change()
