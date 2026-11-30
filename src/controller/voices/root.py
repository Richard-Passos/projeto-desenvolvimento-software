from collections.abc import Callable
from functools import partial
from typing import Protocol

from model.voice import Voice

type Action = Callable[[], None]
type SelectInstrument = Callable[[int], None]


class View(Protocol):
    def set_voice(self, voice: int, details: Voice) -> None: ...
    def on_select_instrument(self, voice: int, callback: SelectInstrument) -> None: ...
    def on_octave_decrease(self, voice: int, action: Action) -> None: ...
    def on_octave_increase(self, voice: int, action: Action) -> None: ...
    def on_volume_decrease(self, voice: int, action: Action) -> None: ...
    def on_volume_increase(self, voice: int, action: Action) -> None: ...


class VoiceCollection(Protocol):
    def __len__(self) -> int: ...
    def __getitem__(self, index: int) -> Voice: ...
    def set_instrument(self, index: int, id: int) -> None: ...
    def increase_volume(self, index: int) -> None: ...
    def decrease_volume(self, index: int) -> None: ...
    def up_octave(self, index: int) -> None: ...
    def down_octave(self, index: int) -> None: ...


class VoicesController:
    """Displays each voice and refreshes its row when its settings change."""

    def __init__(self, view: View, voices: VoiceCollection, on_change: Action) -> None:
        self._view = view
        self._voices = voices
        self._on_change = on_change

        for index in range(len(voices)):
            voice = index + 1
            view.on_select_instrument(voice, partial(self.set_instrument, index))
            view.on_octave_decrease(voice, partial(self.decrease_octave, index))
            view.on_octave_increase(voice, partial(self.increase_octave, index))
            view.on_volume_decrease(voice, partial(self.decrease_volume, index))
            view.on_volume_increase(voice, partial(self.increase_volume, index))
            self._voice_changed(index)

    def set_instrument(self, index: int, instrument_id: int) -> None:
        self._voices.set_instrument(index, instrument_id)
        self._voice_changed(index)

    def decrease_octave(self, index: int) -> None:
        self._voices.down_octave(index)
        self._voice_changed(index)

    def increase_octave(self, index: int) -> None:
        self._voices.up_octave(index)
        self._voice_changed(index)

    def decrease_volume(self, index: int) -> None:
        self._voices.decrease_volume(index)
        self._voice_changed(index)

    def increase_volume(self, index: int) -> None:
        self._voices.increase_volume(index)
        self._voice_changed(index)

    def _voice_changed(self, index: int) -> None:
        self._view.set_voice(index + 1, self._voices[index])
        self._on_change()
