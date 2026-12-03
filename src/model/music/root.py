from model.bpm import Bpm
from model.voice import Voice, VoiceCollection


class Music:
    """Represent a music composition with a tempo and a collection of voices."""

    def __init__(self, bpm: Bpm, voices: VoiceCollection) -> None:
        self._bpm = bpm
        self._voices = voices

    def bpm(self) -> Bpm:
        return self._bpm

    def voice(self, index: int) -> Voice:
        return self._voices[index]

    def voices(self) -> VoiceCollection:
        return self._voices

    def with_(
        self,
        *,
        bpm: Bpm | None = None,
        voices: VoiceCollection | None = None,
    ) -> Music:
        """Return a new music composition with the specified values replaced."""
        return Music(
            bpm=self._bpm if bpm is None else bpm,
            voices=self._voices if voices is None else voices,
        )
