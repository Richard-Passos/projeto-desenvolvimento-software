from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

import pygame


@dataclass(frozen=True)
class RollNote:
    """Immutable DTO representing a single note placed on a voice lane."""

    voice_index: int
    midi_pitch: int
    start_beat: float
    duration_beats: float


@dataclass(frozen=True)
class RollBpmTimeline:
    """Piecewise-constant BPM timeline supporting smooth beat/time conversion."""

    changes: tuple[tuple[float, int], ...] = ((0.0, 120),)

    @classmethod
    def from_points(
        cls,
        points: Iterable[tuple[float, int]],
        default_bpm: int = 120,
    ) -> RollBpmTimeline:
        ordered: dict[float, int] = {}
        for beat, bpm in sorted((float(b), int(v)) for b, v in points):
            if beat >= 0.0 and bpm > 0:
                ordered[beat] = bpm
        if 0.0 not in ordered:
            ordered[0.0] = max(1, int(default_bpm))
        items = tuple(sorted(ordered.items()))
        return cls(items)

    def get_at(self, beat: float) -> int:
        if not self.changes:
            return 120
        target = max(0.0, float(beat))
        starts = [item[0] for item in self.changes]
        idx = max(0, bisect_right(starts, target) - 1)
        return self.changes[idx][1]

    def seconds_at_beat(self, beat: float) -> float:
        target = max(0.0, float(beat))
        if not self.changes:
            return target * 60.0 / 120.0
        elapsed = 0.0
        for idx, (start, bpm) in enumerate(self.changes):
            next_start = (
                self.changes[idx + 1][0]
                if idx + 1 < len(self.changes)
                else target
            )
            if target <= next_start or idx + 1 == len(self.changes):
                return elapsed + max(0.0, target - start) * 60.0 / bpm
            elapsed += max(0.0, next_start - start) * 60.0 / bpm
        return elapsed

    def beat_at_seconds(self, elapsed_seconds: float) -> float:
        remaining = max(0.0, float(elapsed_seconds))
        if not self.changes:
            return remaining * 120.0 / 60.0
        for idx, (start, bpm) in enumerate(self.changes):
            if idx + 1 >= len(self.changes):
                return start + remaining * bpm / 60.0
            next_start = self.changes[idx + 1][0]
            seg_seconds = max(0.0, next_start - start) * 60.0 / bpm
            if remaining <= seg_seconds:
                return start + remaining * bpm / 60.0
            remaining -= seg_seconds
        last_start, last_bpm = self.changes[-1]
        return last_start + remaining * last_bpm / 60.0


class RollPlaybackState(StrEnum):
    """Playback state tracked by the scrolling piano-roll."""

    STOPPED = 'stopped'
    PLAYING = 'playing'
    PAUSED = 'paused'


class PainelPianoRollView:
    """Stores parsed DTO notes, BPM timeline, and beat cursor for V0..V3."""

    MAX_VOICES = 4

    def __init__(self) -> None:
        self._voices: tuple[list[RollNote], ...] = tuple(
            [] for _ in range(self.MAX_VOICES)
        )
        self._bpm_timeline = RollBpmTimeline()
        self._state = RollPlaybackState.STOPPED
        self._current_beat = 0.0
        self._total_beats = 0.0

    def definir_dados(
        self,
        notes: Iterable[RollNote],
        bpm_timeline: RollBpmTimeline | None = None,
    ) -> None:
        buckets: tuple[list[RollNote], ...] = tuple(
            [] for _ in range(self.MAX_VOICES)
        )
        total_beats = 0.0
        for note in notes:
            if note.voice_index in range(self.MAX_VOICES):
                buckets[note.voice_index].append(note)
                total_beats = max(
                    total_beats, note.start_beat + note.duration_beats
                )
        for bucket in buckets:
            bucket.sort(key=lambda item: (item.start_beat, item.midi_pitch))
        self._voices = buckets
        self._total_beats = total_beats
        if bpm_timeline is not None:
            self._bpm_timeline = bpm_timeline

    def notas_da_voz(self, voice_index: int) -> tuple[RollNote, ...]:
        if voice_index not in range(self.MAX_VOICES):
            raise ValueError('A voz deve estar entre 0 e 3.')
        return tuple(self._voices[voice_index])

    def todas_as_notas(self) -> tuple[RollNote, ...]:
        return tuple(
            note for bucket in self._voices for note in bucket
        )

    def bpm_timeline(self) -> RollBpmTimeline:
        return self._bpm_timeline

    def estado(self) -> RollPlaybackState:
        return self._state

    def current_beat(self) -> float:
        return self._current_beat

    def definir_current_beat(self, beat: float) -> None:
        self._current_beat = max(0.0, float(beat))

    def active_bpm(self, fallback_bpm: int = 120) -> int:
        if not self._bpm_timeline.changes:
            return fallback_bpm
        return self._bpm_timeline.get_at(self._current_beat)

    def scroll_speed_px_per_sec(
        self,
        pixels_per_beat: float = 48.0,
        fallback_bpm: int = 120,
    ) -> float:
        return (self.active_bpm(fallback_bpm) / 60.0) * pixels_per_beat

    def iniciar_reproducao(self) -> None:
        if self._state == RollPlaybackState.STOPPED:
            self._current_beat = 0.0
        self._state = RollPlaybackState.PLAYING

    def pausar_reproducao(self) -> None:
        if self._state == RollPlaybackState.PLAYING:
            self._state = RollPlaybackState.PAUSED

    def parar_reproducao(self) -> None:
        self._state = RollPlaybackState.STOPPED
        self._current_beat = 0.0

    def avancar(self, dt: float, fallback_bpm: int = 120) -> float:
        if self._state == RollPlaybackState.STOPPED:
            self._current_beat = 0.0
            return 0.0
        if self._state == RollPlaybackState.PAUSED or dt <= 0.0:
            return self._current_beat
        active_bpm = self.active_bpm(fallback_bpm)
        self._current_beat += float(dt) * (active_bpm / 60.0)
        return self._current_beat

    def sincronizar_audio(
        self,
        *,
        playing: bool | None,
        paused: bool | None,
        position_seconds: float | None,
        dt: float,
        fallback_bpm: int = 120,
    ) -> float:
        if playing is True:
            self._state = RollPlaybackState.PLAYING
            if position_seconds is not None:
                self._current_beat = self._bpm_timeline.beat_at_seconds(
                    max(0.0, position_seconds)
                )
            else:
                self.avancar(dt, fallback_bpm)
        elif paused is True:
            self._state = RollPlaybackState.PAUSED
            if position_seconds is not None:
                self._current_beat = self._bpm_timeline.beat_at_seconds(
                    max(0.0, position_seconds)
                )
        elif playing is False and paused is False:
            self.parar_reproducao()
        else:
            self.avancar(dt, fallback_bpm)
            if (
                self._state == RollPlaybackState.PLAYING
                and self._total_beats > 0.0
                and self._current_beat >= self._total_beats
            ):
                self.parar_reproducao()
        return self._current_beat


class VoiceRollRenderer:
    """Renders horizontal scrolling glow piano-roll rectangles for V0..V3."""

    NOTE_HEIGHT: int = 6
    PIXELS_PER_BEAT: float = 48.0
    NOTE_GAP: float = 2.0
    PLAYHEAD_OFFSET_X: int = 40
    MIN_NOTE_WIDTH: int = 4
    TRACK_PADDING_Y: int = 4
    GLOW_INFLATE: int = 6
    GLOW_BORDER_RADIUS: int = 4
    NOTE_BORDER_RADIUS: int = 2
    GLOW_ALPHA_ACTIVE: int = 110
    GLOW_ALPHA_INACTIVE: int = 45
    ACTIVE_CORE_ALPHA: int = 140
    PLAYHEAD_ALPHA: int = 85

    VOICE_COLORS: dict[int, tuple[int, int, int]] = {
        0: (79, 195, 247),
        1: (255, 213, 79),
        2: (255, 138, 61),
        3: (255, 92, 168),
    }

    def __init__(self) -> None:
        self._layer_cache: dict[
            tuple[int, int], tuple[pygame.Surface, pygame.Surface]
        ] = {}

    @staticmethod
    def pitch_bounds(
        notes: Sequence[RollNote],
        base_octave: int = 4,
    ) -> tuple[int, int]:
        center = 65 + 12 * (base_octave - 4)
        low = max(0, center - 12)
        high = min(127, center + 12)
        if notes:
            min_note = max(0, min(note.midi_pitch for note in notes) - 2)
            max_note = min(127, max(note.midi_pitch for note in notes) + 2)
            low = min(low, min_note)
            high = max(high, max_note)
        return low, max(low + 1, high)

    def _layers(self, size: tuple[int, int]) -> tuple[pygame.Surface, pygame.Surface]:
        cached = self._layer_cache.get(size)
        if cached is None:
            halo = pygame.Surface(size, pygame.SRCALPHA)
            core = pygame.Surface(size, pygame.SRCALPHA)
            cached = (halo, core)
            self._layer_cache[size] = cached
        return cached

    def render_track(
        self,
        surface: pygame.Surface,
        track_rect: pygame.Rect,
        voice_index: int,
        notes: Sequence[RollNote],
        current_beat: float,
        *,
        base_octave: int = 4,
        scale: float = 1.0,
        playback_active: bool = True,
    ) -> int:
        if track_rect.width <= 0 or track_rect.height <= 0:
            return 0

        prev_clip = surface.get_clip()
        surface.set_clip(track_rect)
        try:
            note_h = max(2, round(self.NOTE_HEIGHT * scale))
            px_per_beat = self.PIXELS_PER_BEAT * scale
            note_gap = self.NOTE_GAP * scale
            playhead_x = track_rect.left + round(self.PLAYHEAD_OFFSET_X * scale)
            min_w = max(2, round(self.MIN_NOTE_WIDTH * scale))
            pad_y = round(self.TRACK_PADDING_Y * scale)
            glow_inflate = max(2, round(self.GLOW_INFLATE * scale))
            glow_radius = max(1, round(self.GLOW_BORDER_RADIUS * scale))
            note_radius = max(1, round(self.NOTE_BORDER_RADIUS * scale))

            min_pitch, max_pitch = self.pitch_bounds(notes, base_octave)
            pitch_span = max(1, max_pitch - min_pitch)
            usable_h = max(0.0, track_rect.height - note_h - 2 * pad_y)
            color = self.VOICE_COLORS.get(voice_index, self.VOICE_COLORS[0])

            halo_layer, core_layer = self._layers(track_rect.size)
            halo_layer.fill((0, 0, 0, 0))

            local_playhead_x = playhead_x - track_rect.left
            if 0 <= local_playhead_x < track_rect.width:
                pygame.draw.line(
                    halo_layer,
                    (*color, self.PLAYHEAD_ALPHA),
                    (local_playhead_x, 2),
                    (local_playhead_x, max(2, track_rect.height - 2)),
                    max(1, round(scale)),
                )

            visible: list[tuple[pygame.Rect, pygame.Rect, bool]] = []
            any_active = False
            for note in notes:
                x = playhead_x + (note.start_beat - current_beat) * px_per_beat
                w = max(float(min_w), note.duration_beats * px_per_beat - note_gap)
                if x + w < track_rect.left or x > track_rect.right:
                    continue

                t = (note.midi_pitch - min_pitch) / pitch_span
                t = max(0.0, min(1.0, t))
                y = track_rect.top + pad_y + (1.0 - t) * usable_h
                is_active = playback_active and (
                    note.start_beat <= current_beat < (note.start_beat + note.duration_beats)
                )
                if is_active:
                    any_active = True

                screen_rect = pygame.Rect(
                    round(x), round(y), max(min_w, round(w)), note_h
                )
                local_rect = screen_rect.move(-track_rect.left, -track_rect.top)
                alpha = (
                    self.GLOW_ALPHA_ACTIVE if is_active else self.GLOW_ALPHA_INACTIVE
                )
                pygame.draw.rect(
                    halo_layer,
                    (*color, alpha),
                    local_rect.inflate(glow_inflate, glow_inflate),
                    border_radius=glow_radius,
                )
                visible.append((screen_rect, local_rect, is_active))

            surface.blit(halo_layer, track_rect.topleft)

            for screen_rect, _, _ in visible:
                pygame.draw.rect(
                    surface, color, screen_rect, border_radius=note_radius
                )

            if any_active:
                core_layer.fill((0, 0, 0, 0))
                for _, local_rect, is_active in visible:
                    if not is_active:
                        continue
                    core_rect = (
                        local_rect.inflate(-2, -2)
                        if local_rect.height >= 4 and local_rect.width >= 4
                        else local_rect
                    )
                    pygame.draw.rect(
                        core_layer,
                        (255, 255, 255, self.ACTIVE_CORE_ALPHA),
                        core_rect,
                        border_radius=max(1, note_radius - 1),
                    )
                surface.blit(core_layer, track_rect.topleft)

            return len(visible)
        finally:
            surface.set_clip(
                None if prev_clip == surface.get_rect() else prev_clip
            )

    def render_all(
        self,
        surface: pygame.Surface,
        track_rects: Sequence[pygame.Rect],
        piano_roll: PainelPianoRollView,
        *,
        base_octaves: Sequence[int] = (4, 4, 4, 4),
        scale: float = 1.0,
    ) -> int:
        current_beat = piano_roll.current_beat()
        playback_active = piano_roll.estado() != RollPlaybackState.STOPPED
        total = 0
        for voice_index in range(min(PainelPianoRollView.MAX_VOICES, len(track_rects))):
            octave = (
                base_octaves[voice_index]
                if voice_index < len(base_octaves)
                else 4
            )
            total += self.render_track(
                surface,
                track_rects[voice_index],
                voice_index,
                piano_roll.notas_da_voz(voice_index),
                current_beat,
                base_octave=octave,
                scale=scale,
                playback_active=playback_active,
            )
        return total
