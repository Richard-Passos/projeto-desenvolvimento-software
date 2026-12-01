from abc import ABC, abstractmethod


class Player(ABC):
    """Interface for playing audio files."""

    @abstractmethod
    def load(self, path: str) -> bool: ...

    @abstractmethod
    def play(self) -> None: ...

    @abstractmethod
    def pause(self) -> None: ...

    @abstractmethod
    def unpause(self) -> None: ...

    @abstractmethod
    def stop(self) -> None: ...

    @abstractmethod
    def position(self) -> float: ...

    @abstractmethod
    def busy(self) -> bool: ...
