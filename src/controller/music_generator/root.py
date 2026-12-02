from collections.abc import Callable
from typing import Protocol

from model.midi_file import MidiFile, NonPositiveDurationError
from model.music import MusicTimeline
from model.path import MidiPath
from model.text_commander import NoMatchError


class View(Protocol):
    def on_generate(self, callback: Callable[[str], MidiFile | None]) -> None: ...


class Feedback(Protocol):
    def show_success(self, text: str) -> None: ...
    def show_error(self, text: str) -> None: ...


class Generator(Protocol):
    def generate(self, path: MidiPath, music: MusicTimeline) -> MidiFile: ...


class Parser(Protocol):
    def parse(self, text: str) -> MusicTimeline: ...


class MusicGeneratorController:
    """Generate MIDI files from text and reports success or invalid message."""

    def __init__(
        self,
        view: View,
        feedback: Feedback,
        destination: MidiPath,
        parser: Parser,
        generator: Generator,
        *,
        on_timeline_generated: Callable[[MusicTimeline], None] | None = None,
    ) -> None:
        self._view = view
        self._feedback = feedback
        self._destination = destination
        self._parser = parser
        self._generator = generator
        self._on_timeline_generated = on_timeline_generated

        view.on_generate(self.generate)

    def generate(self, text: str) -> MidiFile | None:
        try:
            timeline = self._parser.parse(text)
            midi_file = self._generator.generate(self._destination, timeline)
        except NoMatchError, NonPositiveDurationError:
            self._feedback.show_error(
                'Não foi possível gerar a música.'
                ' Confira se os comandos estão escritos corretamente.'
            )
            return None

        if self._on_timeline_generated is not None:
            self._on_timeline_generated(timeline)

        self._feedback.show_success(f'[Música Gerada]: {midi_file.path().name()}')
        return midi_file
