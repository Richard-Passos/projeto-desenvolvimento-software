from view.root import EventData, Observer


class PainelReprodutorView:
    BPM_MINIMO = 20
    BPM_MAXIMO = 300
    VOLUME_MINIMO = 0
    VOLUME_MAXIMO = 127
    OITAVA_MINIMA = 0
    OITAVA_MAXIMA = 8

    def __init__(self, observer: Observer = None) -> None:
        self._observer = observer
        self.progresso = 0.0
        self.bpm = 120
        self.volume = 100
        self.oitava = 4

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
        self._emitir(
            'VOLUME_GLOBAL_ALTERADO', {'valor': self.volume, 'delta': delta}
        )

    def alterar_oitava(self, delta: int) -> None:
        self.oitava = max(
            self.OITAVA_MINIMA, min(self.OITAVA_MAXIMA, self.oitava + delta)
        )
        self._emitir(
            'OITAVA_GLOBAL_ALTERADA', {'valor': self.oitava, 'delta': delta}
        )

    def definir_bpm(self, valor: int) -> None:
        self.bpm = max(self.BPM_MINIMO, min(self.BPM_MAXIMO, valor))

    def atualizar_progresso(self, progresso: float) -> None:
        self.progresso = max(0.0, min(1.0, progresso))

    def definir_observer(self, observer: Observer) -> None:
        self._observer = observer

    def _emitir(self, evento: str, dados: EventData) -> None:
        if self._observer is not None:
            self._observer.notificar_evento(evento, dados)
