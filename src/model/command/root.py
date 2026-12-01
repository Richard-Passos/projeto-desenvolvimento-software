from abc import ABC, abstractmethod


class Command(ABC):
    """Interface for executable commands."""

    @abstractmethod
    def execute(self) -> None: ...
