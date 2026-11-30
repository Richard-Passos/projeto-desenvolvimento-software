from abc import ABC, abstractmethod

from model.path import Path


class Copier(ABC):
    @abstractmethod
    def copy[T: Path](self, current: T, destiny: T) -> bool: ...
