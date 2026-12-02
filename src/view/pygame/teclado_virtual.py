from view.root import EventData, Observer


class PainelTecladoVirtualView:
    """Virtual keyboard emitting musical DSL shortcuts without parsing them."""

    _ATALHOS: tuple[tuple[str, str], ...] = (
        ('lá', 'A'),
        ('si', 'B'),
        ('dó', 'C'),
        ('ré', 'D'),
        ('mi', 'E'),
        ('fá', 'F'),
        ('sol', 'G'),
        ('bemol', 'b'),
        ('sus', '#'),
        ('SBrv', ':1'),
        ('Min', ':2'),
        ('SMin', ':3'),
        ('Col', ':4'),
        ('SCol', ':5'),
        ('Fusa', ':6'),
        ('SFusa', ':7'),
        ('pausa', ' '),
        ('atrasoini', '['),
        ('atrasofim', ']'),
        ('Oit-', 'V'),
        ('Oit+', '?'),
        ('BPM-', '<'),
        ('BPM+', '>'),
    )
    TECLAS: tuple[str, ...] = tuple(simbolo for _, simbolo in _ATALHOS)

    def __init__(self, observer: Observer = None) -> None:
        self._observer = observer

    def pressionar(self, tecla: str) -> None:
        if tecla not in self.TECLAS:
            raise ValueError(f'Atalho musical desconhecido: {tecla}')
        self._emitir('ATALHO_TECLADO', {'atalho': tecla})

    def atalhos_visuais(self) -> tuple[tuple[str, str], ...]:
        return self._ATALHOS

    def definir_observer(self, observer: Observer) -> None:
        self._observer = observer

    def _emitir(self, evento: str, dados: EventData) -> None:
        if self._observer is not None:
            self._observer.notificar_evento(evento, dados)
