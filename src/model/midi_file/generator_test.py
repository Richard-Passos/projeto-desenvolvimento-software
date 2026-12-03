import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import midiutil

from model.music import MusicTimeline
from model.note import Note
from model.path import MidiPath

from .generator import MidiFileGenerator
from .root import MidiFile


class TestMidiFileGenerator(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)

        self._path = Mock(spec=MidiPath)
        self._path.full.return_value = str(Path(self._temp_dir.name) / 'test.mid')

        self._midi = Mock(spec=midiutil.MIDIFile)
        self._generator = MidiFileGenerator(self._midi)

    def _voice_with_note(self) -> Mock:
        note = Mock(spec=Note)
        note.midi_pitch.return_value = 60
        note.beats.return_value = 1
        note.volume.return_value.value.return_value = 80

        voice = Mock()
        voice.notes.return_value = [(0, note)]
        voice.instruments.return_value = []

        return voice

    def test_generates_midi_file(self) -> None:
        music = Mock(spec=MusicTimeline)
        music.bpms.return_value = []
        music.voices.return_value = [self._voice_with_note()]

        result = self._generator.generate(self._path, music)

        self.assertIsInstance(result, MidiFile)
        self.assertEqual(result.path(), self._path)

    def test_adds_bpm_changes(self) -> None:
        bpm = Mock()
        bpm.value.return_value = 120

        music = Mock(spec=MusicTimeline)
        music.bpms.return_value = [(0, bpm)]
        music.voices.return_value = [self._voice_with_note()]

        self._generator.generate(self._path, music)

        self._midi.addTempo.assert_called_once_with(MidiFileGenerator.TRACK, 0, 120)

    def test_adds_notes(self) -> None:
        music = Mock(spec=MusicTimeline)
        music.bpms.return_value = []
        music.voices.return_value = [self._voice_with_note()]

        result = self._generator.generate(self._path, music)

        self._midi.addNote.assert_called_once_with(
            track=MidiFileGenerator.TRACK,
            channel=0,
            pitch=60,
            time=0,
            duration=1,
            volume=80,
        )
        self.assertEqual(result.duration(), 1)

    def test_adds_instruments(self) -> None:
        instrument = Mock()
        instrument.id.return_value = 24

        voice = self._voice_with_note()
        voice.instruments.return_value = [(0, instrument)]

        music = Mock(spec=MusicTimeline)
        music.bpms.return_value = []
        music.voices.return_value = [voice]

        self._generator.generate(self._path, music)

        self._midi.addProgramChange.assert_called_once_with(
            tracknum=MidiFileGenerator.TRACK,
            channel=0,
            time=0,
            program=24,
        )

    def test_assigns_channels_by_voice_order(self) -> None:
        music = Mock(spec=MusicTimeline)
        music.bpms.return_value = []
        music.voices.return_value = [
            self._voice_with_note(),
            self._voice_with_note(),
        ]

        self._generator.generate(self._path, music)

        channels = [
            call.kwargs['channel'] for call in self._midi.addNote.call_args_list
        ]
        self.assertEqual(channels, [0, 1])


if __name__ == '__main__':
    unittest.main()
