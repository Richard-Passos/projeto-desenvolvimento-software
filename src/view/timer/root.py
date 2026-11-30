import tkinter as tk
from collections.abc import Callable


class Timer:
    def __init__(self, root: tk.Tk) -> None:
        self._root = root

    def start(self, ms: int, callback: Callable[[], None]) -> str:
        return self._root.after(ms, callback)

    def cancel(self, id: str) -> None:
        self._root.after_cancel(id)
