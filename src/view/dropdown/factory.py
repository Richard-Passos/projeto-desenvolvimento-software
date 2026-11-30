import tkinter as tk
from tkinter import ttk
from typing import Protocol

from utils.color import Color
from view.bound import Bounds

from .root import Dropdown

_EDITOR_COMBOBOX_STYLE = 'Editor.TCombobox'


class DropdownLayout(Protocol):
    def canvas(self) -> tk.Canvas: ...
    def place(self, widget: ttk.Combobox, bounds: Bounds) -> None: ...


def configure_dropdown_style(root: tk.Misc) -> None:
    """Applies the editor colors to the combobox field and its popup list."""
    background = Color.EDITOR_BACKGROUND
    foreground = Color.EDITOR_TEXT

    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure(
        _EDITOR_COMBOBOX_STYLE,
        background=background,
        arrowcolor=foreground,
    )
    style.map(
        _EDITOR_COMBOBOX_STYLE,
        fieldbackground=[('readonly', background)],
        foreground=[('readonly', foreground)],
        selectbackground=[('readonly', background)],
        selectforeground=[('readonly', foreground)],
    )

    root.option_add('*TCombobox*Listbox.background', background)
    root.option_add('*TCombobox*Listbox.foreground', foreground)
    root.option_add('*TCombobox*Listbox.selectBackground', foreground)
    root.option_add('*TCombobox*Listbox.selectForeground', background)


class DropdownFactory:
    """Creates and places readonly dropdowns in the editor layout."""

    def __init__(self, layout: DropdownLayout) -> None:
        self._layout = layout
        configure_dropdown_style(layout.canvas())

    def create(self, bounds: Bounds, options: dict[int, str]) -> Dropdown:
        combobox = ttk.Combobox(
            self._layout.canvas(),
            values=tuple(options.values()),
            state='readonly',
            style=_EDITOR_COMBOBOX_STYLE,
        )
        self._layout.place(combobox, bounds)
        return Dropdown(combobox, options)
