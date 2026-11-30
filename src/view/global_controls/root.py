from typing import Protocol

from view.action import Action
from view.bound import Bounds
from view.label import Label
from view.position import Position


class Canvas(Protocol):
    def label(self, position: Position, label: Label) -> int: ...
    def remove(self, id: int) -> None: ...


class Actions(Protocol):
    def bind(self, bounds: Bounds, action: Action) -> None: ...


class GlobalControlsView:
    """Displays the global BPM and binds its increase and decrease buttons."""

    _BPM_POSITION = Position(1795, 986)
    _BPM_DECREASE = Bounds(1726, 969, 1761, 1004)
    _BPM_INCREASE = Bounds(1828, 969, 1863, 1004)

    def __init__(self, canvas: Canvas, actions: Actions) -> None:
        self._canvas = canvas
        self._actions = actions
        self._bpm_label_id: int | None = None

    def show_bpm(self, bpm: int) -> None:
        if self._bpm_label_id is not None:
            self._canvas.remove(self._bpm_label_id)
            self._bpm_label_id = None

        self._bpm_label_id = self._canvas.label(
            self._BPM_POSITION,
            Label(str(bpm)),
        )

    def on_bpm_decrease(self, action: Action) -> None:
        self._actions.bind(self._BPM_DECREASE, action)

    def on_bpm_increase(self, action: Action) -> None:
        self._actions.bind(self._BPM_INCREASE, action)
