import tkinter as tk
from tkinter import filedialog

from model.path import Path

type FileFormats = dict[type[Path], tuple[str, str]]


class FileDialog:
    def __init__(self, root: tk.Tk, formats: FileFormats) -> None:
        self._root = root
        self._formats = formats

    def open[T: Path](self, path_type: type[T]) -> T | None:
        label, extension = self._formats[path_type]

        filename = filedialog.askopenfilename(
            parent=self._root,
            title=f'Abrir arquivo {extension}',
            filetypes=((label, f'*{extension}'),),
        )
        return path_type(filename) if filename else None

    def save[T: Path](self, path_type: type[T]) -> T | None:
        label, extension = self._formats[path_type]

        filename = filedialog.asksaveasfilename(
            parent=self._root,
            title=f'Exportar arquivo {extension}',
            filetypes=((label, f'*{extension}'),),
            defaultextension=extension,
        )
        return path_type(filename) if filename else None
