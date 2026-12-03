from collections.abc import Callable
from itertools import cycle

from model.bpm import Bpm
from model.instrument import Instrument, InstrumentId
from model.note import NoteId
from model.timeline import Timeline
from model.voice import VoiceControl

from .root import Music
from .timeline import MusicTimeline

type Action = Callable[[], None]


class MusicControl:
    """Coordinate music operations and track the last repeatable action."""

    def __init__(self, music: Music) -> None:
        self._music = music
        self._index: int = -1
        self._last_action: Action | None = None
        self._bpms = Timeline[Bpm](self._music.bpm())
        self._cycle = cycle(self._music.voices())
        self._voices: list[VoiceControl] = []

    def timeline(self) -> MusicTimeline:
        voices = [voice.timeline() for voice in self._voices]
        self._index = -1
        return MusicTimeline(self._bpms, voices)

    def rest(self, duration: float) -> None:
        self.voice_control().rest(duration)

    def redo(self) -> None:
        """Repeat the last repeatable action, or insert a rest if none exists."""
        if self._last_action is None:
            self.rest(1)
        else:
            self._last_action()

    def bpm(self) -> Bpm:
        if self._index < 0:
            return self._music.bpm()
        return self._bpms.get(self.voice_control().time()) or self._music.bpm()

    def voice_control(self) -> VoiceControl:
        return self._voices[self._index]

    def add_voice(self) -> None:
        self._index += 1
        next_voice = next(self._cycle)
        self._voices.append(VoiceControl(next_voice))

    def add_bpm(self, bpm: Bpm) -> None:
        if self._index < 0:
            self._music = self._music.with_(bpm=bpm)
            self._bpms.set(0, bpm)
        else:
            self._bpms.set(self.voice_control().time(), bpm)
        self.clear_action()

    def add_note(self, id: NoteId, duration: int) -> None:
        self.voice_control().add_note(id, duration)
        self._last_action = lambda: self.add_note(id, duration)

    def add_instrument(self, id: int | InstrumentId) -> None:
        self.voice_control().add_instrument(Instrument(id))
        self.clear_action()

    def increase_bpm(self) -> None:
        self.add_bpm(self.bpm().increase())

    def decrease_bpm(self) -> None:
        self.add_bpm(self.bpm().decrease())

    def double_volume(self) -> None:
        control = self.voice_control()
        voice = control.voice()
        control.set_voice(voice.with_(volume=voice.volume().double()))
        self.clear_action()

    def shift_instrument(self, amount: int) -> None:
        id = self.voice_control().voice().instrument().id() + amount
        id = min(Instrument.MAX, max(id, Instrument.MIN))
        self.add_instrument(InstrumentId(id))

    def up_octave(self) -> None:
        control = self.voice_control()
        voice = control.voice()
        control.set_voice(voice.with_(octave=voice.octave().up()))
        self.clear_action()

    def down_octave(self) -> None:
        control = self.voice_control()
        voice = control.voice()
        control.set_voice(voice.with_(octave=voice.octave().down()))
        self.clear_action()

    def clear_action(self) -> None:
        self._last_action = None

    def clear(self) -> None:
        """Reset the active voice selection and restore the original voices."""
        self._index = -1
        self._last_action = None
        self._bpms = Timeline[Bpm](self._music.bpm())
        self._cycle = cycle(self._music.voices())
        self._voices = []
