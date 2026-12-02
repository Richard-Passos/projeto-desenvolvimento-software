from abc import ABC, abstractmethod

from model.path import Path


class Copier(ABC):
    """Interface for copying files from a source to a destination path."""

    @abstractmethod
    def copy[T: Path](self, source: T, destiny: T) -> bool: ...
