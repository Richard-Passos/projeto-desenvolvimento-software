import unittest
from unittest.mock import Mock

from model.path import TextPath

from .reader import TextFileReader


# IA Code
class TestTextFileReader(unittest.TestCase):
    def setUp(self) -> None:
        self._path = Mock(spec=TextPath)
        self._file = Mock()
        self._file.read.return_value = 'content'
        self._creator = Mock(return_value=self._file)
        self._reader = TextFileReader(self._creator)

    def test_reads_file_content(self) -> None:
        self.assertEqual(self._reader.read(self._path), 'content')

    def test_creates_file_with_given_path(self) -> None:
        self._reader.read(self._path)
        self._creator.assert_called_once_with(self._path)

    def test_reads_created_file(self) -> None:
        self._reader.read(self._path)
        self._file.read.assert_called_once()


if __name__ == '__main__':
    unittest.main()
