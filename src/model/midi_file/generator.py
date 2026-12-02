import midiutil

from model.bpm import Bpm
from model.instrument import Instrument
from model.music import MusicTimeline
from model.note import Note
from model.path import MidiPath

from .root import MidiFile


# TODO tests
class MidiFileGenerator:
    TRACK: int = 0

    def __init__(self) -> None:
        self._file = midiutil.MIDIFile()
        self._duration: float = 0

    def generate(self, path: MidiPath, music: MusicTimeline) -> MidiFile:
        self._file = midiutil.MIDIFile()
        self._duration = 0

        for start, bpm in music.bpms():
            self._add_bpm(start, bpm)

        for channel, voice in enumerate(music.voices()):
            for start, note in voice.notes():
                self._add_note(channel, start, note)

            for start, instrument in voice.instruments():
                self._add_instrument(channel, start, instrument)

        self._save(path.full())
        return MidiFile(path, self._duration)

    def _add_bpm(self, start: float, bpm: Bpm) -> None:
        self._file.addTempo(self.TRACK, start, bpm.value())

    def _add_instrument(self, channel: int, start: float, instrument: Instrument) -> None:
        self._file.addProgramChange(
            tracknum=self.TRACK,
            channel=channel,
            time=start,
            program=instrument.id(),
        )

    def _add_note(self, channel: int, start: float, note: Note) -> None:
        pitch = max(0, min(127, note.id() + 12 * (note.octave().value() - 4)))
        duration = note.beats()
        self._file.addNote(
            track=self.TRACK,
            channel=channel,
            pitch=pitch,
            time=start,
            duration=duration,
            volume=note.volume().value(),
        )
        self._duration = max(self._duration, start + duration)

    def _save(self, path: str) -> None:
        with open(path, 'wb') as file:
            self._file.writeFile(file)
