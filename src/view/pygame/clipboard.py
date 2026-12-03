from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from typing import Any

import pygame

_CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002


class ClipboardPygame:
    """Reads and writes plain text using the OS clipboard or pygame.scrap."""

    def copiar(self, texto: str) -> None:
        if sys.platform == 'win32':
            self._copiar_windows(texto)
            return
        pygame.scrap.put_text(texto)

    def colar(self) -> str:
        if sys.platform == 'win32':
            return self._colar_windows()
        return pygame.scrap.get_text() or ''

    @staticmethod
    def _windows_api() -> tuple[Any, Any]:
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

        user32.OpenClipboard.argtypes = [wintypes.HWND]
        user32.OpenClipboard.restype = wintypes.BOOL
        user32.CloseClipboard.argtypes = []
        user32.CloseClipboard.restype = wintypes.BOOL
        user32.EmptyClipboard.argtypes = []
        user32.EmptyClipboard.restype = wintypes.BOOL
        user32.GetClipboardData.argtypes = [wintypes.UINT]
        user32.GetClipboardData.restype = wintypes.HANDLE
        user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        user32.SetClipboardData.restype = wintypes.HANDLE

        kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        kernel32.GlobalAlloc.restype = wintypes.HANDLE
        kernel32.GlobalFree.argtypes = [wintypes.HANDLE]
        kernel32.GlobalFree.restype = wintypes.HANDLE
        kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
        kernel32.GlobalUnlock.restype = wintypes.BOOL
        return user32, kernel32

    @classmethod
    def _copiar_windows(cls, texto: str) -> None:
        user32, kernel32 = cls._windows_api()
        dados = (texto + '\0').encode('utf-16-le')
        conteudo = ctypes.create_string_buffer(dados, len(dados))
        memoria = kernel32.GlobalAlloc(_GMEM_MOVEABLE, len(conteudo))
        if not memoria:
            raise ctypes.WinError(ctypes.get_last_error())
        ponteiro = kernel32.GlobalLock(memoria)
        if not ponteiro:
            erro = ctypes.get_last_error()
            kernel32.GlobalFree(memoria)
            raise ctypes.WinError(erro)
        try:
            ctypes.memmove(ponteiro, conteudo, len(conteudo))
        finally:
            kernel32.GlobalUnlock(memoria)

        if not user32.OpenClipboard(None):
            erro = ctypes.get_last_error()
            kernel32.GlobalFree(memoria)
            raise ctypes.WinError(erro)
        transferida = False
        try:
            if not user32.EmptyClipboard():
                raise ctypes.WinError(ctypes.get_last_error())
            if not user32.SetClipboardData(_CF_UNICODETEXT, memoria):
                raise ctypes.WinError(ctypes.get_last_error())
            transferida = True
        finally:
            user32.CloseClipboard()
            if not transferida:
                kernel32.GlobalFree(memoria)

    @classmethod
    def _colar_windows(cls) -> str:
        user32, kernel32 = cls._windows_api()
        if not user32.OpenClipboard(None):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            memoria = user32.GetClipboardData(_CF_UNICODETEXT)
            if not memoria:
                return ''
            ponteiro = kernel32.GlobalLock(memoria)
            if not ponteiro:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                return ctypes.wstring_at(ponteiro)
            finally:
                kernel32.GlobalUnlock(memoria)
        finally:
            user32.CloseClipboard()
