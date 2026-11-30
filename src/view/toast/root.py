from collections.abc import Callable
from typing import Protocol


class Timer(Protocol):
    def start(self, ms: int, callback: Callable[[], None]) -> str: ...
    def cancel(self, id: str) -> None: ...


class ToastDisplay(Protocol):
    def show_success(self, text: str) -> None: ...
    def show_error(self, text: str) -> None: ...
    def hide(self) -> None: ...


class ToastView:
    """Keeps the latest toast visible for some seconds."""

    _DURATION_MS = 4000

    def __init__(
        self, display: ToastDisplay, timer: Timer, duration_ms: int = _DURATION_MS
    ) -> None:
        self._timer = timer
        self._display = display
        self._duration_ms = duration_ms
        self._scheduled_hide: str | None = None

    def show_success(self, text: str) -> None:
        self._display.show_success(text)
        self._restart_timer()

    def show_error(self, text: str) -> None:
        self._display.show_error(text)
        self._restart_timer()

    def _restart_timer(self) -> None:
        if self._scheduled_hide is not None:
            self._timer.cancel(self._scheduled_hide)

        self._scheduled_hide = self._timer.start(self._duration_ms, self._hide)

    def _hide(self) -> None:
        self._scheduled_hide = None
        self._display.hide()
