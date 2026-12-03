from __future__ import annotations

import json
from pathlib import Path

from model.path import TextPath
from model.text_file import ReadFailedError, TextFile


class SessionStore:
    """Persists the last document path and v2 editor-text JSON payload."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._file = TextFile(TextPath(str(path)))

    def exists(self) -> bool:
        return self._path.exists()

    def save(self, current_file: Path | None, text: str) -> bool:
        path_line = '' if current_file is None else str(current_file)
        if '\n' in path_line:
            return False
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        payload = json.dumps({'version': 2, 'text': text}, ensure_ascii=False)
        return self._file.write(f'{path_line}\n{payload}')

    def load(self) -> tuple[Path | None, str] | None:
        try:
            content = self._file.read()
        except ReadFailedError:
            return None
        path_line, sep, raw = content.partition('\n')
        if not sep:
            return None
        try:
            payload: object = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not (
            isinstance(payload, dict)
            and payload.get('version') == 2
            and isinstance(payload.get('text'), str)
        ):
            return None
        return (Path(path_line) if path_line else None, payload['text'])
