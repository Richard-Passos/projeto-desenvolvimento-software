from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum, StrEnum, auto

from model.midi_file import MidiFile
from model.player import Player
from utils.error import Error


class TipoEventoMusical(StrEnum):
    DEFINIR_INSTRUMENTO = "definir_instrumento"
    TOCAR_NOTA = "tocar_nota"
    PARAR_NOTA = "parar_nota"


@dataclass(frozen=True)
class EventoMusical:
    tempo_em_segundos: float
    tipo: TipoEventoMusical | str
    canal: int
    nota_midi: int | None = None
    volume: int = 100
    id_midi: int | None = None


type EventoMusicalMapping = Mapping[str, float | int | str | None]
type EventoMusicalInput = EventoMusical | EventoMusicalMapping


class PlaybackState(Enum):
    STOPPED = auto()
    PLAYING = auto()
    PAUSED = auto()


class Playback:
    def __init__(self, file: MidiFile, player: Player) -> None:
        if not player.load(file.path().full()):
            raise LoadFailedError(file.path().full())

        self._file = file
        self._player = player
        self._state: PlaybackState = PlaybackState.STOPPED

    def play(self) -> None:
        if self.state() is PlaybackState.PLAYING:
            return

        if self.state() is PlaybackState.PAUSED:
            self._player.unpause()
        else:
            self._player.play()

        self._state = PlaybackState.PLAYING

    def pause(self) -> None:
        if self.state() is not PlaybackState.PLAYING:
            return

        self._player.pause()
        self._state = PlaybackState.PAUSED

    def stop(self) -> None:
        self._player.stop()
        self._state = PlaybackState.STOPPED

    def close(self) -> None:
        self.stop()

    def position(self) -> float:
        return self._player.position()

    def duration(self) -> float:
        return self._file.duration()

    def playing(self) -> bool:
        return self.state() is PlaybackState.PLAYING

    def paused(self) -> bool:
        return self.state() is PlaybackState.PAUSED

    def stopped(self) -> bool:
        return self.state() is PlaybackState.STOPPED

    def state(self) -> PlaybackState:
        ended = self._state is PlaybackState.PLAYING and not self._player.busy()
        if ended:
            self._state = PlaybackState.STOPPED

        return self._state


class LoadFailedError(Error[str]): ...
