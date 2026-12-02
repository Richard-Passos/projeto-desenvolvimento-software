from collections.abc import Callable
from pathlib import Path

from view.root import EventData, Observer

from .editor import PainelTextoView
from .hitboxes import CamadaHitboxes, Circulo, Hitbox, Retangulo
from .instrumentos import PainelInstrumentosView
from .teclado_virtual import PainelTecladoVirtualView
from .transporte import PainelReprodutorView
from .vozes import ComponenteVozUI, PainelVozesView

CAMINHO_BACKGROUND = Path(__file__).with_name('Static_Background.png')


class BarraSuperiorView:
    """File actions and file-name state for the application window."""

    def __init__(self, observer: Observer = None) -> None:
        self._observer = observer
        self.nome_arquivo = ''

    def definir_nome_arquivo(self, nome: str) -> None:
        self.nome_arquivo = nome

    def definir_observer(self, observer: Observer) -> None:
        self._observer = observer

    def carregar_txt(self, nome: str | None = None) -> None:
        self._emitir('CARREGAR_TXT', {'nome_arquivo': nome or self.nome_arquivo})

    def salvar_txt(self) -> None:
        self._emitir('SALVAR_TXT', {'nome_arquivo': self.nome_arquivo})

    def exportar_midi(self) -> None:
        self._emitir('EXPORTAR_MIDI', {'nome_arquivo': self.nome_arquivo})

    def _emitir(self, evento: str, dados: EventData) -> None:
        if self._observer is not None:
            self._observer.notificar_evento(evento, dados)


class JanelaPrincipalView:
    """Main view container implementing ApplicationView."""

    def __init__(
        self,
        observer: Observer = None,
        render_engine: Callable[[object], None] | None = None,
    ) -> None:
        self.observer = observer
        self.render_engine = render_engine
        self.barra_superior = BarraSuperiorView(observer)
        self.editor = PainelTextoView(observer)
        self.teclado_virtual = PainelTecladoVirtualView(observer)
        self.instrumentos = PainelInstrumentosView(observer)
        self.vozes = PainelVozesView(observer)
        self.transporte = PainelReprodutorView(observer)
        self.background = StaticBackgroundView(self)
        self.executando = False
        self.status = ''

    def definir_observer(self, observer: Observer) -> None:
        self.observer = observer
        self.barra_superior.definir_observer(observer)
        self.editor.definir_observer(observer)
        self.teclado_virtual.definir_observer(observer)
        self.instrumentos.definir_observer(observer)
        self.vozes.definir_observer(observer)
        self.transporte.definir_observer(observer)

    def iniciar(self) -> None:
        self.executando = True
        self.renderizar()

    def encerrar(self) -> None:
        self.executando = False

    def renderizar(self) -> None:
        if self.render_engine is not None:
            self.render_engine(self)

    def atualizar_instrumento(self, voz: int, instrumento: int) -> None:
        self.vozes.selecionar_voz(voz)
        self.instrumentos.selecionar(instrumento)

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
        imagem_x, imagem_y = self.coordenadas_imagem(x, y, largura, altura)
        return self.hitboxes.clicar(imagem_x, imagem_y)

    def nome_hitbox_em(
        self, x: float, y: float, largura: int, altura: int
    ) -> str | None:
        imagem_x, imagem_y = self.coordenadas_imagem(x, y, largura, altura)
        return self.hitboxes.nome_em(imagem_x, imagem_y)

    def coordenadas_imagem(
        self, x: float, y: float, largura: int, altura: int
    ) -> tuple[float, float]:
        if largura <= 0 or altura <= 0:
            raise ValueError('As dimensões da janela devem ser positivas.')
        escala = min(largura / self.LARGURA_IMAGEM, altura / self.ALTURA_IMAGEM)
        margem_x = (largura - self.LARGURA_IMAGEM * escala) / 2
        margem_y = (altura - self.ALTURA_IMAGEM * escala) / 2
        return ((x - margem_x) / escala, (y - margem_y) / escala)

    def contem_painel_instrumentos(self, x: float, y: float) -> bool:
        return Retangulo(1180, 80, 700, 440).contem(x, y)

    def rolar_instrumentos(self, linhas: int) -> None:
        total_instrumentos = len(self._janela.instrumentos.instrumentos)
        total_linhas = (
            total_instrumentos + self.INSTRUMENTOS_COLUNAS - 1
        ) // self.INSTRUMENTOS_COLUNAS
        deslocamento_maximo = max(0, total_linhas - self.INSTRUMENTOS_LINHAS)
        self.linha_rolagem_instrumentos = max(
            0, min(deslocamento_maximo, self.linha_rolagem_instrumentos + linhas)
        )

    def instrumento_id_visivel(self, indice_visivel: int) -> int | None:
        total_visivel = self.INSTRUMENTOS_COLUNAS * self.INSTRUMENTOS_LINHAS
        if indice_visivel not in range(total_visivel):
            raise ValueError('Posição visível de instrumento inválida.')
        linha, coluna = divmod(indice_visivel, self.INSTRUMENTOS_COLUNAS)
        programa_midi = (
            (self.linha_rolagem_instrumentos + linha)
            * self.INSTRUMENTOS_COLUNAS
            + coluna
        )
        if programa_midi >= len(self._janela.instrumentos.instrumentos):
            return None
        return programa_midi

    def _criar_hitboxes(self) -> None:
        editor = self._janela.editor
        transporte = self._janela.transporte

        self.hitboxes.adicionar(
            Hitbox('editor_texto', Retangulo(55, 150, 1110, 240), lambda: None)
        )
        self.hitboxes.adicionar(
            Hitbox('copiar_texto', Retangulo(1040, 155, 38, 42), editor.solicitar_copia)
        )
        self.hitboxes.adicionar(
            Hitbox('colar_texto', Retangulo(1080, 155, 38, 42), editor.solicitar_colagem)
        )
        self.hitboxes.adicionar(
            Hitbox('limpar_texto', Retangulo(1120, 155, 38, 42), editor.solicitar_limpeza)
        )

        for voz in range(4):
            topo = self.TOPO_PRIMEIRA_VOZ + voz * self.PASSO_ENTRE_VOZES

            def selecionar_voz(voz_selecionada: int = voz) -> None:
                self._janela.vozes.solicitar_selecao_voz(voz_selecionada)

            self.hitboxes.adicionar(
                Hitbox(
                    f'voz_{voz}',
                    Retangulo(1180, topo, 680, self.ALTURA_HITBOX_VOZ),
                    selecionar_voz,
                )
            )
            self._adicionar_controles_voz(voz, topo)

        self._adicionar_hitboxes_instrumentos()
        self._adicionar_hitboxes_teclado()

        self.hitboxes.adicionar(
            Hitbox('stop', Retangulo(62, 968, 34, 36), transporte.stop)
        )
        self.hitboxes.adicionar(
            Hitbox('play', Retangulo(110, 946, 82, 82), transporte.play)
        )
        self.hitboxes.adicionar(
            Hitbox('pause', Retangulo(210, 968, 38, 40), transporte.pause)
        )
        self.hitboxes.adicionar(
            Hitbox(
                'volume_global_menos',
                Circulo(1256, 983, 15),
                lambda: transporte.alterar_volume(-10),
            )
        )
        self.hitboxes.adicionar(
            Hitbox(
                'volume_global_mais',
                Circulo(1359, 983, 15),
                lambda: transporte.alterar_volume(10),
            )
        )
        self.hitboxes.adicionar(
            Hitbox(
                'bpm_global_menos',
                Circulo(1488, 982, 15),
                lambda: transporte.alterar_bpm(-10),
            )
        )
        self.hitboxes.adicionar(
            Hitbox(
                'bpm_global_mais',
                Circulo(1588, 982, 15),
                lambda: transporte.alterar_bpm(10),
            )
        )
        self.hitboxes.adicionar(
            Hitbox(
                'oitava_global_menos',
                Retangulo(1700, 967, 40, 40),
                lambda: transporte.alterar_oitava(-1),
            )
        )
        self.hitboxes.adicionar(
            Hitbox(
                'oitava_global_mais',
                Retangulo(1810, 967, 40, 40),
                lambda: transporte.alterar_oitava(1),
            )
        )

    def _adicionar_controles_voz(self, voz: int, topo: int) -> None:
        componente = self._janela.vozes.voz(voz)
        for parametro, esquerda, delta, sufixo in self.CONTROLES_VOZ:

            def alterar_componente(
                componente_atual: ComponenteVozUI = componente,
                parametro_atual: str = parametro,
                delta_atual: int = delta,
            ) -> None:
                componente_atual.alterar(parametro_atual, delta_atual)

            self.hitboxes.adicionar(
                Hitbox(
                    f'voz_{voz}_{parametro}_{sufixo}',
                    Circulo(
                        esquerda,
                        topo + self.DESLOCAMENTO_VERTICAL_CONTROLES_VOZ,
                        self.RAIO_HITBOX_CONTROLE_VOZ,
                    ),
                    alterar_componente,
                )
            )

    def _adicionar_hitboxes_instrumentos(self) -> None:
        total = self.INSTRUMENTOS_LINHAS * self.INSTRUMENTOS_COLUNAS
        for indice_visivel in range(total):
            linha, coluna = divmod(indice_visivel, self.INSTRUMENTOS_COLUNAS)
            esquerda = self.INSTRUMENTO_ESQUERDA + coluna * self.INSTRUMENTO_PASSO_X
            topo = self.INSTRUMENTO_TOPO + linha * self.INSTRUMENTO_PASSO_Y

            def selecionar_instrumento(posicao_visivel: int = indice_visivel) -> None:
                programa_midi = self.instrumento_id_visivel(posicao_visivel)
                if programa_midi is not None:
                    self._janela.instrumentos.selecionar(programa_midi)

            self.hitboxes.adicionar(
                Hitbox(
                    f'instrumento_{indice_visivel}',
                    Retangulo(
                        esquerda,
                        topo,
                        self.INSTRUMENTO_LARGURA,
                        self.INSTRUMENTO_ALTURA,
                    ),
                    selecionar_instrumento,
                )
            )

    def _adicionar_hitboxes_teclado(self) -> None:
        for indice, (_, simbolo) in enumerate(
            self._janela.teclado_virtual.atalhos_visuais()
        ):
            esquerda = self.TECLADO_ESQUERDA + indice * self.TECLADO_PASSO_X

            def pressionar_atalho(simbolo_selecionado: str = simbolo) -> None:
                self._janela.teclado_virtual.pressionar(simbolo_selecionado)

            self.hitboxes.adicionar(
                Hitbox(
                    f'atalho_{simbolo}',
                    Retangulo(
                        esquerda,
                        self.TECLADO_TOPO,
                        self.TECLADO_LARGURA,
                        self.TECLADO_ALTURA,
                    ),
                    pressionar_atalho,
                )
            )
