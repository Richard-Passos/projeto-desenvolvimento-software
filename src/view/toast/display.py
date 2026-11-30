import tkinter as tk

from utils.alignment import Alignment
from utils.color import Color


class ToastDisplay:
    """Renders success and error messages in a Tkinter label."""

    _PADDING_X = 16
    _PADDING_Y = 12
    _TOP_MARGIN = 16
    _FONT = 'Segoe UI'
    _SIZE = 14

    def __init__(self, root: tk.Misc) -> None:
        self._label = tk.Label(
            root,
            background=Color.TOAST_BACKGROUND,
            padx=self._PADDING_X,
            pady=self._PADDING_Y,
            font=(self._FONT, self._SIZE),
        )

    def show_success(self, text: str) -> None:
        self._show(text, Color.SUCCESS)

    def show_error(self, text: str) -> None:
        self._show(text, Color.ERROR)

    def hide(self) -> None:
        self._label.place_forget()

    def _show(self, text: str, color: Color) -> None:
        self._label.configure(text=text, foreground=color)
        self._label.place(relx=0.5, y=self._TOP_MARGIN, anchor=Alignment.TOP)
        self._label.lift()
