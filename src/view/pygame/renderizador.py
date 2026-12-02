from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pygame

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
        self._caminho_fonte = self._resolver_calibri()
        self._fontes_cache: dict[int, pygame.font.Font] = {}
        self._atualizar_fontes(1.0)
        self.hitbox_hover: str | None = None
        self.hitbox_pressionada: str | None = None
        self.mensagem = ''
        self.mensagem_expira = 0
        self.foco_texto = False
        self._linhas_editor: list[tuple[int, str]] = []
        self._linha_rolagem = 0
        self._deslocamento_horizontal = 0

    @staticmethod
    def _resolver_calibri() -> str:
        diretorio_windows = os.environ.get('WINDIR')
        if diretorio_windows:
            caminho_fonte_windows = (
                Path(diretorio_windows) / 'Fonts' / 'calibri.ttf'
            )
            if caminho_fonte_windows.is_file():
                return str(caminho_fonte_windows)
            raise RuntimeError(
                f'Fonte Calibri regular não encontrada: {caminho_fonte_windows}'
            )

        caminho_fonte_sistema = pygame.font.match_font('Calibri')
        if caminho_fonte_sistema is None:
            raise RuntimeError('A fonte Calibri regular não está instalada.')
        return caminho_fonte_sistema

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
        self.fonte_instrumento = self._obter_fonte(
            self.TAMANHO_FONTE_INSTRUMENTO, escala
        )
        self.fonte_midi = self._obter_fonte(self.TAMANHO_FONTE_MIDI, escala)

    def desenhar(self, tela: pygame.Surface) -> None:
        largura, altura = tela.get_size()
        fundo = self.janela.background
        escala = min(largura / fundo.LARGURA_IMAGEM, altura / fundo.ALTURA_IMAGEM)
        self._atualizar_fontes(escala)
        imagem = pygame.transform.smoothscale(
            self.background,
            (
                round(fundo.LARGURA_IMAGEM * escala),
                round(fundo.ALTURA_IMAGEM * escala),
            ),
        )
        margem_x = (largura - imagem.get_width()) // 2
        margem_y = (altura - imagem.get_height()) // 2
        tela.fill((12, 12, 12))
        tela.blit(imagem, (margem_x, margem_y))

        self._desenhar_voz_selecionada(tela, escala, margem_x, margem_y)
        self._desenhar_hitbox(tela, escala, margem_x, margem_y)
        self._desenhar_texto(tela, escala, margem_x, margem_y)
        self._desenhar_instrumentos(tela, escala, margem_x, margem_y)
        self._desenhar_teclado(tela, escala, margem_x, margem_y)
        self._desenhar_valores_controles(tela, escala, margem_x, margem_y)
        self._desenhar_resumo_vozes(tela, escala, margem_x, margem_y)
        self._desenhar_estado(tela, escala, margem_x, margem_y)

    def registrar_clique(self, nome: str | None) -> None:
        self.hitbox_pressionada = nome
        self.mensagem = f"Clique: {nome or 'nenhuma hitbox'}"
        self.mensagem_expira = pygame.time.get_ticks() + 1200

    def _desenhar_hitbox(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        nome = self.hitbox_hover or self.hitbox_pressionada
        if nome is None:
            return
        hitbox = next(
            (item for item in self.janela.background.hitboxes if item.nome == nome),
            None,
        )
        if hitbox is None:
            return
        area = hitbox.area
        camada = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        if isinstance(area, Circulo):
            centro = (
                round(margem_x + area.centro_x * escala),
                round(margem_y + area.centro_y * escala),
            )
            raio = max(1, round(area.raio * escala))
            pygame.draw.circle(camada, (150, 255, 70, 55), centro, raio)
            pygame.draw.circle(camada, (180, 255, 90, 190), centro, raio, width=2)
        else:
            retangulo = pygame.Rect(
                round(margem_x + area.esquerda * escala),
                round(margem_y + area.topo * escala),
                round(area.largura * escala),
                round(area.altura * escala),
            )
            pygame.draw.rect(camada, (150, 255, 70, 55), retangulo, border_radius=8)
            pygame.draw.rect(
                camada, (180, 255, 90, 190), retangulo, width=2, border_radius=8
            )
        tela.blit(camada, (0, 0))

    def _desenhar_voz_selecionada(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        fundo = self.janela.background
        topo = fundo.TOPO_PRIMEIRA_VOZ + (
            self.janela.vozes.voz_ativa * fundo.PASSO_ENTRE_VOZES
        )
        retangulo = pygame.Rect(
            round(margem_x + 1180 * escala),
            round(margem_y + topo * escala),
            round(680 * escala),
            round(fundo.ALTURA_HITBOX_VOZ * escala),
        )
        camada = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        pygame.draw.rect(camada, (190, 255, 90, 210), retangulo, width=2, border_radius=8)
        tela.blit(camada, (0, 0))

    def _desenhar_texto(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        self._atualizar_fontes(escala)
        editor = self.janela.editor
        texto = editor.texto()
        area_editor = pygame.Rect(
            round(margem_x + 55 * escala),
            round(margem_y + 150 * escala),
            round(1110 * escala),
            round(240 * escala),
        )
        clip_anterior = tela.get_clip()
        tela.set_clip(area_editor)

        linhas_editor: list[tuple[int, str]] = []
        deslocamento = 0
        for linha in texto.split('\n'):
            linhas_editor.append((deslocamento, linha))
            deslocamento += len(linha) + 1
        self._linhas_editor = linhas_editor

        cursor = editor.posicao_cursor()
        linha_global_cursor = texto[:cursor].count('\n')
        inicio_cursor, texto_cursor = linhas_editor[linha_global_cursor]
        coluna_cursor = cursor - inicio_cursor

        linha_altura = max(1, round(42 * escala))
        y_texto = round(margem_y + 175 * escala)
        altura_fonte = self.fonte_pequena.get_height()
        linhas_visiveis = max(
            1, (area_editor.bottom - y_texto - altura_fonte) // linha_altura + 1
        )
        if linha_global_cursor < self._linha_rolagem:
            self._linha_rolagem = linha_global_cursor
        elif linha_global_cursor >= self._linha_rolagem + linhas_visiveis:
            self._linha_rolagem = linha_global_cursor - linhas_visiveis + 1

        x_texto = round(margem_x + 70 * escala)
        largura_visivel = max(1, area_editor.right - x_texto)
        pixels_cursor = self.fonte_pequena.size(texto_cursor[:coluna_cursor])[0]
        if pixels_cursor < self._deslocamento_horizontal:
            self._deslocamento_horizontal = pixels_cursor
        elif pixels_cursor >= self._deslocamento_horizontal + largura_visivel:
            self._deslocamento_horizontal = (
                pixels_cursor - largura_visivel + self.fonte_pequena.size('M')[0]
            )
        self._deslocamento_horizontal = max(0, self._deslocamento_horizontal)
        x_texto -= self._deslocamento_horizontal

        try:
            for indice_linha, (inicio, linha) in enumerate(linhas_editor):
                y = y_texto + (indice_linha - self._linha_rolagem) * linha_altura
                if y + altura_fonte <= area_editor.top or y >= area_editor.bottom:
                    continue
                selecao = editor.intervalo_selecao()
                if selecao is not None:
                    inicio_selecao, fim_selecao = selecao
                    inicio_linha = max(0, inicio_selecao - inicio)
                    fim_linha = min(len(linha), fim_selecao - inicio)
                    if inicio_linha < fim_linha:
                        x_inicio = x_texto + self.fonte_pequena.size(
                            linha[:inicio_linha]
                        )[0]
                        x_fim = x_texto + self.fonte_pequena.size(
                            linha[:fim_linha]
                        )[0]
                        pygame.draw.rect(
                            tela,
                            (65, 105, 38),
                            (x_inicio, y, max(2, x_fim - x_inicio), altura_fonte),
                        )

                superficie = self.fonte_pequena.render(linha, True, (190, 255, 90))
                tela.blit(superficie, (x_texto, y))
                if (
                    self.foco_texto
                    and indice_linha == linha_global_cursor
                    and pygame.time.get_ticks() % 1000 < 500
                ):
                    x_cursor = x_texto + self.fonte_pequena.size(
                        linha[:coluna_cursor]
                    )[0]
                    pygame.draw.line(
                        tela,
                        (190, 255, 90),
                        (x_cursor, y),
                        (x_cursor, y + altura_fonte),
                        max(1, round(escala)),
                    )
        finally:
            tela.set_clip(clip_anterior)

    def cursor_na_posicao(
        self, posicao: tuple[int, int], tamanho: tuple[int, int]
    ) -> int:
        if not self._linhas_editor:
            return self.janela.editor.posicao_cursor()
        largura, altura = tamanho
        fundo = self.janela.background
        escala = min(largura / fundo.LARGURA_IMAGEM, altura / fundo.ALTURA_IMAGEM)
        margem_x = (largura - fundo.LARGURA_IMAGEM * escala) / 2
        margem_y = (altura - fundo.ALTURA_IMAGEM * escala) / 2
        self._atualizar_fontes(escala)
        linha_altura = max(1, round(42 * escala))
        y_texto = round(margem_y + 175 * escala)
        linha = round((posicao[1] - y_texto) / linha_altura) + self._linha_rolagem
        linha = max(0, min(linha, len(self._linhas_editor) - 1))
        inicio, texto = self._linhas_editor[linha]
        x_texto = round(margem_x + 70 * escala)
        x_alvo = posicao[0] - x_texto + self._deslocamento_horizontal
        return inicio + self._coluna_mais_proxima(texto, x_alvo)

    def _coluna_mais_proxima(self, texto: str, x: int) -> int:
        esquerda = 0
        direita = len(texto)
        while esquerda < direita:
            meio = (esquerda + direita) // 2
            if self.fonte_pequena.size(texto[:meio])[0] < x:
                esquerda = meio + 1
            else:
                direita = meio

        if 0 < esquerda < len(texto):
            largura_atual = self.fonte_pequena.size(texto[:esquerda])[0]
            largura_anterior = self.fonte_pequena.size(texto[: esquerda - 1])[0]
            if abs(x - largura_anterior) < abs(x - largura_atual):
                esquerda -= 1
        return esquerda

    def _desenhar_instrumentos(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        self._atualizar_fontes(escala)
        fundo = self.janela.background
        area_grade = pygame.Rect(
            round(margem_x + fundo.INSTRUMENTO_ESQUERDA * escala),
            round(margem_y + fundo.INSTRUMENTO_TOPO * escala),
            round(
                (
                    (fundo.INSTRUMENTOS_COLUNAS - 1) * fundo.INSTRUMENTO_PASSO_X
                    + fundo.INSTRUMENTO_LARGURA
                )
                * escala
            ),
            round(
                (
                    (fundo.INSTRUMENTOS_LINHAS - 1) * fundo.INSTRUMENTO_PASSO_Y
                    + fundo.INSTRUMENTO_ALTURA
                )
                * escala
            ),
        )
        clip_anterior = tela.get_clip()
        tela.set_clip(area_grade)
        voz_ativa = self.janela.vozes.voz_ativa
        programa_selecionado = self.janela.vozes.voz(voz_ativa).estado.instrumento
        try:
            total_visivel = fundo.INSTRUMENTOS_COLUNAS * fundo.INSTRUMENTOS_LINHAS
            for indice_visivel in range(total_visivel):
                programa_midi = fundo.instrumento_id_visivel(indice_visivel)
                if programa_midi is None:
                    continue
                instrumento = self.janela.instrumentos.instrumento(programa_midi)
                linha, coluna = divmod(indice_visivel, fundo.INSTRUMENTOS_COLUNAS)
                x = margem_x + round(
                    (fundo.INSTRUMENTO_ESQUERDA + coluna * fundo.INSTRUMENTO_PASSO_X)
                    * escala
                )
                y = margem_y + round(
                    (fundo.INSTRUMENTO_TOPO + linha * fundo.INSTRUMENTO_PASSO_Y)
                    * escala
                )
                cartao = pygame.Rect(
                    x,
                    y,
                    round(fundo.INSTRUMENTO_LARGURA * escala),
                    round(fundo.INSTRUMENTO_ALTURA * escala),
                )
                selecionado = programa_midi == programa_selecionado
                sob_mouse = self.hitbox_hover == f'instrumento_{indice_visivel}'
                cor_fundo = (38, 48, 30) if selecionado else (27, 27, 27)
                cor_borda = (178, 242, 92) if selecionado else (48, 48, 48)
                if sob_mouse and not selecionado:
                    cor_fundo = (44, 44, 44)
                    cor_borda = (120, 160, 75)
                raio = max(2, round(5 * escala))
                pygame.draw.rect(tela, cor_fundo, cartao, border_radius=raio)
                pygame.draw.rect(
                    tela,
                    cor_borda,
                    cartao,
                    width=max(1, round(escala)),
                    border_radius=raio,
                )
                largura_texto = max(
                    1, round(fundo.INSTRUMENTO_LARGURA * escala - 14 * escala)
                )
                nome = instrumento.nome
                while (
                    nome
                    and self.fonte_instrumento.size(f'{nome}...')[0] > largura_texto
                ):
                    nome = nome[:-1]
                if nome != instrumento.nome:
                    nome = f'{nome.rstrip()}...'
                texto_nome = self.fonte_instrumento.render(nome, True, (225, 225, 225))
                texto_midi = self.fonte_midi.render(
                    f'MIDI #{instrumento.programa_midi + 1:02d}', True, (150, 150, 150)
                )
                tela.blit(
                    texto_nome, (x + round(7 * escala), y + round(5 * escala))
                )
                tela.blit(
                    texto_midi, (x + round(7 * escala), y + round(25 * escala))
                )
        finally:
            tela.set_clip(clip_anterior)

        self._desenhar_rolagem_instrumentos(tela, escala, margem_x, margem_y)

    def _desenhar_rolagem_instrumentos(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        fundo = self.janela.background
        total_instrumentos = len(self.janela.instrumentos.instrumentos)
        total_linhas = (
            total_instrumentos + fundo.INSTRUMENTOS_COLUNAS - 1
        ) // fundo.INSTRUMENTOS_COLUNAS
        deslocamento_maximo = max(0, total_linhas - fundo.INSTRUMENTOS_LINHAS)
        trilho_x = round(margem_x + 1867 * escala)
        trilho_y = round(margem_y + 92 * escala)
        trilho_largura = max(2, round(7 * escala))
        trilho_altura = round(410 * escala)
        trilho = pygame.Rect(trilho_x, trilho_y, trilho_largura, trilho_altura)
        pygame.draw.rect(tela, (35, 43, 29), trilho, border_radius=trilho_largura)
        altura_indicador = max(
            round(28 * escala),
            round(trilho_altura * fundo.INSTRUMENTOS_LINHAS / max(1, total_linhas)),
        )
        espaco_indicador = max(0, trilho_altura - altura_indicador)
        deslocamento_indicador = (
            round(
                espaco_indicador
                * fundo.linha_rolagem_instrumentos
                / deslocamento_maximo
            )
            if deslocamento_maximo
            else 0
        )
        indicador = pygame.Rect(
            trilho_x,
            trilho_y + deslocamento_indicador,
            trilho_largura,
            altura_indicador,
        )
        pygame.draw.rect(
            tela, (151, 211, 85), indicador, border_radius=trilho_largura
        )

    def _desenhar_teclado(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        fundo = self.janela.background
        fonte = self._obter_fonte(self.TAMANHO_FONTE_EDITOR, escala)
        for indice, (_, simbolo) in enumerate(
            self.janela.teclado_virtual.atalhos_visuais()
        ):
            centro_x = margem_x + round(
                (
                    fundo.TECLADO_ESQUERDA
                    + indice * fundo.TECLADO_PASSO_X
                    + fundo.TECLADO_LARGURA / 2
                )
                * escala
            )
            y = margem_y + round((fundo.TECLADO_TOPO + 24) * escala)
            superficie = fonte.render(simbolo, True, (58, 58, 58))
            tela.blit(superficie, superficie.get_rect(center=(centro_x, y)))

    def _desenhar_valores_controles(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        self._atualizar_fontes(escala)
        cor_valor = (190, 255, 90)
        transporte = self.janela.transporte
        for valor, x, y in (
            (transporte.volume, 1308, 983),
            (transporte.bpm, 1538, 982),
            (transporte.oitava, 1768, 987),
        ):
            superficie = self.fonte_valor.render(str(valor), True, cor_valor)
            centro = (round(margem_x + x * escala), round(margem_y + y * escala))
            tela.blit(superficie, superficie.get_rect(center=centro))

    def _desenhar_resumo_vozes(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        self._atualizar_fontes(escala)
        cor = (190, 255, 90)
        colunas = (1325, 1510, 1661, 1811)
        fundo = self.janela.background
        for indice in range(4):
            estado = self.janela.vozes.voz(indice).estado
            instrumento = self.janela.instrumentos.instrumento(estado.instrumento)
            topo = fundo.TOPO_PRIMEIRA_VOZ + indice * fundo.PASSO_ENTRE_VOZES
            valores = (
                self._abreviar_instrumento(instrumento.nome),
                f'{instrumento.programa_midi + 1:02d}',
                str(estado.oitava),
                str(estado.volume),
            )
            for valor, x in zip(valores[:2], colunas[:2]):
                superficie = self.fonte_valor.render(valor, True, cor)
                posicao = (
                    round(margem_x + x * escala),
                    round(margem_y + (topo + 37) * escala),
                )
                tela.blit(superficie, superficie.get_rect(midleft=posicao))
            for valor, x in zip(valores[2:], colunas[2:]):
                superficie = self.fonte_valor.render(valor, True, cor)
                centro_y = topo + fundo.DESLOCAMENTO_VERTICAL_CONTROLES_VOZ
                centro = (
                    round(margem_x + x * escala),
                    round(margem_y + centro_y * escala),
                )
                tela.blit(superficie, superficie.get_rect(center=centro))

    @staticmethod
    def _abreviar_instrumento(nome: str) -> str:
        limite = 16
        return nome if len(nome) <= limite else f'{nome[: limite - 1]}...'

    def _desenhar_estado(
        self, tela: pygame.Surface, escala: float, margem_x: int, margem_y: int
    ) -> None:
        self._atualizar_fontes(escala)
        mensagem = self.janela.status or self.mensagem
        if pygame.time.get_ticks() > self.mensagem_expira and not self.janela.status:
            return
        superficie = self.fonte.render(mensagem, True, (210, 255, 120))
        centro_barra = (
            round(margem_x + (self.janela.background.LARGURA_IMAGEM / 2) * escala),
            round(margem_y + 42 * escala),
        )
        tela.blit(superficie, superficie.get_rect(center=centro_barra))


class LoopPygame:
    """Runs the Pygame window event loop without knowing about concrete controllers."""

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
        self.foco_texto = False
        self.janela_focada = True
        self.minimizada = False

    def executar(self) -> None:
        tela = pygame.display.set_mode(
            (self.configuracao.largura, self.configuracao.altura),
            pygame.RESIZABLE,
        )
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
                        elif evento.type == pygame.WINDOWFOCUSLOST:
                            self.janela_focada = False
                            self._sincronizar_foco_texto()
                        elif evento.type == pygame.WINDOWFOCUSGAINED:
                            self.janela_focada = True
                            self._sincronizar_foco_texto()
                        elif evento.type == pygame.WINDOWMINIMIZED:
                            self.minimizada = True
                            self._sincronizar_foco_texto()
                        elif evento.type == pygame.WINDOWRESTORED:
                            self.minimizada = False
                            self._sincronizar_foco_texto()
                        elif evento.type == pygame.MOUSEMOTION:
                            self._mouse_move(evento.pos, tela.get_size())
                        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                            self._mouse_click(evento.pos, tela.get_size())
                        elif evento.type == pygame.MOUSEWHEEL:
                            delta = -evento.y
                            if getattr(evento, 'flipped', False):
                                delta = -delta
                            self._mouse_wheel(
                                delta, pygame.mouse.get_pos(), tela.get_size()
                            )
                        elif evento.type == pygame.KEYDOWN and self.foco_texto:
                            self._tecla(evento)
                        elif evento.type == pygame.TEXTINPUT and self.foco_texto:
                            if evento.text not in ('\r', '\n'):
                                self.janela.editor.inserir_texto_cursor(evento.text)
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

    def _mouse_move(self, posicao: tuple[int, int], tamanho: tuple[int, int]) -> None:
        self.renderizador.hitbox_hover = self.janela.nome_hitbox_em(*posicao, *tamanho)

    def _mouse_wheel(
        self, delta: int, posicao: tuple[int, int], tamanho: tuple[int, int]
    ) -> None:
        imagem_x, imagem_y = self.janela.background.coordenadas_imagem(
            *posicao, *tamanho
        )
        if self.janela.background.contem_painel_instrumentos(imagem_x, imagem_y):
            self.janela.background.rolar_instrumentos(delta)

    def _mouse_click(
        self, posicao: tuple[int, int], tamanho: tuple[int, int]
    ) -> None:
        nome = self.janela.processar_clique(*posicao, *tamanho)
        self.renderizador.registrar_clique(nome)
        self.foco_texto = nome == 'editor_texto'
        if self.foco_texto:
            cursor = self.renderizador.cursor_na_posicao(posicao, tamanho)
            self.janela.editor.definir_cursor(cursor)
        self._sincronizar_foco_texto()

    def _sincronizar_foco_texto(self) -> None:
        texto_ativo = self.foco_texto and self.janela_focada and not self.minimizada
        if texto_ativo:
            pygame.key.start_text_input()
        else:
            pygame.key.stop_text_input()
        self.renderizador.foco_texto = texto_ativo

    def _tecla(self, evento: pygame.event.Event) -> None:
        modificadores = getattr(evento, 'mod', 0)
        ctrl = bool(modificadores & pygame.KMOD_CTRL)
        shift = bool(modificadores & pygame.KMOD_SHIFT)
        editor = self.janela.editor
        if ctrl and evento.key == pygame.K_c:
            editor.solicitar_copia()
        elif ctrl and evento.key == pygame.K_v:
            editor.solicitar_colagem()
        elif ctrl and evento.key == pygame.K_x:
            if editor.tem_selecao():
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
