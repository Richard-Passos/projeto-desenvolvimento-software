from collections.abc import Iterator, Sequence

from model.instrument import Instrument, InstrumentId

from .root import Voice


# TODO tests
class VoiceCollection:
    """Manage a collection of musical voices and their properties."""

    def __init__(self, voices: Sequence[Voice]) -> None:
        self._voices = list(voices)

    def voices(self) -> Sequence[Voice]:
        return self._voices

    def set_instrument(self, index: int, id: InstrumentId) -> None:
        """Replace the instrument of the voice at the given index."""
        voice = self._voices[index]
        self._voices[index] = voice.with_(instrument=Instrument(id))

    def increase_volume(self, index: int) -> None:
        """Increase the volume of the voice at the given index."""
        voice = self._voices[index]
        self._voices[index] = voice.with_(volume=voice.volume().increase())

    def decrease_volume(self, index: int) -> None:
        """Decrease the volume of the voice at the given index."""
        voice = self._voices[index]
        self._voices[index] = voice.with_(volume=voice.volume().decrease())

    def up_octave(self, index: int) -> None:
        """Raise the octave of the voice at the given index."""
        voice = self._voices[index]
        self._voices[index] = voice.with_(octave=voice.octave().up())

    def down_octave(self, index: int) -> None:
        """Lower the octave of the voice at the given index."""
        voice = self._voices[index]
        if voice is None:
            return

        self._voices[index] = voice.with_(octave=voice.octave().down())

    def __len__(self) -> int:
        return len(self._voices)

    def __iter__(self) -> Iterator[Voice]:
        return iter(self._voices)

    def __getitem__(self, index: int) -> Voice:
        return self._voices[index]
