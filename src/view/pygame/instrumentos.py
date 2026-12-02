from model.instrument import INSTRUMENTOS_GM, InstrumentDefinition
from view.root import EventData, Observer


class PainelInstrumentosView:
    def __init__(self, observer: Observer = None) -> None:
        self._observer = observer
        self.instrumentos = INSTRUMENTOS_GM
        self._instrumentos_por_id = {
            instrumento.programa_midi: instrumento
            for instrumento in self.instrumentos
        }
        self.instrumento_selecionado = 0

    def selecionar(self, programa_midi: int) -> None:
        self.instrumento(programa_midi)
        self.instrumento_selecionado = programa_midi
        self._emitir('INST_SELECIONADO', {'instrumento': programa_midi})

    def nome_selecionado(self) -> str:
        return self.instrumento(self.instrumento_selecionado).nome

    def instrumento(self, programa_midi: int) -> InstrumentDefinition:
        if programa_midi not in self._instrumentos_por_id:
            raise ValueError('Programa MIDI inválido.')
        return self._instrumentos_por_id[programa_midi]

    def definir_observer(self, observer: Observer) -> None:
        self._observer = observer

    def _emitir(self, evento: str, dados: EventData) -> None:
        if self._observer is not None:
            self._observer.notificar_evento(evento, dados)
