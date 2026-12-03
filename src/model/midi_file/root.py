from model.path import MidiPath
from utils.error import Error


class MidiFile:
    """Represent a MIDI file and its playback duration."""

    def __init__(self, path: MidiPath, duration: float) -> None:
        """Create a MIDI file with a positive playback duration.

        Raises:
            NonPositiveDurationError: If the duration is zero or negative.
        """
        if duration <= 0.0:
            raise NonPositiveDurationError(duration)

        self._path = path
        self._duration = duration

    def path(self) -> MidiPath:
        return self._path

    def duration(self) -> float:
        return self._duration


class NonPositiveDurationError(Error[float]): ...
