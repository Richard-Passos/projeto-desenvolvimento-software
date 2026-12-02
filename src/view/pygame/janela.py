from collections.abc import Callable, Iterable
from functools import partial
from pathlib import Path

from view.root import Observer

from .editor import PainelTextoView
from .hitboxes import CamadaHitboxes, Circulo, Hitbox, Retangulo
from .paineis import (
    BarraSuperiorView,
    ComponenteVozUI,
    PainelInstrumentosView,
    PainelReprodutorView,
    PainelTecladoVirtualView,
    PainelVozesView,
)
from .voice_roll import PainelPianoRollView, RollBpmTimeline, RollNote

type AudioClockSensor = Callable[[], tuple[bool | None, bool | None, float | None]]

CAMINHO_BACKGROUND = Path(__file__).with_name('Static_Background.png')


class JanelaPrincipalView:
    """Main view container implementing ApplicationView."""

    def __init__(self, observer: Observer = None) -> None:
        self.observer = observer
        self.barra_superior = BarraSuperiorView(observer)
        self.editor = PainelTextoView(observer)
        self.teclado_virtual = PainelTecladoVirtualView(observer)
        self.instrumentos = PainelInstrumentosView(observer)
        self.vozes = PainelVozesView(observer)
        self.transporte = PainelReprodutorView(observer)
        self.piano_roll = PainelPianoRollView()
        self.background = StaticBackgroundView(self)
        self._audio_clock: AudioClockSensor | None = None
        self.status = ''

    def definir_observer(self, observer: Observer) -> None:
        self.observer = observer
        for painel in (
            self.barra_superior,
            self.editor,
            self.teclado_virtual,
            self.instrumentos,
            self.vozes,
            self.transporte,
        ):
            painel.definir_observer(observer)

    def inserir_texto_cursor(self, texto: str) -> None:
        self.editor.inserir_texto_cursor(texto)

    def selecionar_voz(self, voz: int) -> None:
        self.vozes.selecionar_voz(voz)

    def selecionar_instrumento(self, voz: int, instrumento: int) -> None:
        self.vozes.voz(voz).selecionar_instrumento(instrumento)

    def texto(self) -> str:
        return self.editor.texto()

    def copiar_texto(self) -> str:
        return self.editor.copiar_texto()

    def colar_texto(self, texto: str) -> None:
        self.editor.colar_texto(texto)

    def limpar_texto(self) -> None:
        self.editor.limpar_texto()

    def definir_texto(self, texto: str) -> None:
        self.editor.definir_texto(texto)

    def definir_nome_arquivo(self, nome: str) -> None:
        self.barra_superior.definir_nome_arquivo(nome)

    def nome_arquivo(self) -> str:
        return self.barra_superior.nome_arquivo

    def painel_texto_por_alvo(self, alvo: object) -> PainelTextoView:
        if alvo == 'nome_arquivo':
            return self.barra_superior.campo_nome
        return self.editor

    def instrumento_da_voz(self, voz: int) -> int:
        return self.vozes.voz(voz).estado.instrumento

    def oitavas_das_vozes(self) -> tuple[int, int, int, int]:
        return (
            self.vozes.voz(0).estado.oitava,
            self.vozes.voz(1).estado.oitava,
            self.vozes.voz(2).estado.oitava,
            self.vozes.voz(3).estado.oitava,
        )

    def definir_relogio_audio(self, sensor: AudioClockSensor | None) -> None:
        self._audio_clock = sensor

    def atualizar_piano_roll(
        self,
        notas: Iterable[RollNote],
        bpm_timeline: RollBpmTimeline | None = None,
    ) -> None:
        self.piano_roll.definir_dados(notas, bpm_timeline)

    def atualizar_relogio_piano_roll(self, dt: float) -> float:
        playing, paused, pos = (
            self._audio_clock() if self._audio_clock is not None else (None, None, None)
        )
        return self.piano_roll.sincronizar_audio(
            playing=playing,
            paused=paused,
            position_seconds=pos,
            dt=dt,
            fallback_bpm=self.transporte.bpm,
        )

    def sincronizar_voz(
        self, voz: int, *, volume: int, oitava: int, instrumento: int
    ) -> None:
        self.vozes.voz(voz).sincronizar(
            volume=volume,
            oitava=oitava,
            instrumento=instrumento,
        )
        if voz == self.vozes.voz_ativa:
            self.instrumentos.instrumento_selecionado = instrumento

    def definir_status(self, texto: str) -> None:
        self.status = texto

    def processar_clique(
        self, x: float, y: float, largura: int = 1920, altura: int = 1080
    ) -> str | None:
        return self.background.processar_clique(x, y, largura, altura)

    def nome_hitbox_em(
        self, x: float, y: float, largura: int = 1920, altura: int = 1080
    ) -> str | None:
        return self.background.nome_hitbox_em(x, y, largura, altura)


class StaticBackgroundView:
    """Static background geometry and transparent interaction hitboxes."""

    LARGURA_IMAGEM = 1920
    ALTURA_IMAGEM = 1080
    NOME_ARQUIVO_AREA = Retangulo(55, 99, 968, 31)
    NOME_ARQUIVO_TEXTO_X = 65
    ABRIR_TXT_AREA = Retangulo(1034, 95, 41, 41)
    SALVAR_TXT_AREA = Retangulo(1076, 95, 41, 41)
    EXPORTAR_MIDI_AREA = Retangulo(1119, 95, 41, 41)
    EDITOR_TEXTO_AREA = Retangulo(55, 150, 1110, 240)
    EDITOR_TEXTO_X = 70
    EDITOR_TEXTO_TOPO = 175
    EDITOR_LINHA_ALTURA = 42
    VOZ_ROLL_ESQUERDA = 152
    VOZ_ROLL_LARGURA = 1014
    VOZ_ROLL_TOPO = 584
    VOZ_ROLL_PASSO_Y = 77
    VOZ_ROLL_ALTURA = 66
    TOPO_PRIMEIRA_VOZ = 581
    PASSO_ENTRE_VOZES = 81
    ALTURA_HITBOX_VOZ = 72
    DESLOCAMENTO_VERTICAL_CONTROLES_VOZ = 34
    RAIO_HITBOX_CONTROLE_VOZ = 10
    CONTROLES_VOZ = (
        ('oitava', 1630, -1, 'menos'),
        ('oitava', 1691, 1, 'mais'),
        ('volume', 1780, -10, 'menos'),
        ('volume', 1841, 10, 'mais'),
    )
    INSTRUMENTOS_COLUNAS = 5
    INSTRUMENTOS_LINHAS = 6
    INSTRUMENTO_ESQUERDA = 1200
    INSTRUMENTO_TOPO = 109
    INSTRUMENTO_LARGURA = 129
    INSTRUMENTO_ALTURA = 42
    INSTRUMENTO_PASSO_X = 130
    INSTRUMENTO_PASSO_Y = 71
    TECLADO_ESQUERDA = 61
    TECLADO_TOPO = 428
    TECLADO_LARGURA = 46
    TECLADO_ALTURA = 77
    TECLADO_PASSO_X = 48

    def __init__(self, janela: JanelaPrincipalView) -> None:
        self._janela = janela
        self.caminho_imagem = CAMINHO_BACKGROUND
        self.linha_rolagem_instrumentos = 0
        self.hitboxes = CamadaHitboxes()
        self._criar_hitboxes()

    def processar_clique(
        self, x: float, y: float, largura: int, altura: int
    ) -> str | None:
        return self.hitboxes.clicar(*self.coordenadas_imagem(x, y, largura, altura))

    def nome_hitbox_em(
        self, x: float, y: float, largura: int, altura: int
    ) -> str | None:
        return self.hitboxes.nome_em(*self.coordenadas_imagem(x, y, largura, altura))

    def escala_e_margem(self, largura: int, altura: int) -> tuple[float, float, float]:
        if largura <= 0 or altura <= 0:
            raise ValueError('As dimensões da janela devem ser positivas.')
        escala = min(largura / self.LARGURA_IMAGEM, altura / self.ALTURA_IMAGEM)
        margem_x = (largura - self.LARGURA_IMAGEM * escala) / 2
        margem_y = (altura - self.ALTURA_IMAGEM * escala) / 2
        return escala, margem_x, margem_y

    def coordenadas_imagem(
        self, x: float, y: float, largura: int, altura: int
    ) -> tuple[float, float]:
        escala, margem_x, margem_y = self.escala_e_margem(largura, altura)
        return ((x - margem_x) / escala, (y - margem_y) / escala)

    def contem_painel_instrumentos(self, x: float, y: float) -> bool:
        return Retangulo(1180, 80, 700, 440).contem(x, y)

    def rolar_instrumentos(self, linhas: int) -> None:
        total = len(self._janela.instrumentos.instrumentos)
        total_linhas = (total + self.INSTRUMENTOS_COLUNAS - 1) // self.INSTRUMENTOS_COLUNAS
        deslocamento_maximo = max(0, total_linhas - self.INSTRUMENTOS_LINHAS)
        self.linha_rolagem_instrumentos = max(
            0, min(deslocamento_maximo, self.linha_rolagem_instrumentos + linhas)
        )

    def instrumento_id_visivel(self, indice_visivel: int) -> int | None:
        total_visivel = self.INSTRUMENTOS_COLUNAS * self.INSTRUMENTOS_LINHAS
        if indice_visivel not in range(total_visivel):
            raise ValueError('Posição visível de instrumento inválida.')
        linha, coluna = divmod(indice_visivel, self.INSTRUMENTOS_COLUNAS)
        programa = (self.linha_rolagem_instrumentos + linha) * self.INSTRUMENTOS_COLUNAS + coluna
        return programa if programa < len(self._janela.instrumentos.instrumentos) else None

    def _criar_hitboxes(self) -> None:
        editor = self._janela.editor
        barra_superior = self._janela.barra_superior
        transporte = self._janela.transporte
        fixas = (
            Hitbox('nome_arquivo', self.NOME_ARQUIVO_AREA, lambda: None),
            Hitbox('abrir_txt', self.ABRIR_TXT_AREA, barra_superior.carregar_txt),
            Hitbox('salvar_txt', self.SALVAR_TXT_AREA, barra_superior.salvar_txt),
            Hitbox('exportar_midi', self.EXPORTAR_MIDI_AREA, barra_superior.exportar_midi),
            Hitbox('editor_texto', self.EDITOR_TEXTO_AREA, lambda: None),
            Hitbox('copiar_texto', Retangulo(1040, 155, 38, 42), editor.solicitar_copia),
            Hitbox('colar_texto', Retangulo(1080, 155, 38, 42), editor.solicitar_colagem),
            Hitbox('limpar_texto', Retangulo(1120, 155, 38, 42), editor.solicitar_limpeza),
            Hitbox('stop', Retangulo(62, 968, 34, 36), transporte.stop),
            Hitbox('play', Retangulo(110, 946, 82, 82), transporte.play),
            Hitbox('pause', Retangulo(210, 968, 38, 40), transporte.pause),
            Hitbox('volume_global_menos', Circulo(1256, 983, 15), lambda: transporte.alterar_volume(-10)),
            Hitbox('volume_global_mais', Circulo(1359, 983, 15), lambda: transporte.alterar_volume(10)),
            Hitbox('bpm_global_menos', Circulo(1488, 982, 15), lambda: transporte.alterar_bpm(-10)),
            Hitbox('bpm_global_mais', Circulo(1588, 982, 15), lambda: transporte.alterar_bpm(10)),
            Hitbox('oitava_global_menos', Retangulo(1700, 967, 40, 40), lambda: transporte.alterar_oitava(-1)),
            Hitbox('oitava_global_mais', Retangulo(1810, 967, 40, 40), lambda: transporte.alterar_oitava(1)),
        )
        for hitbox in fixas:
            self.hitboxes.adicionar(hitbox)

        for voz in range(4):
            topo = self.TOPO_PRIMEIRA_VOZ + voz * self.PASSO_ENTRE_VOZES
            self.hitboxes.adicionar(
                Hitbox(
                    f'voz_{voz}',
                    Retangulo(1180, topo, 680, self.ALTURA_HITBOX_VOZ),
                    partial(self._janela.vozes.solicitar_selecao_voz, voz),
                )
            )
            componente: ComponenteVozUI = self._janela.vozes.voz(voz)
            for parametro, x, delta, sufixo in self.CONTROLES_VOZ:
                self.hitboxes.adicionar(
                    Hitbox(
                        f'voz_{voz}_{parametro}_{sufixo}',
                        Circulo(x, topo + self.DESLOCAMENTO_VERTICAL_CONTROLES_VOZ, self.RAIO_HITBOX_CONTROLE_VOZ),
                        partial(componente.alterar, parametro, delta),
                    )
                )

        for indice in range(self.INSTRUMENTOS_LINHAS * self.INSTRUMENTOS_COLUNAS):
            linha, coluna = divmod(indice, self.INSTRUMENTOS_COLUNAS)
            self.hitboxes.adicionar(
                Hitbox(
                    f'instrumento_{indice}',
                    Retangulo(
                        self.INSTRUMENTO_ESQUERDA + coluna * self.INSTRUMENTO_PASSO_X,
                        self.INSTRUMENTO_TOPO + linha * self.INSTRUMENTO_PASSO_Y,
                        self.INSTRUMENTO_LARGURA,
                        self.INSTRUMENTO_ALTURA,
                    ),
                    partial(self._selecionar_instrumento_visivel, indice),
                )
            )

        for indice, (_, simbolo) in enumerate(self._janela.teclado_virtual.atalhos_visuais()):
            self.hitboxes.adicionar(
                Hitbox(
                    f'atalho_{simbolo}',
                    Retangulo(
                        self.TECLADO_ESQUERDA + indice * self.TECLADO_PASSO_X,
                        self.TECLADO_TOPO,
                        self.TECLADO_LARGURA,
                        self.TECLADO_ALTURA,
                    ),
                    partial(self._janela.teclado_virtual.pressionar, simbolo),
                )
            )

    def _selecionar_instrumento_visivel(self, posicao_visivel: int) -> None:
        programa_midi = self.instrumento_id_visivel(posicao_visivel)
        if programa_midi is not None:
            self._janela.instrumentos.selecionar(programa_midi)
