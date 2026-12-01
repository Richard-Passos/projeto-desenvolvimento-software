import pathlib
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from model.path import Path

from .shutil import ShutilCopier


# IA Code
class TestShutilCopier(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = pathlib.Path(self.enterContext(TemporaryDirectory()))
        self._source_file = self._directory / 'source.txt'
        self._destiny_file = self._directory / 'destiny.txt'

        self._current = Mock(spec=Path)
        self._current.full.return_value = str(self._source_file)

        self._destiny = Mock(spec=Path)
        self._destiny.full.return_value = str(self._destiny_file)

        self._copier = ShutilCopier()

    def test_copies_file_to_destiny_and_returns_true(self) -> None:
        self._source_file.write_text('conteudo original', encoding='utf-8')

        self.assertTrue(self._copier.copy(self._current, self._destiny))
        self.assertEqual(
            self._destiny_file.read_text(encoding='utf-8'),
            'conteudo original',
        )

    def test_overwrites_existing_destiny_and_returns_true(self) -> None:
        self._source_file.write_text('novo conteudo', encoding='utf-8')
        self._destiny_file.write_text('conteudo antigo', encoding='utf-8')

        self.assertTrue(self._copier.copy(self._current, self._destiny))
        self.assertEqual(
            self._destiny_file.read_text(encoding='utf-8'),
            'novo conteudo',
        )

    def test_returns_false_when_source_is_missing(self) -> None:
        self.assertFalse(self._copier.copy(self._current, self._destiny))
        self.assertFalse(self._destiny_file.exists())

    def test_returns_false_when_destiny_is_a_directory(self) -> None:
        destiny_directory = self._directory / 'destiny_dir'
        destiny_directory.mkdir()
        self._source_file.write_text('conteudo', encoding='utf-8')
        self._destiny.full.return_value = str(destiny_directory)

        self.assertFalse(self._copier.copy(self._current, self._destiny))


if __name__ == '__main__':
    unittest.main()
