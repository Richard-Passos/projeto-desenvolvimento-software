from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Protocol

type EventData = Mapping[str, str | int]


class IViewObserver(ABC):
    """Receives user-originated events emitted by a View."""

    @abstractmethod
    def notificar_evento(self, tipo_evento: str, dados: EventData) -> None:
        raise NotImplementedError


type Observer = IViewObserver | None


class ApplicationView(Protocol):
    """Controller-facing operations exposed by the application View."""

    def definir_observer(self, observer: Observer) -> None: ...

    def inserir_texto_cursor(self, texto: str) -> None: ...

    def selecionar_voz(self, voz: int) -> None: ...

    def selecionar_instrumento(self, voz: int, instrumento: int) -> None: ...

    def texto(self) -> str: ...

    def copiar_texto(self) -> str: ...

    def colar_texto(self, texto: str) -> None: ...

    def limpar_texto(self) -> None: ...

    def definir_texto(self, texto: str) -> None: ...

    def definir_nome_arquivo(self, nome: str) -> None: ...

    def definir_status(self, texto: str) -> None: ...
