from collections.abc import Callable
from typing import Protocol

from utils.cursor import Cursor
from utils.event import Event
from view.bound import Bounds
from view.canvas import PointerHandler
from view.position import Position

# TODO tests
type Action = Callable[[], None]


class Canvas(Protocol):
    def bind(self, event: Event, handler: PointerHandler) -> None: ...
    def cursor(self, cursor: Cursor) -> None: ...


class Actions:
    """Dispatches pointer events to actions registered in canvas coordinates."""

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas
        self._cursor = Cursor.DEFAULT
        self._actions: dict[Bounds, Action] = {}

        canvas.bind(Event.LEFT_MOUSE_PRESS, self._press)
        canvas.bind(Event.MOUSE_MOVE, self._move)

    def bind(self, bounds: Bounds, action: Action) -> None:
        self._actions[bounds] = action

    def _find(self, position: Position) -> Action | None:
        for bounds, action in self._actions.items():
            if bounds.contains(position):
                return action

        return None

    def _press(self, position: Position) -> None:
        action = self._find(position)
        if action is not None:
            action()

    def _move(self, position: Position) -> None:
        action = self._find(position)
        cursor = Cursor.DEFAULT if action is None else Cursor.POINTING_HAND

        if cursor != self._cursor:
            self._canvas.cursor(cursor)
            self._cursor = cursor
