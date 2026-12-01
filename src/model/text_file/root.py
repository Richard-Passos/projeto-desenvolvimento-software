from model.path import TextPath
from utils.error import Error


class TextFile:
    """A text file on disk. Reads and writes the text exactly as it is."""

    ENCODING: str = 'utf-8'

    def __init__(self, path: TextPath) -> None:
        self._path = path

    def path(self) -> TextPath:
        return self._path

    def write(self, text: str) -> bool:
        try:
            with open(
                self._path.full(), mode='w', encoding=self.ENCODING, newline=''
            ) as file:
                file.write(text)
        except OSError, UnicodeEncodeError:
            return False

        return True

    def read(self) -> str:
        """Read the file contents.

        Raises:
            ReadFailedError: If the file cannot be read or decoded.
        """
        try:
            with open(
                self._path.full(), mode='r', encoding=self.ENCODING, newline=''
            ) as file:
                return file.read()
        except OSError, UnicodeDecodeError:
            raise ReadFailedError(self._path.full())


class ReadFailedError(Error[str]): ...
