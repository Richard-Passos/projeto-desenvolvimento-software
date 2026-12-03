from dataclasses import dataclass
from enum import Enum, StrEnum, auto

from model.midi_file import MidiFile
from model.player import Player, PlayerError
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


class PlaybackState(Enum):
    STOPPED = auto()
    PLAYING = auto()
    PAUSED = auto()


class Playback:
    """Control MIDI playback and track its current state."""

    def __init__(self, player: Player) -> None:
        self._player = player
        self._duration: float = 0.0
        self._state: PlaybackState = PlaybackState.STOPPED

    def load(self, file: MidiFile) -> None:
        """Load the MIDI file and set playback to stopped.

        Raises:
            LoadFailedError: If the file cannot be loaded.
        """
        path = file.path().full()

        try:
            self._player.load(path)
        except PlayerError:
            raise LoadFailedError(path)

        self._duration = file.duration()
        self._state = PlaybackState.STOPPED

    def play(self) -> None:
        """Plays the track or unpause a paused track.

        Raises:
            PlayerError: If the play or unpause request fails.
        """
        state = self.state()
        if state is PlaybackState.PLAYING:
            return

        if state is PlaybackState.PAUSED:
            self._player.unpause()
        else:
            self._player.play()

        self._state = PlaybackState.PLAYING

    def pause(self) -> None:
        """Pauses the track if it is playing.

        Raises:
            PlayerError: If the pause request fails.
        """
        if self.state() is not PlaybackState.PLAYING:
            return

        self._player.pause()
        self._state = PlaybackState.PAUSED

    def stop(self) -> None:
        """Stops the track.

        Raises:
            PlayerError: If the stop request fails.
        """
        self._player.stop()
        self._state = PlaybackState.STOPPED

    def close(self) -> None:
        self.stop()

    def position(self) -> float:
        return self._player.position()

    def duration(self) -> float:
        return self._duration

    def playing(self) -> bool:
        return self.state() is PlaybackState.PLAYING

    def paused(self) -> bool:
        return self.state() is PlaybackState.PAUSED

    def state(self) -> PlaybackState:
        """Return the current state and detect when the track ends."""
        if self._state is PlaybackState.PLAYING and not self._player.busy():
            self._state = PlaybackState.STOPPED

        return self._state


class LoadFailedError(Error[str]): ...
