import os
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from model.bpm import Bpm
from model.instrument import Instrument
from model.midi_file import MidiFile
from model.music import MusicTimeline
from model.note import Note, NoteId
from model.octave import Octave
from model.player import FluidSynthEventPlayer
from model.player.root import Player, PlayerError
from model.timeline import Timeline
from model.voice import VoiceTimeline
from model.volume import Volume

from .music_timeline_adapter import MusicTimelineEventAdapter
from .music_timeline_playback import MusicTimelineFluidSynthPlayback
from .root import EventoMusical, LoadFailedError, Playback, PlaybackState, TipoEventoMusical


class _FakeSynthesizer:
    def __init__(self) -> None:
        self.calls: list[tuple[object, ...]] = []

    def start(self, driver: str | None = None) -> None:
        self.calls.append(('start', driver))

    def sfload(self, filename: str) -> int:
        self.calls.append(('sfload', filename))
        return 0

    def program_change(self, channel: int, program: int) -> None:
        self.calls.append(('program', channel, program))

    def noteon(self, channel: int, key: int, velocity: int) -> None:
        self.calls.append(('noteon', channel, key, velocity))

    def noteoff(self, channel: int, key: int) -> None:
        self.calls.append(('noteoff', channel, key))

    def delete(self) -> None:
        self.calls.append(('delete',))


# IA Code
class TestPlayback(unittest.TestCase):
    def setUp(self) -> None:
        self._player = Mock(spec_set=Player)
        self._player.busy.return_value = True
        self._playback = Playback(self._player)

    def _midi_file(self, path: str, duration: float) -> Mock:
        file = Mock(spec_set=MidiFile)
        file.path.return_value.full.return_value = path
        file.duration.return_value = duration
        return file

    def _start_playback(self) -> None:
        self._playback.load(self._midi_file('song.mid', 10.0))
        self._playback.play()

    def test_starts_stopped_with_zero_duration(self) -> None:
        self.assertIs(self._playback.state(), PlaybackState.STOPPED)
        self.assertEqual(self._playback.duration(), 0.0)
        self._player.load.assert_not_called()

    def test_load_updates_duration_and_stops_playback(self) -> None:
        self._start_playback()
        file = self._midi_file('next.mid', 24.5)

        self._playback.load(file)

        self._player.load.assert_called_with('next.mid')
        self.assertEqual(self._playback.duration(), 24.5)
        self.assertIs(self._playback.state(), PlaybackState.STOPPED)

    def test_failed_load_raises_load_failed_error_and_keeps_the_current_track(
        self,
    ) -> None:
        self._start_playback()
        self._player.load.side_effect = PlayerError()
        file = self._midi_file('invalid.mid', 20.0)

        with self.assertRaises(LoadFailedError):
            self._playback.load(file)

        self.assertEqual(self._playback.duration(), 10.0)
        self.assertTrue(self._playback.playing())
        file.duration.assert_not_called()

    def test_play_starts_the_player_only_once(self) -> None:
        self._playback.load(self._midi_file('song.mid', 10.0))

        self._playback.play()
        self._playback.play()

        self._player.play.assert_called_once_with()
        self._player.unpause.assert_not_called()
        self.assertTrue(self._playback.playing())

    def test_failed_play_keeps_playback_stopped(self) -> None:
        self._player.play.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.play()

        self.assertIs(self._playback.state(), PlaybackState.STOPPED)

    def test_pause_does_nothing_when_stopped(self) -> None:
        self._playback.pause()

        self._player.pause.assert_not_called()
        self.assertIs(self._playback.state(), PlaybackState.STOPPED)

    def test_pause_pauses_the_player_only_once(self) -> None:
        self._start_playback()

        self._playback.pause()
        self._playback.pause()

        self._player.pause.assert_called_once_with()
        self.assertTrue(self._playback.paused())
        self.assertFalse(self._playback.playing())

    def test_failed_pause_keeps_playback_playing(self) -> None:
        self._start_playback()
        self._player.pause.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.pause()

        self.assertTrue(self._playback.playing())

    def test_play_resumes_a_paused_track(self) -> None:
        self._start_playback()
        self._playback.pause()

        self._playback.play()

        self._player.unpause.assert_called_once_with()
        self._player.play.assert_called_once_with()
        self.assertTrue(self._playback.playing())

    def test_failed_resume_keeps_playback_paused(self) -> None:
        self._start_playback()
        self._playback.pause()
        self._player.unpause.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.play()

        self.assertTrue(self._playback.paused())

    def test_stop_stops_the_player(self) -> None:
        self._start_playback()

        self._playback.stop()

        self._player.stop.assert_called_once_with()
        self.assertIs(self._playback.state(), PlaybackState.STOPPED)

    def test_failed_stop_keeps_playback_playing(self) -> None:
        self._start_playback()
        self._player.stop.side_effect = PlayerError()

        with self.assertRaises(PlayerError):
            self._playback.stop()

        self.assertTrue(self._playback.playing())

    def test_playback_stops_when_the_track_ends(self) -> None:
        self._start_playback()
        self._player.busy.return_value = False

        self.assertIs(self._playback.state(), PlaybackState.STOPPED)

    def test_paused_track_stays_paused_when_the_player_is_idle(self) -> None:
        self._start_playback()
        self._playback.pause()
        self._player.busy.return_value = False

        self.assertTrue(self._playback.paused())

    def test_position_returns_the_player_position(self) -> None:
        self._player.position.return_value = 2.5
        self.assertEqual(self._playback.position(), 2.5)


class TestMusicTimelineEventAdapter(unittest.TestCase):
    def setUp(self) -> None:
        self._adapter = MusicTimelineEventAdapter()

    def test_converts_notes_and_tempo_changes_to_sorted_events(self) -> None:
        bpms = Timeline(Bpm(120))
        bpms.set(1, Bpm(60))
        notes = Timeline[Note]()
        notes.set(2, Note(NoteId.C, 1, Volume(90), Octave(5)))
        instruments = Timeline(Instrument(7))
        voices = [VoiceTimeline(notes, instruments)]
        music = MusicTimeline(bpms, voices)

        events = self._adapter.convert(music)

        self.assertEqual(
            [
                (event.tempo_em_segundos, event.tipo, event.canal)
                for event in events
            ],
            [
                (0.0, TipoEventoMusical.DEFINIR_INSTRUMENTO.value, 0),
                (1.5, TipoEventoMusical.TOCAR_NOTA.value, 0),
                (5.5, TipoEventoMusical.PARAR_NOTA.value, 0),
            ],
        )
        self.assertEqual(
            events[1].nota_midi,
            NoteId.C.value + 12,
        )
        self.assertEqual(events[1].volume, 90)
        self.assertEqual(events[0].id_midi, 7)

    def test_orders_instrument_changes_before_notes_at_same_time(self) -> None:
        notes = Timeline[Note]()
        notes.set(0, Note(NoteId.C, 1, Volume(90), Octave(4)))
        instruments = Timeline(Instrument(7))
        music = MusicTimeline(
            Timeline(Bpm(120)),
            [VoiceTimeline(notes, instruments)],
        )

        events = self._adapter.convert(music)

        self.assertEqual(
            [event.tipo for event in events[:2]],
            [
                TipoEventoMusical.DEFINIR_INSTRUMENTO.value,
                TipoEventoMusical.TOCAR_NOTA.value,
            ],
        )

    def test_rejects_timelines_without_a_bpm_at_zero(self) -> None:
        notes = Timeline[Note]()
        instruments = Timeline(Instrument(0))
        music = MusicTimeline(
            Timeline[Bpm](),
            [VoiceTimeline(notes, instruments)],
        )

        with self.assertRaisesRegex(ValueError, 'BPM at beat zero'):
            self._adapter.convert(music)

    def test_rejects_more_voices_than_the_audio_adapter_supports(self) -> None:
        empty_voice = VoiceTimeline(Timeline[Note](), Timeline[Instrument]())
        music = MusicTimeline(
            Timeline(Bpm(120)),
            [empty_voice] * (MusicTimelineEventAdapter.MAX_VOICES + 1),
        )

        with self.assertRaisesRegex(ValueError, 'at most 4 voices'):
            self._adapter.convert(music)

    def test_consecutive_notes_have_no_silent_gaps_across_figures(self) -> None:
        from model.voice import Voice, VoiceControl

        control = VoiceControl(Voice(Volume(100), Octave(4), Instrument(0)))
        control.add_note(NoteId.C, 2)  # half note: 2 beats -> 0.0..1.0s at 120 BPM
        control.add_note(NoteId.D, 3)  # quarter note: 1 beat -> 1.0..1.5s
        control.add_note(NoteId.E, 4)  # eighth note: 0.5 beat -> 1.5..1.75s
        music = MusicTimeline(Timeline(Bpm(120)), [control.timeline()])

        events = self._adapter.convert(music)
        note_events = [
            (e.tempo_em_segundos, e.tipo, e.nota_midi)
            for e in events
            if e.tipo != TipoEventoMusical.DEFINIR_INSTRUMENTO.value
        ]
        self.assertEqual(
            note_events,
            [
                (0.0, TipoEventoMusical.TOCAR_NOTA.value, NoteId.C.value),
                (1.0, TipoEventoMusical.PARAR_NOTA.value, NoteId.C.value),
                (1.0, TipoEventoMusical.TOCAR_NOTA.value, NoteId.D.value),
                (1.5, TipoEventoMusical.PARAR_NOTA.value, NoteId.D.value),
                (1.5, TipoEventoMusical.TOCAR_NOTA.value, NoteId.E.value),
                (1.75, TipoEventoMusical.PARAR_NOTA.value, NoteId.E.value),
            ],
        )


class TestMusicTimelineFluidSynthPlayback(unittest.TestCase):
    def test_playback_converts_timeline_and_delegates_controls(self) -> None:
        note = Note(NoteId.C, 1, Volume(90), Octave(5))
        notes = Timeline[Note]()
        notes.set(0, note)
        music = MusicTimeline(
            Timeline(Bpm(120)),
            [VoiceTimeline(notes, Timeline(Instrument(3)))],
        )
        player = Mock()
        player.play.return_value = Mock()

        with TemporaryDirectory() as directory:
            soundfont = Path(directory) / 'test.sf2'
            soundfont.touch()
            playback = MusicTimelineFluidSynthPlayback(
                music,
                soundfont,
                player=player,
            )

        thread = playback.play()
        playback.pause()
        playback.resume()
        playback.stop()
        playback.close()

        events = player.play.call_args.args[0]
        self.assertIs(thread, player.play.return_value)
        self.assertEqual(events[1].nota_midi, NoteId.C.value + 12)
        player.pause.assert_called_once_with()
        player.resume.assert_called_once_with()
        player.stop.assert_called_once_with()
        player.close.assert_called_once_with()

    def test_event_player_dispatches_events_to_the_synthesizer(self) -> None:
        synthesizer = _FakeSynthesizer()
        events = (
            EventoMusical(
                0.0,
                TipoEventoMusical.DEFINIR_INSTRUMENTO.value,
                0,
                id_midi=3,
            ),
            EventoMusical(
                0.0,
                TipoEventoMusical.TOCAR_NOTA.value,
                0,
                nota_midi=60,
                volume=90,
            ),
            EventoMusical(
                0.0,
                TipoEventoMusical.PARAR_NOTA.value,
                0,
                nota_midi=60,
            ),
        )

        with TemporaryDirectory() as directory:
            soundfont = Path(directory) / 'test.sf2'
            soundfont.touch()
            player = FluidSynthEventPlayer(
                soundfont,
                synthesizer=synthesizer,
            )
            thread = player.play(events)
            thread.join(timeout=1)
            player.close()

        self.assertFalse(thread.is_alive())
        self.assertEqual(
            [call[0] for call in synthesizer.calls],
            ['start', 'sfload', 'program', 'noteon', 'noteoff', 'delete'],
        )

    def test_non_owning_playback_close_stops_without_closing_shared_player(self) -> None:
        notes = Timeline[Note]()
        notes.set(0, Note(NoteId.C, 3, Volume(100), Octave(4)))
        music = MusicTimeline(
            Timeline(Bpm(120)),
            [VoiceTimeline(notes, Timeline(Instrument(0)))],
        )
        player = Mock()
        with TemporaryDirectory() as directory:
            soundfont = Path(directory) / 'test.sf2'
            soundfont.touch()
            playback = MusicTimelineFluidSynthPlayback(
                music,
                soundfont,
                player=player,
                close_player_on_close=False,
            )

        playback.close()

        player.stop.assert_called_once_with()
        player.close.assert_not_called()

    def test_default_driver_prefers_dsound_on_windows_and_respects_env(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != 'FLUIDSYNTH_DRIVER'}
        with patch.dict(os.environ, env, clear=True):
            with patch('model.player.fluidsynth.sys.platform', 'win32'):
                self.assertEqual(FluidSynthEventPlayer.default_driver(), 'dsound')

        with patch.dict(os.environ, {'FLUIDSYNTH_DRIVER': 'wasapi'}):
            self.assertEqual(FluidSynthEventPlayer.default_driver(), 'wasapi')

    def test_event_player_schedules_rapid_sub_50ms_events_promptly(self) -> None:
        synthesizer = _FakeSynthesizer()
        events = (
            EventoMusical(0.0, TipoEventoMusical.TOCAR_NOTA.value, 0, nota_midi=60, volume=90),
            EventoMusical(0.012, TipoEventoMusical.PARAR_NOTA.value, 0, nota_midi=60),
            EventoMusical(0.012, TipoEventoMusical.TOCAR_NOTA.value, 0, nota_midi=62, volume=90),
            EventoMusical(0.024, TipoEventoMusical.PARAR_NOTA.value, 0, nota_midi=62),
        )

        with TemporaryDirectory() as directory:
            soundfont = Path(directory) / 'test.sf2'
            soundfont.touch()
            player = FluidSynthEventPlayer(soundfont, synthesizer=synthesizer)
            started = time.perf_counter()
            thread = player.play(events)
            thread.join(timeout=1)
            elapsed = time.perf_counter() - started
            player.close()

        self.assertFalse(thread.is_alive())
        self.assertLess(elapsed, 0.15)
        self.assertEqual(
            [call[:3] for call in synthesizer.calls if call[0] in ('noteon', 'noteoff')],
            [
                ('noteon', 0, 60),
                ('noteoff', 0, 60),
                ('noteon', 0, 62),
                ('noteoff', 0, 62),
            ],
        )

    def test_event_player_tracks_playing_paused_and_position(self) -> None:
        synthesizer = _FakeSynthesizer()
        events = (
            EventoMusical(0.0, TipoEventoMusical.TOCAR_NOTA.value, 0, nota_midi=60, volume=90),
            EventoMusical(0.25, TipoEventoMusical.PARAR_NOTA.value, 0, nota_midi=60),
        )

        with TemporaryDirectory() as directory:
            soundfont = Path(directory) / 'test.sf2'
            soundfont.touch()
            player = FluidSynthEventPlayer(soundfont, synthesizer=synthesizer)
            self.assertFalse(player.playing())
            self.assertFalse(player.paused())
            self.assertEqual(player.position(), 0.0)

            player.play(events)
            self.assertTrue(player.playing())
            time.sleep(0.04)
            pos_playing = player.position()
            self.assertGreater(pos_playing, 0.0)

            player.pause()
            self.assertFalse(player.playing())
            self.assertTrue(player.paused())
            paused_pos = player.position()
            time.sleep(0.04)
            self.assertEqual(player.position(), paused_pos)

            player.resume()
            self.assertTrue(player.playing())
            player.stop()
            self.assertFalse(player.playing())
            self.assertFalse(player.paused())
            self.assertEqual(player.position(), 0.0)
            player.close()


if __name__ == '__main__':
    unittest.main()
