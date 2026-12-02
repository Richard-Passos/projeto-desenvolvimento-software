import shutil

from model.path import Path

from .root import Copier


class ShutilCopier(Copier):
    def copy[T: Path](self, source: T, destiny: T) -> bool:
        try:
            shutil.copyfile(source.full(), destiny.full())
        except OSError:
            return False
        return True
