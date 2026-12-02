from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import pygame

from .editor import PainelTextoView
from .janela import JanelaPrincipalView
from .renderizador import RenderizadorPygame


@dataclass(frozen=True)
class ConfiguracaoAplicacao:
    """Display and frame-rate configuration for the Pygame application loop."""

    largura: int = 1280
    altura: int = 720
    fps: int = 60
    titulo: str = 'Gerador Musical'


class LoopPygame:
    """Runs the Pygame window event loop decoupled from concrete controllers."""

    def __init__(
        self,
        janela: JanelaPrincipalView,
        *,
        configuracao: ConfiguracaoAplicacao | None = None,
        on_close: Callable[[], None] | None = None,
    ) -> None:
        self.janela = janela
        self.configuracao = configuracao or ConfiguracaoAplicacao()
        self._on_close = on_close
        pygame.init()
        self.renderizador = RenderizadorPygame(self.janela)
        self.alvo_foco: Literal['editor_texto', 'nome_arquivo'] | None = None
        self.janela_focada = True
        self.minimizada = False

    def executar(self) -> None:
        tela = pygame.display.set_mode(
            (self.configuracao.largura, self.configuracao.altura), pygame.RESIZABLE
        )
        pygame.key.set_repeat(400, 40)
        pygame.display.set_caption(self.configuracao.titulo)
        relogio = pygame.time.Clock()
        executando = True
        dt = 0.0

        try:
            while executando:
                for evento in pygame.event.get():
                    try:
                        if evento.type == pygame.QUIT:
                            executando = False
                        elif evento.type in (
                            pygame.WINDOWFOCUSLOST,
                            pygame.WINDOWFOCUSGAINED,
                        ):
                            self.janela_focada = (
                                evento.type == pygame.WINDOWFOCUSGAINED
                            )
                            self._sincronizar_foco_texto()
                        elif evento.type in (
                            pygame.WINDOWMINIMIZED,
                            pygame.WINDOWRESTORED,
                        ):
                            self.minimizada = evento.type == pygame.WINDOWMINIMIZED
                            self._sincronizar_foco_texto()
                        elif evento.type == pygame.MOUSEMOTION:
                            px, py = evento.pos
                            w, h = tela.get_size()
                            self.renderizador.hitbox_hover = (
                                self.janela.nome_hitbox_em(px, py, w, h)
                            )
                        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                            self._mouse_click(evento.pos, tela.get_size())
                        elif evento.type == pygame.MOUSEWHEEL:
                            delta = (
                                evento.y
                                if getattr(evento, 'flipped', False)
                                else -evento.y
                            )
                            ix, iy = self.janela.background.coordenadas_imagem(
                                *pygame.mouse.get_pos(), *tela.get_size()
                            )
                            if self.janela.background.contem_painel_instrumentos(ix, iy):
                                self.janela.background.rolar_instrumentos(delta)
                        elif evento.type == pygame.KEYDOWN:
                            self._tecla(evento)
                        elif (
                            evento.type == pygame.TEXTINPUT
                            and self.alvo_foco is not None
                            and evento.text not in ('\r', '\n')
                        ):
                            self._painel_focado().inserir_texto_cursor(evento.text)
                    except (OSError, ValueError, RuntimeError, pygame.error) as erro:
                        self.janela.definir_status(f'Entrada inválida: {erro}')

                self.janela.atualizar_relogio_piano_roll(dt)
                if not self.minimizada:
                    self.renderizador.desenhar(tela)
                    pygame.display.flip()
                dt = relogio.tick(15 if self.minimizada else self.configuracao.fps) / 1000.0
        finally:
            try:
                if self._on_close is not None:
                    self._on_close()
            finally:
                pygame.quit()

    def _mouse_click(
        self, posicao: tuple[int, int], tamanho: tuple[int, int]
    ) -> None:
        nome = self.janela.processar_clique(*posicao, *tamanho)
        self.renderizador.registrar_clique(nome)
        if nome == 'editor_texto':
            self.alvo_foco = 'editor_texto'
            self.janela.editor.definir_cursor(
                self.renderizador.cursor_na_posicao(posicao, tamanho)
            )
        elif nome == 'nome_arquivo':
            self.alvo_foco = 'nome_arquivo'
            campo = self.janela.painel_texto_por_alvo('nome_arquivo')
            campo.definir_cursor(
                self.renderizador.cursor_nome_na_posicao(posicao, tamanho)
            )
        else:
            self.alvo_foco = None
        self._sincronizar_foco_texto()

    def _sincronizar_foco_texto(self) -> None:
        ativo = (
            self.alvo_foco is not None
            and self.janela_focada
            and not self.minimizada
        )
        pygame.key.start_text_input() if ativo else pygame.key.stop_text_input()
        self.renderizador.foco_texto = ativo and self.alvo_foco == 'editor_texto'
        self.renderizador.foco_nome = ativo and self.alvo_foco == 'nome_arquivo'

    def _painel_focado(self) -> PainelTextoView:
        return self.janela.painel_texto_por_alvo(self.alvo_foco)

    def _tecla(self, evento: pygame.event.Event) -> None:
        mod = getattr(evento, 'mod', 0)
        ctrl, shift = bool(mod & pygame.KMOD_CTRL), bool(mod & pygame.KMOD_SHIFT)
        if ctrl and evento.key == pygame.K_o:
            self.janela.barra_superior.carregar_txt()
            return
        if ctrl and evento.key == pygame.K_s:
            self.janela.barra_superior.salvar_txt()
            return
        if ctrl and evento.key == pygame.K_e:
            self.janela.barra_superior.exportar_midi()
            return
        if self.alvo_foco is None:
            return

        if evento.key == pygame.K_ESCAPE:
            self.alvo_foco = None
            self._sincronizar_foco_texto()
            return

        if self.alvo_foco == 'nome_arquivo':
            if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.alvo_foco = None
                self._sincronizar_foco_texto()
                return
            if evento.key == pygame.K_TAB:
                self.alvo_foco = 'editor_texto'
                self._sincronizar_foco_texto()
                return

        editor = self._painel_focado()
        if ctrl and evento.key == pygame.K_c:
            editor.solicitar_copia()
        elif ctrl and evento.key == pygame.K_v:
            editor.solicitar_colagem()
        elif ctrl and evento.key == pygame.K_x and editor.tem_selecao():
            editor.solicitar_copia()
            editor.apagar_selecao()
        elif ctrl and evento.key == pygame.K_a:
            editor.selecionar_tudo()
        elif evento.key == pygame.K_LEFT:
            editor.mover_cursor_horizontal(-1, shift)
        elif evento.key == pygame.K_RIGHT:
            editor.mover_cursor_horizontal(1, shift)
        elif evento.key == pygame.K_UP:
            editor.mover_cursor_vertical(-1, shift)
        elif evento.key == pygame.K_DOWN:
            editor.mover_cursor_vertical(1, shift)
        elif evento.key == pygame.K_HOME:
            editor.mover_cursor_linha(False, shift)
        elif evento.key == pygame.K_END:
            editor.mover_cursor_linha(True, shift)
        elif evento.key == pygame.K_BACKSPACE:
            editor.apagar_antes_do_cursor()
        elif evento.key == pygame.K_DELETE:
            editor.apagar_depois_do_cursor()
        elif evento.key == pygame.K_RETURN:
            editor.inserir_texto_cursor('\n')
