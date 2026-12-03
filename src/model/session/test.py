from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .root import SessionStore


class TestSessionStore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._base = Path(self._tmp.name)
        self._store = SessionStore(self._base / 'dados' / 'session.txt')

    def test_saves_and_loads_path_and_text(self) -> None:
        doc = self._base / 'musica.txt'
        self.assertFalse(self._store.exists())
        self.assertTrue(self._store.save(doc, 'C:3 D:3\nE:3'))
        self.assertTrue(self._store.exists())
        self.assertEqual(self._store.load(), (doc, 'C:3 D:3\nE:3'))

    def test_saves_none_path_and_rejects_newline_in_path(self) -> None:
        self.assertTrue(self._store.save(None, 'C:4'))
        self.assertEqual(self._store.load(), (None, 'C:4'))
        self.assertFalse(self._store.save(Path('bad\npath.txt'), 'C:4'))

    def test_returns_none_for_missing_or_corrupted_session(self) -> None:
        self.assertIsNone(self._store.load())

        session_file = self._base / 'dados' / 'session.txt'
        session_file.parent.mkdir(parents=True, exist_ok=True)
        for bad in ('sem-separador', '\n{not-json', '\n{"version": 1, "text": "x"}'):
            session_file.write_text(bad, encoding='utf-8')
            self.assertIsNone(self._store.load())


if __name__ == '__main__':
    unittest.main()
