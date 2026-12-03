from dataclasses import dataclass

from model.instrument import InstrumentItem, default_instrument_collection
from view.root import EventData, Observer

from .editor import PainelTextoView


class _EmissorEventos:
    def __init__(self, observer: Observer = None) -> None:
        self._observer = observer

    def definir_observer(self, observer: Observer) -> None:
        self._observer = observer

    def _emitir(self, evento: str, dados: EventData) -> None:
        if self._observer is not None:
            self._observer.notificar_evento(evento, dados)


class BarraSuperiorView(_EmissorEventos):
    """File actions and file-name state for the application window."""

    def __init__(self, observer: Observer = None) -> None:
        super().__init__(observer)
        self.campo_nome = PainelTextoView(
            observer, multilinha=False, alvo_eventos='nome_arquivo'
        )

    @property
    def nome_arquivo(self) -> str:
        return self.campo_nome.texto()

    @nome_arquivo.setter
    def nome_arquivo(self, nome: str) -> None:
        self.campo_nome.definir_texto(nome)

    def definir_observer(self, observer: Observer) -> None:
        super().definir_observer(observer)
        self.campo_nome.definir_observer(observer)

    def carregar_txt(self, nome: str | None = None) -> None:
        self._emitir('CARREGAR_TXT', {'nome_arquivo': nome or self.nome_arquivo})

    def salvar_txt(self) -> None:
        self._emitir('SALVAR_TXT', {'nome_arquivo': self.nome_arquivo})

    def exportar_midi(self) -> None:
        self._emitir('EXPORTAR_MIDI', {'nome_arquivo': self.nome_arquivo})


@dataclass
class EstadoVoz:
    volume: int = 100
    bpm: int = 120
    oitava: int = 4
    instrumento: int = 0


class ComponenteVozUI(_EmissorEventos):
    _LIMITES = {'volume': (0, 127), 'bpm': (20, 300), 'oitava': (0, 8)}

    def __init__(self, voz: int, observer: Observer = None) -> None:
        super().__init__(observer)
        self.voz = voz
        self.estado = EstadoVoz()

    def alterar(self, parametro: str, delta: int) -> None:
        if parametro not in self._LIMITES:
            raise ValueError(f'Parâmetro de voz desconhecido: {parametro}')
        minimo, maximo = self._LIMITES[parametro]
        valor = max(minimo, min(maximo, getattr(self.estado, parametro) + delta))
        setattr(self.estado, parametro, valor)
        self._emitir(
            'PARAMETRO_VOZ_ALTERADO',
            {'voz': self.voz, 'parametro': parametro, 'valor': valor, 'delta': delta},
        )

    def sincronizar(self, *, volume: int, oitava: int, instrumento: int) -> None:
        self.estado.volume = volume
        self.estado.oitava = oitava
        self.estado.instrumento = instrumento


class PainelVozesView(_EmissorEventos):
    def __init__(self, observer: Observer = None) -> None:
        super().__init__(observer)
        self.vozes = tuple(ComponenteVozUI(i, observer) for i in range(4))
        self.voz_ativa = 0

    def selecionar_voz(self, voz: int) -> None:
        if voz not in range(4):
            raise ValueError('A voz deve estar entre 0 e 3.')
        self.voz_ativa = voz

    def solicitar_selecao_voz(self, voz: int) -> None:
        self.selecionar_voz(voz)
        self._emitir('VOZ_PAINEL_CLICADA', {'voz': voz})

    def voz(self, indice: int) -> ComponenteVozUI:
        if indice not in range(4):
            raise ValueError('A voz deve estar entre 0 e 3.')
        return self.vozes[indice]

    def definir_observer(self, observer: Observer) -> None:
        super().definir_observer(observer)
        for voz in self.vozes:
            voz.definir_observer(observer)


class PainelInstrumentosView(_EmissorEventos):
    def __init__(self, observer: Observer = None) -> None:
        super().__init__(observer)
        self._colecao = default_instrument_collection()
        self.instrumentos: tuple[InstrumentItem, ...] = tuple(self._colecao)
        self.instrumento_selecionado = 0

    def selecionar(self, programa_midi: int) -> None:
        self.instrumento(programa_midi)
        self.instrumento_selecionado = programa_midi
        self._emitir('INST_SELECIONADO', {'instrumento': programa_midi})

    def instrumento(self, programa_midi: int) -> InstrumentItem:
        item = self._colecao.get(programa_midi)
        if item is None:
            raise ValueError('Programa MIDI inválido.')
        return item


class PainelReprodutorView(_EmissorEventos):
    BPM_MINIMO, BPM_MAXIMO = 20, 300
    VOLUME_MINIMO, VOLUME_MAXIMO = 0, 127
    OITAVA_MINIMA, OITAVA_MAXIMA = 0, 8

    def __init__(self, observer: Observer = None) -> None:
        super().__init__(observer)
        self.progresso = 0.0
        self.tempo_segundos = 0.0
        self.bpm = 120
        self.volume = 100
        self.oitava = 4

    def sincronizar_tempo(self, tempo_segundos: float, duracao_total: float) -> None:
        self.tempo_segundos = max(0.0, tempo_segundos)
        self.progresso = (
            min(1.0, self.tempo_segundos / duracao_total)
            if duracao_total > 0.0
            else 0.0
        )

    def texto_timer(self) -> str:
        minutos, segundos = divmod(int(self.tempo_segundos), 60)
        return f'{minutos:02d}:{segundos:02d}'

    def play(self) -> None:
        self._emitir('PLAY_PRESSIONADO', {})

    def pause(self) -> None:
        self._emitir('PAUSE_PRESSIONADO', {})

    def stop(self) -> None:
        self._emitir('STOP_PRESSIONADO', {})

    def alterar_bpm(self, delta: int) -> None:
        self.bpm = max(self.BPM_MINIMO, min(self.BPM_MAXIMO, self.bpm + delta))
        self._emitir('BPM_GLOBAL_ALTERADO', {'valor': self.bpm, 'delta': delta})

    def alterar_volume(self, delta: int) -> None:
        self.volume = max(
            self.VOLUME_MINIMO, min(self.VOLUME_MAXIMO, self.volume + delta)
        )
        self._emitir('VOLUME_GLOBAL_ALTERADO', {'valor': self.volume, 'delta': delta})

    def alterar_oitava(self, delta: int) -> None:
        self.oitava = max(
            self.OITAVA_MINIMA, min(self.OITAVA_MAXIMA, self.oitava + delta)
        )
        self._emitir('OITAVA_GLOBAL_ALTERADA', {'valor': self.oitava, 'delta': delta})

    def definir_bpm(self, valor: int) -> None:
        self.bpm = max(self.BPM_MINIMO, min(self.BPM_MAXIMO, valor))


class PainelTecladoVirtualView(_EmissorEventos):
    """Virtual keyboard emitting musical DSL shortcuts without parsing them."""

    _ATALHOS: tuple[tuple[str, str], ...] = (
        ('lá', 'A'), ('si', 'B'), ('dó', 'C'), ('ré', 'D'), ('mi', 'E'),
        ('fá', 'F'), ('sol', 'G'), ('bemol', 'b'), ('sus', '#'),
        ('SBrv', ':1'), ('Min', ':2'), ('SMin', ':3'), ('Col', ':4'),
        ('SCol', ':5'), ('Fusa', ':6'), ('SFusa', ':7'), ('pausa', '[1]'),
        ('atrasoini', '['), ('atrasofim', ']'), ('Oit-', 'V'),
        ('Oit+', '?'), ('BPM-', '<'), ('BPM+', '>'),
    )
    TECLAS: tuple[str, ...] = tuple(simbolo for _, simbolo in _ATALHOS)

    def pressionar(self, tecla: str) -> None:
        if tecla not in self.TECLAS:
            raise ValueError(f'Atalho musical desconhecido: {tecla}')
        self._emitir('ATALHO_TECLADO', {'atalho': tecla})

    def atalhos_visuais(self) -> tuple[tuple[str, str], ...]:
        return self._ATALHOS
