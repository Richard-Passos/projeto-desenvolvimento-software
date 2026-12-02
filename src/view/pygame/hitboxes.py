from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class Retangulo:
    """Clickable rectangle in the static background coordinate system."""

    esquerda: int
    topo: int
    largura: int
    altura: int

    def contem(self, x: float, y: float) -> bool:
        return (
            self.esquerda <= x < self.esquerda + self.largura
            and self.topo <= y < self.topo + self.altura
        )


@dataclass(frozen=True)
class Circulo:
    """Clickable circle in the static background coordinate system."""

    centro_x: int
    centro_y: int
    raio: int

    def contem(self, x: float, y: float) -> bool:
        dx = x - self.centro_x
        dy = y - self.centro_y
        return dx * dx + dy * dy <= self.raio * self.raio


type HitboxAction = Callable[[], None]


@dataclass(frozen=True)
class Hitbox:
    nome: str
    area: Retangulo | Circulo
    acao: HitboxAction


class CamadaHitboxes:
    """Dispatches pointer clicks to the matching transparent hitbox."""

    def __init__(self, hitboxes: Iterable[Hitbox] = ()) -> None:
        self._hitboxes = list(hitboxes)

    def adicionar(self, hitbox: Hitbox) -> None:
        self._hitboxes.append(hitbox)

    def clicar(self, x: float, y: float) -> str | None:
        hitbox = self._hitbox_em(x, y)
        if hitbox is not None:
            hitbox.acao()
            return hitbox.nome
        return None

    def nome_em(self, x: float, y: float) -> str | None:
        hitbox = self._hitbox_em(x, y)
        return hitbox.nome if hitbox is not None else None

    def _hitbox_em(self, x: float, y: float) -> Hitbox | None:
        circulos = [
            hitbox
            for hitbox in self._hitboxes
            if isinstance(hitbox.area, Circulo) and hitbox.area.contem(x, y)
        ]
        if circulos:
            return min(
                circulos,
                key=lambda hitbox: (
                    (x - hitbox.area.centro_x) ** 2
                    + (y - hitbox.area.centro_y) ** 2
                )
                if isinstance(hitbox.area, Circulo)
                else float('inf'),
            )

        for hitbox in reversed(self._hitboxes):
            if hitbox.area.contem(x, y):
                return hitbox
        return None

    def nomes(self) -> tuple[str, ...]:
        return tuple(hitbox.nome for hitbox in self._hitboxes)

    def __iter__(self) -> Iterator[Hitbox]:
        return iter(self._hitboxes)
