from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass

from model.music import MusicTimeline
from model.playback.root import EventoMusical, TipoEventoMusical


@dataclass(frozen=True)
class _TempoSegment:
    start: int
    bpm: int
    seconds_at_start: float


class MusicTimelineEventAdapter:
    MAX_VOICES = 4

    def convert(self, music: MusicTimeline) -> tuple[EventoMusical, ...]:
        voices = music.voices()
        if len(voices) > self.MAX_VOICES:
            raise ValueError(
                f"FluidSynth playback supports at most {self.MAX_VOICES} voices."
            )

        tempo_segments = self._tempo_segments(music)
        starts = tuple(segment.start for segment in tempo_segments)
        events: list[tuple[float, int, int, EventoMusical]] = []
        sequence = 0

        for channel, voice in enumerate(voices):
            for start, instrument in sorted(voice.instruments()):
                self._validate_start(start)
                event = EventoMusical(
                    self._seconds_at(start, tempo_segments, starts),
                    TipoEventoMusical.DEFINIR_INSTRUMENTO.value,
                    channel,
                    id_midi=instrument.id(),
                )
                events.append((event.tempo_em_segundos, 0, sequence, event))
                sequence += 1

            for start, note in sorted(voice.notes()):
                self._validate_start(start)
                duration = note.duration()
                if duration <= 0:
                    raise ValueError("Note duration must be greater than zero.")

                pitch = note.id() + 12 * (note.octave().current() - 4)
                if pitch not in range(128):
                    raise ValueError(
                        f"MIDI note {pitch} is outside the valid range 0..127."
                    )

                start_seconds = self._seconds_at(start, tempo_segments, starts)
                end_seconds = self._seconds_at(
                    start + duration, tempo_segments, starts
                )
                note_on = EventoMusical(
                    start_seconds,
                    TipoEventoMusical.TOCAR_NOTA.value,
                    channel,
                    nota_midi=pitch,
                    volume=note.volume().value(),
                )
                note_off = EventoMusical(
                    end_seconds,
                    TipoEventoMusical.PARAR_NOTA.value,
                    channel,
                    nota_midi=pitch,
                )
                events.append((start_seconds, 2, sequence, note_on))
                sequence += 1
                events.append((end_seconds, 1, sequence, note_off))
                sequence += 1

        events.sort(key=lambda item: (item[0], item[1], item[2]))
        return tuple(event for _, _, _, event in events)

    @staticmethod
    def _tempo_segments(music: MusicTimeline) -> tuple[_TempoSegment, ...]:
        changes = sorted(music.bpms())
        if not changes or changes[0][0] != 0:
            raise ValueError("MusicTimeline must define a BPM at beat zero.")

        segments: list[_TempoSegment] = []
        for start, bpm in changes:
            if start < 0:
                raise ValueError("BPM changes cannot occur before beat zero.")
            value = bpm.value()
            if value <= 0:
                raise ValueError("BPM must be greater than zero.")

            if not segments:
                segments.append(_TempoSegment(start, value, 0.0))
                continue

            previous = segments[-1]
            seconds_at_start = previous.seconds_at_start + (
                (start - previous.start) * 60.0 / previous.bpm
            )
            segments.append(_TempoSegment(start, value, seconds_at_start))

        return tuple(segments)

    @staticmethod
    def _seconds_at(
        beat: int | float,
        segments: Sequence[_TempoSegment],
        starts: Sequence[int],
    ) -> float:
        index = bisect_right(starts, beat) - 1
        segment = segments[index]
        return segment.seconds_at_start + (
            (beat - segment.start) * 60.0 / segment.bpm
        )

    @staticmethod
    def _validate_start(start: int) -> None:
        if start < 0:
            raise ValueError("Musical events cannot start before beat zero.")
