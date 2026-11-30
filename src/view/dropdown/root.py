import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from utils.event import Event


class Dropdown:
    """Displays option names and reports the ID of the selected option."""

    def __init__(self, combobox: ttk.Combobox, options: dict[int, str]) -> None:
        self._combobox = combobox
        self._ids = tuple(options)

    def select(self, option_id: int) -> None:
        index = self._ids.index(option_id)
        self._combobox.current(index)

    def on_select(self, callback: Callable[[int], None]) -> None:
        def selected(_: tk.Event[ttk.Combobox]) -> None:
            index = self._combobox.current()
            if index >= 0:
                callback(self._ids[index])

        self._combobox.bind(Event.COMBOBOX_SELECTED, selected)
