from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

import pygame

from .janela import JanelaPrincipalView


class ComponenteOverlayPygame(Protocol):
    """Polymorphic contract for visual overlay renderers drawn over the window."""

    def desenhar(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None: ...


class BarraTempoMusicalRenderer:
    """Renders the transport timeline progress bar and MM:SS playback timer."""

    X_INICIO = 292
    X_FIM = 1088
    Y_CENTRO = 987
    X_TIMER = 1108
    RAIO_CIRCULO_INICIAL = 13
    ESPESSURA_LINHA_BASE = 2
    RAIO_PONTO_FINAL = 3
    ESPESSURA_PROGRESSO = 6
    LARGURA_MARCADOR = 6
    ALTURA_MARCADOR = 26
    TAMANHO_FONTE_TIMER = 23
    COR_LINHA_BASE = (185, 185, 185)
    COR_PONTO_FINAL = (255, 255, 255)
    COR_VERDE = (190, 255, 90)

    def __init__(
        self,
        janela: JanelaPrincipalView,
        obter_fonte: Callable[[int, float], pygame.font.Font],
    ) -> None:
        self._janela = janela
        self._obter_fonte = obter_fonte

    def desenhar(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        x0 = round(margem_x + self.X_INICIO * escala)
        x1 = round(margem_x + self.X_FIM * escala)
        y = round(margem_y + self.Y_CENTRO * escala)
        xt = round(margem_x + self.X_TIMER * escala)

        pygame.draw.line(
            tela,
            self.COR_LINHA_BASE,
            (x0, y),
            (x1, y),
            max(1, round(self.ESPESSURA_LINHA_BASE * escala)),
        )
        pygame.draw.circle(
            tela,
            self.COR_PONTO_FINAL,
            (x1, y),
            max(1, round(self.RAIO_PONTO_FINAL * escala)),
        )
        pygame.draw.circle(
            tela,
            self.COR_VERDE,
            (x0, y),
            max(3, round(self.RAIO_CIRCULO_INICIAL * escala)),
        )

        xp = x0 + round((x1 - x0) * self._janela.transporte.progresso)
        if xp > x0:
            pygame.draw.line(
                tela,
                self.COR_VERDE,
                (x0, y),
                (xp, y),
                max(2, round(self.ESPESSURA_PROGRESSO * escala)),
            )
            marcador = pygame.Rect(
                0,
                0,
                max(2, round(self.LARGURA_MARCADOR * escala)),
                max(6, round(self.ALTURA_MARCADOR * escala)),
            )
            marcador.center = (xp, y)
            pygame.draw.rect(
                tela,
                self.COR_VERDE,
                marcador,
                border_radius=max(1, marcador.width // 2),
            )

        fonte = self._obter_fonte(self.TAMANHO_FONTE_TIMER, escala)
        surf = fonte.render(self._janela.transporte.texto_timer(), True, self.COR_VERDE)
        tela.blit(surf, surf.get_rect(midleft=(xt, y)))
