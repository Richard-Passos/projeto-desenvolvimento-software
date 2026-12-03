from abc import ABC, abstractmethod
from collections.abc import Mapping

type EventData = Mapping[str, str | int]


class IViewObserver(ABC):
    """Receives user-originated events emitted by a View."""

    @abstractmethod
    def notificar_evento(self, tipo_evento: str, dados: EventData) -> None:
        raise NotImplementedError


type Observer = IViewObserver | None
