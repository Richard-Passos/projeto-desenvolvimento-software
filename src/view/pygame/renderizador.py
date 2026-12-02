from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pygame

from .editor import PainelTextoView
from .hitboxes import Circulo
from .janela import JanelaPrincipalView


@dataclass(frozen=True)
class ConfiguracaoAplicacao:
    largura: int = 1280
    altura: int = 720
    fps: int = 60
    titulo: str = 'Gerador Musical'


class RenderizadorPygame:
    """Renders the static background and dynamic UI state over it."""

    TAMANHO_FONTE_STATUS = 28
    TAMANHO_FONTE_EDITOR = 26
    TAMANHO_FONTE_VALOR = 23
    TAMANHO_FONTE_INSTRUMENTO = 17
    TAMANHO_FONTE_MIDI = 14

    def __init__(self, janela: JanelaPrincipalView) -> None:
        self.janela = janela
        self.background = pygame.image.load(janela.background.caminho_imagem)
        if pygame.display.get_surface() is not None:
            self.background = self.background.convert()
        self._bg_cache: tuple[tuple[int, int], pygame.Surface] | None = None
        self._caminho_fonte = self._resolver_calibri()
        self._fontes_cache: dict[int, pygame.font.Font] = {}
        self._atualizar_fontes(1.0)
        self.hitbox_hover: str | None = None
        self.hitbox_pressionada: str | None = None
        self.mensagem = ''
        self.mensagem_expira = 0
        self.foco_texto = False
        self.foco_nome = False
        self._linhas_editor: list[tuple[int, str]] = []
        self._linha_rolagem = 0
        self._deslocamento_horizontal = 0
        self._deslocamento_nome = 0

    @staticmethod
    def _resolver_calibri() -> str:
        diretorio_windows = os.environ.get('WINDIR')
        if diretorio_windows:
            caminho = Path(diretorio_windows) / 'Fonts' / 'calibri.ttf'
            if caminho.is_file():
                return str(caminho)
            raise RuntimeError(f'Fonte Calibri regular não encontrada: {caminho}')
        caminho_sistema = pygame.font.match_font('Calibri')
        if caminho_sistema is None:
            raise RuntimeError('A fonte Calibri regular não está instalada.')
        return caminho_sistema

    def _obter_fonte(self, tamanho_base: int, escala: float) -> pygame.font.Font:
        tamanho = max(1, round(tamanho_base * escala))
        fonte = self._fontes_cache.get(tamanho)
        if fonte is None:
            fonte = pygame.font.Font(self._caminho_fonte, tamanho)
            self._fontes_cache[tamanho] = fonte
        return fonte

    def _atualizar_fontes(self, escala: float) -> None:
        self.fonte = self._obter_fonte(self.TAMANHO_FONTE_STATUS, escala)
        self.fonte_pequena = self._obter_fonte(self.TAMANHO_FONTE_EDITOR, escala)
        self.fonte_valor = self._obter_fonte(self.TAMANHO_FONTE_VALOR, escala)
        self.fonte_instrumento = self._obter_fonte(self.TAMANHO_FONTE_INSTRUMENTO, escala)
        self.fonte_midi = self._obter_fonte(self.TAMANHO_FONTE_MIDI, escala)

    @staticmethod
    def _pt(x: float, y: float, s: float, mx: int, my: int) -> tuple[int, int]:
        return (round(mx + x * s), round(my + y * s))

    @staticmethod
    def _rect(x: float, y: float, w: float, h: float, s: float, mx: int, my: int) -> pygame.Rect:
        return pygame.Rect(round(mx + x * s), round(my + y * s), round(w * s), round(h * s))

    def _fundo_escalado(self, dimensao: tuple[int, int]) -> pygame.Surface:
        if self._bg_cache is None or self._bg_cache[0] != dimensao:
            self._bg_cache = (dimensao, pygame.transform.smoothscale(self.background, dimensao))
        return self._bg_cache[1]

    def desenhar(self, tela: pygame.Surface) -> None:
        largura, altura = tela.get_size()
        fundo = self.janela.background
        s = min(largura / fundo.LARGURA_IMAGEM, altura / fundo.ALTURA_IMAGEM)
        self._atualizar_fontes(s)
        imagem = self._fundo_escalado((round(fundo.LARGURA_IMAGEM * s), round(fundo.ALTURA_IMAGEM * s)))
        mx = (largura - imagem.get_width()) // 2
        my = (altura - imagem.get_height()) // 2
        tela.fill((12, 12, 12))
        tela.blit(imagem, (mx, my))

        self._desenhar_voz_selecionada(tela, s, mx, my)
        self._desenhar_hitbox(tela, s, mx, my)
        self._desenhar_nome_arquivo(tela, s, mx, my)
        self._desenhar_texto(tela, s, mx, my)
        self._desenhar_instrumentos(tela, s, mx, my)
        self._desenhar_teclado(tela, s, mx, my)
        self._desenhar_valores_controles(tela, s, mx, my)
        self._desenhar_resumo_vozes(tela, s, mx, my)
        self._desenhar_estado(tela, s, mx, my)

    def registrar_clique(self, nome: str | None) -> None:
        self.hitbox_pressionada = nome
        self.mensagem = f"Clique: {nome or 'nenhuma hitbox'}"
        self.mensagem_expira = pygame.time.get_ticks() + 1200

    def _desenhar_hitbox(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        nome = self.hitbox_hover or self.hitbox_pressionada
        if nome is None:
            return
        hitbox = next((item for item in self.janela.background.hitboxes if item.nome == nome), None)
        if hitbox is None:
            return
        camada = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        area = hitbox.area
        if isinstance(area, Circulo):
            centro = self._pt(area.centro_x, area.centro_y, s, mx, my)
            raio = max(1, round(area.raio * s))
            pygame.draw.circle(camada, (150, 255, 70, 55), centro, raio)
            pygame.draw.circle(camada, (180, 255, 90, 190), centro, raio, width=2)
        else:
            rect = self._rect(area.esquerda, area.topo, area.largura, area.altura, s, mx, my)
            pygame.draw.rect(camada, (150, 255, 70, 55), rect, border_radius=8)
            pygame.draw.rect(camada, (180, 255, 90, 190), rect, width=2, border_radius=8)
        tela.blit(camada, (0, 0))

    def _desenhar_voz_selecionada(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        fundo = self.janela.background
        topo = fundo.TOPO_PRIMEIRA_VOZ + self.janela.vozes.voz_ativa * fundo.PASSO_ENTRE_VOZES
        camada = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        rect = self._rect(1180, topo, 680, fundo.ALTURA_HITBOX_VOZ, s, mx, my)
        pygame.draw.rect(camada, (190, 255, 90, 210), rect, width=2, border_radius=8)
        tela.blit(camada, (0, 0))

    def _desenhar_texto(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        editor = self.janela.editor
        texto = editor.texto()
        area = self._rect(55, 150, 1110, 240, s, mx, my)
        clip = tela.get_clip()
        tela.set_clip(area)

        linhas: list[tuple[int, str]] = []
        offset = 0
        for linha in texto.split('\n'):
            linhas.append((offset, linha))
            offset += len(linha) + 1
        self._linhas_editor = linhas

        cursor = editor.posicao_cursor()
        linha_cursor = texto[:cursor].count('\n')
        inicio_cursor, texto_cursor = linhas[linha_cursor]
        coluna_cursor = cursor - inicio_cursor

        linha_altura = max(1, round(42 * s))
        y_texto = round(my + 175 * s)
        altura_fonte = self.fonte_pequena.get_height()
        linhas_visiveis = max(1, (area.bottom - y_texto - altura_fonte) // linha_altura + 1)
        self._linha_rolagem = max(
            min(self._linha_rolagem, linha_cursor),
            linha_cursor - linhas_visiveis + 1,
        )

        x_base = round(mx + 70 * s)
        largura_visivel = max(1, area.right - x_base)
        px_cursor = self.fonte_pequena.size(texto_cursor[:coluna_cursor])[0]
        if px_cursor < self._deslocamento_horizontal:
            self._deslocamento_horizontal = px_cursor
        elif px_cursor >= self._deslocamento_horizontal + largura_visivel:
            self._deslocamento_horizontal = px_cursor - largura_visivel + self.fonte_pequena.size('M')[0]
        self._deslocamento_horizontal = max(0, self._deslocamento_horizontal)
        x_texto = x_base - self._deslocamento_horizontal

        try:
            selecao = editor.intervalo_selecao()
            erros_por_linha: dict[int, list[tuple[int, int]]] = {}
            for err_linha, err_ini, err_fim in editor.erros():
                erros_por_linha.setdefault(err_linha, []).append((err_ini, err_fim))
            for idx, (inicio, linha) in enumerate(linhas):
                y = y_texto + (idx - self._linha_rolagem) * linha_altura
                if y + altura_fonte <= area.top or y >= area.bottom:
                    continue
                for err_ini, err_fim in erros_por_linha.get(idx, ()):
                    c1 = max(0, min(err_ini, len(linha)))
                    c2 = min(len(linha), err_fim + 1 if err_fim < len(linha) else err_fim)
                    if c1 < c2:
                        ex1 = x_texto + self.fonte_pequena.size(linha[:c1])[0]
                        ex2 = x_texto + self.fonte_pequena.size(linha[:c2])[0]
                        larg = max(4, ex2 - ex1)
                    else:
                        ex1 = x_texto
                        larg = max(8, round(12 * s))
                    pygame.draw.rect(tela, (125, 36, 36), (ex1, y, larg, altura_fonte))
                    pygame.draw.line(
                        tela,
                        (255, 95, 95),
                        (ex1, y + altura_fonte - 1),
                        (ex1 + larg, y + altura_fonte - 1),
                        max(1, round(2 * s)),
                    )
                if selecao is not None:
                    a = max(0, selecao[0] - inicio)
                    b = min(len(linha), selecao[1] - inicio)
                    if a < b:
                        x1 = x_texto + self.fonte_pequena.size(linha[:a])[0]
                        x2 = x_texto + self.fonte_pequena.size(linha[:b])[0]
                        pygame.draw.rect(tela, (65, 105, 38), (x1, y, max(2, x2 - x1), altura_fonte))
                tela.blit(self.fonte_pequena.render(linha, True, (190, 255, 90)), (x_texto, y))
                if self.foco_texto and idx == linha_cursor and pygame.time.get_ticks() % 1000 < 500:
                    xc = x_texto + self.fonte_pequena.size(linha[:coluna_cursor])[0]
                    pygame.draw.line(tela, (190, 255, 90), (xc, y), (xc, y + altura_fonte), max(1, round(s)))
        finally:
            tela.set_clip(clip)

    def _desenhar_nome_arquivo(
        self, tela: pygame.Surface, s: float, mx: int, my: int
    ) -> None:
        campo = self.janela.barra_superior.campo_nome
        area = self._rect(55, 99, 968, 31, s, mx, my)
        cor_borda = (190, 255, 90) if self.foco_nome else (105, 130, 62)
        pygame.draw.rect(tela, (20, 25, 19), area, border_radius=max(2, round(3 * s)))
        pygame.draw.rect(
            tela,
            cor_borda,
            area,
            width=max(1, round(2 * s if self.foco_nome else s)),
            border_radius=max(2, round(3 * s)),
        )

        clip = tela.get_clip()
        tela.set_clip(area)
        try:
            texto = campo.texto()
            fonte = self.fonte_pequena
            x_base = round(mx + 65 * s)
            y_texto = area.y + max(0, (area.height - fonte.get_height()) // 2)
            largura_visivel = max(1, area.right - x_base - round(6 * s))
            cursor = campo.posicao_cursor()
            px_cursor = fonte.size(texto[:cursor])[0]
            if px_cursor < self._deslocamento_nome:
                self._deslocamento_nome = px_cursor
            elif px_cursor >= self._deslocamento_nome + largura_visivel:
                self._deslocamento_nome = px_cursor - largura_visivel + fonte.size('M')[0]
            self._deslocamento_nome = max(0, self._deslocamento_nome)
            x_texto = x_base - self._deslocamento_nome

            if not texto and not self.foco_nome:
                texto_renderizado = 'composicao'
                cor_texto = (125, 135, 117)
            else:
                texto_renderizado = texto
                cor_texto = (190, 255, 90)

            selecao = campo.intervalo_selecao()
            if selecao is not None:
                x1 = x_texto + fonte.size(texto[:selecao[0]])[0]
                x2 = x_texto + fonte.size(texto[:selecao[1]])[0]
                pygame.draw.rect(
                    tela,
                    (65, 105, 38),
                    (x1, y_texto, max(2, x2 - x1), fonte.get_height()),
                )

            tela.blit(
                fonte.render(texto_renderizado, True, cor_texto),
                (x_texto, y_texto),
            )
            if self.foco_nome and pygame.time.get_ticks() % 1000 < 500:
                x_cursor = x_texto + px_cursor
                pygame.draw.line(
                    tela,
                    (190, 255, 90),
                    (x_cursor, y_texto),
                    (x_cursor, y_texto + fonte.get_height()),
                    max(1, round(s)),
                )
        finally:
            tela.set_clip(clip)

    def cursor_na_posicao(self, posicao: tuple[int, int], tamanho: tuple[int, int]) -> int:
        if not self._linhas_editor:
            return self.janela.editor.posicao_cursor()
        largura, altura = tamanho
        fundo = self.janela.background
        s = min(largura / fundo.LARGURA_IMAGEM, altura / fundo.ALTURA_IMAGEM)
        mx = (largura - fundo.LARGURA_IMAGEM * s) / 2
        my = (altura - fundo.ALTURA_IMAGEM * s) / 2
        self._atualizar_fontes(s)
        linha_altura = max(1, round(42 * s))
        linha = round((posicao[1] - round(my + 175 * s)) / linha_altura) + self._linha_rolagem
        inicio, texto = self._linhas_editor[max(0, min(linha, len(self._linhas_editor) - 1))]
        x_alvo = posicao[0] - round(mx + 70 * s) + self._deslocamento_horizontal
        return inicio + self._coluna_mais_proxima(texto, x_alvo)

    def cursor_nome_na_posicao(
        self, posicao: tuple[int, int], tamanho: tuple[int, int]
    ) -> int:
        largura, altura = tamanho
        fundo = self.janela.background
        s = min(largura / fundo.LARGURA_IMAGEM, altura / fundo.ALTURA_IMAGEM)
        mx = (largura - fundo.LARGURA_IMAGEM * s) / 2
        self._atualizar_fontes(s)
        x_alvo = posicao[0] - round(mx + 65 * s) + self._deslocamento_nome
        return self._coluna_mais_proxima(
            self.janela.barra_superior.campo_nome.texto(),
            x_alvo,
            self.fonte_pequena,
        )

    def _coluna_mais_proxima(
        self, texto: str, x: int, fonte: pygame.font.Font | None = None
    ) -> int:
        fonte = self.fonte_pequena if fonte is None else fonte
        esq, dir_ = 0, len(texto)
        while esq < dir_:
            meio = (esq + dir_) // 2
            if fonte.size(texto[:meio])[0] < x:
                esq = meio + 1
            else:
                dir_ = meio
        if 0 < esq < len(texto):
            w_cur = fonte.size(texto[:esq])[0]
            w_ant = fonte.size(texto[: esq - 1])[0]
            if abs(x - w_ant) < abs(x - w_cur):
                esq -= 1
        return esq

    def _desenhar_instrumentos(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        fundo = self.janela.background
        grade_w = (fundo.INSTRUMENTOS_COLUNAS - 1) * fundo.INSTRUMENTO_PASSO_X + fundo.INSTRUMENTO_LARGURA
        grade_h = (fundo.INSTRUMENTOS_LINHAS - 1) * fundo.INSTRUMENTO_PASSO_Y + fundo.INSTRUMENTO_ALTURA
        clip = tela.get_clip()
        tela.set_clip(self._rect(fundo.INSTRUMENTO_ESQUERDA, fundo.INSTRUMENTO_TOPO, grade_w, grade_h, s, mx, my))
        selecionado_id = self.janela.vozes.voz(self.janela.vozes.voz_ativa).estado.instrumento
        largura_texto = max(1, round((fundo.INSTRUMENTO_LARGURA - 14) * s))
        raio = max(2, round(5 * s))
        try:
            for idx in range(fundo.INSTRUMENTOS_COLUNAS * fundo.INSTRUMENTOS_LINHAS):
                prog = fundo.instrumento_id_visivel(idx)
                if prog is None:
                    continue
                item = self.janela.instrumentos.instrumento(prog)
                linha, coluna = divmod(idx, fundo.INSTRUMENTOS_COLUNAS)
                gx = fundo.INSTRUMENTO_ESQUERDA + coluna * fundo.INSTRUMENTO_PASSO_X
                gy = fundo.INSTRUMENTO_TOPO + linha * fundo.INSTRUMENTO_PASSO_Y
                cartao = self._rect(gx, gy, fundo.INSTRUMENTO_LARGURA, fundo.INSTRUMENTO_ALTURA, s, mx, my)
                selecionado = prog == selecionado_id
                sob_mouse = self.hitbox_hover == f'instrumento_{idx}'
                cor_fundo = (38, 48, 30) if selecionado else ((44, 44, 44) if sob_mouse else (27, 27, 27))
                cor_borda = (178, 242, 92) if selecionado else ((120, 160, 75) if sob_mouse else (48, 48, 48))
                pygame.draw.rect(tela, cor_fundo, cartao, border_radius=raio)
                pygame.draw.rect(tela, cor_borda, cartao, width=max(1, round(s)), border_radius=raio)
                nome = item.name()
                while nome and self.fonte_instrumento.size(f'{nome}...')[0] > largura_texto:
                    nome = nome[:-1]
                if nome != item.name():
                    nome = f'{nome.rstrip()}...'
                tela.blit(self.fonte_instrumento.render(nome, True, (225, 225, 225)), (cartao.x + round(7 * s), cartao.y + round(5 * s)))
                tela.blit(self.fonte_midi.render(f'MIDI #{prog + 1:02d}', True, (150, 150, 150)), (cartao.x + round(7 * s), cartao.y + round(25 * s)))
        finally:
            tela.set_clip(clip)

        total_linhas = (len(self.janela.instrumentos.instrumentos) + fundo.INSTRUMENTOS_COLUNAS - 1) // fundo.INSTRUMENTOS_COLUNAS
        desloc_max = max(0, total_linhas - fundo.INSTRUMENTOS_LINHAS)
        trilho = self._rect(1867, 92, max(2 / s, 7), 410, s, mx, my)
        pygame.draw.rect(tela, (35, 43, 29), trilho, border_radius=trilho.width)
        alt_ind = max(round(28 * s), round(trilho.height * fundo.INSTRUMENTOS_LINHAS / max(1, total_linhas)))
        desloc_ind = round(max(0, trilho.height - alt_ind) * fundo.linha_rolagem_instrumentos / desloc_max) if desloc_max else 0
        pygame.draw.rect(tela, (151, 211, 85), pygame.Rect(trilho.x, trilho.y + desloc_ind, trilho.width, alt_ind), border_radius=trilho.width)

    def _desenhar_teclado(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        fundo = self.janela.background
        for idx, (_, simbolo) in enumerate(self.janela.teclado_virtual.atalhos_visuais()):
            centro = self._pt(fundo.TECLADO_ESQUERDA + idx * fundo.TECLADO_PASSO_X + fundo.TECLADO_LARGURA / 2, fundo.TECLADO_TOPO + 24, s, mx, my)
            surf = self.fonte_pequena.render(simbolo, True, (58, 58, 58))
            tela.blit(surf, surf.get_rect(center=centro))

    def _desenhar_valores_controles(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        t = self.janela.transporte
        for valor, x, y in ((t.volume, 1308, 983), (t.bpm, 1538, 982), (t.oitava, 1768, 987)):
            surf = self.fonte_valor.render(str(valor), True, (190, 255, 90))
            tela.blit(surf, surf.get_rect(center=self._pt(x, y, s, mx, my)))

    def _desenhar_resumo_vozes(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        fundo = self.janela.background
        cor = (190, 255, 90)
        for idx in range(4):
            estado = self.janela.vozes.voz(idx).estado
            nome = self.janela.instrumentos.instrumento(estado.instrumento).name()
            nome_curto = nome if len(nome) <= 16 else f'{nome[:15]}...'
            topo = fundo.TOPO_PRIMEIRA_VOZ + idx * fundo.PASSO_ENTRE_VOZES
            for texto, x in ((nome_curto, 1325), (f'{estado.instrumento + 1:02d}', 1510)):
                surf = self.fonte_valor.render(texto, True, cor)
                tela.blit(surf, surf.get_rect(midleft=self._pt(x, topo + 37, s, mx, my)))
            cy = topo + fundo.DESLOCAMENTO_VERTICAL_CONTROLES_VOZ
            for texto, x in ((str(estado.oitava), 1661), (str(estado.volume), 1811)):
                surf = self.fonte_valor.render(texto, True, cor)
                tela.blit(surf, surf.get_rect(center=self._pt(x, cy, s, mx, my)))

    def _desenhar_estado(self, tela: pygame.Surface, s: float, mx: int, my: int) -> None:
        mensagem = self.janela.status or self.mensagem
        if pygame.time.get_ticks() > self.mensagem_expira and not self.janela.status:
            return
        surf = self.fonte.render(mensagem, True, (210, 255, 120))
        tela.blit(surf, surf.get_rect(center=self._pt(self.janela.background.LARGURA_IMAGEM / 2, 42, s, mx, my)))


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
        tela = pygame.display.set_mode((self.configuracao.largura, self.configuracao.altura), pygame.RESIZABLE)
        pygame.key.set_repeat(400, 40)
        pygame.display.set_caption(self.configuracao.titulo)
        relogio = pygame.time.Clock()
        executando = True

        try:
            while executando:
                for evento in pygame.event.get():
                    try:
                        if evento.type == pygame.QUIT:
                            executando = False
                        elif evento.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWFOCUSGAINED):
                            self.janela_focada = evento.type == pygame.WINDOWFOCUSGAINED
                            self._sincronizar_foco_texto()
                        elif evento.type in (pygame.WINDOWMINIMIZED, pygame.WINDOWRESTORED):
                            self.minimizada = evento.type == pygame.WINDOWMINIMIZED
                            self._sincronizar_foco_texto()
                        elif evento.type == pygame.MOUSEMOTION:
                            px, py = evento.pos
                            w, h = tela.get_size()
                            self.renderizador.hitbox_hover = self.janela.nome_hitbox_em(px, py, w, h)
                        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                            self._mouse_click(evento.pos, tela.get_size())
                        elif evento.type == pygame.MOUSEWHEEL:
                            delta = evento.y if getattr(evento, 'flipped', False) else -evento.y
                            ix, iy = self.janela.background.coordenadas_imagem(*pygame.mouse.get_pos(), *tela.get_size())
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

                if not self.minimizada:
                    self.renderizador.desenhar(tela)
                    pygame.display.flip()
                relogio.tick(15 if self.minimizada else self.configuracao.fps)
        finally:
            try:
                if self._on_close is not None:
                    self._on_close()
            finally:
                pygame.quit()

    def _mouse_click(self, posicao: tuple[int, int], tamanho: tuple[int, int]) -> None:
        nome = self.janela.processar_clique(*posicao, *tamanho)
        self.renderizador.registrar_clique(nome)
        if nome == 'editor_texto':
            self.alvo_foco = 'editor_texto'
            self.janela.editor.definir_cursor(self.renderizador.cursor_na_posicao(posicao, tamanho))
        elif nome == 'nome_arquivo':
            self.alvo_foco = 'nome_arquivo'
            campo = self.janela.barra_superior.campo_nome
            campo.definir_cursor(
                self.renderizador.cursor_nome_na_posicao(posicao, tamanho)
            )
        else:
            self.alvo_foco = None
        self._sincronizar_foco_texto()

    def _sincronizar_foco_texto(self) -> None:
        ativo = self.alvo_foco is not None and self.janela_focada and not self.minimizada
        pygame.key.start_text_input() if ativo else pygame.key.stop_text_input()
        self.renderizador.foco_texto = ativo and self.alvo_foco == 'editor_texto'
        self.renderizador.foco_nome = ativo and self.alvo_foco == 'nome_arquivo'

    def _painel_focado(self) -> PainelTextoView:
        if self.alvo_foco == 'nome_arquivo':
            return self.janela.barra_superior.campo_nome
        return self.janela.editor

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
