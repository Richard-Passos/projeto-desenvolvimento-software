from collections.abc import Callable
from functools import partial
from typing import Protocol

from model.instrument import InstrumentId
from model.voice import Voice

type Action = Callable[[], None]
type SelectInstrument = Callable[[InstrumentId], None]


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
    def set_instrument(self, index: int, id: InstrumentId) -> None: ...
    def increase_volume(self, index: int) -> None: ...
    def decrease_volume(self, index: int) -> None: ...
    def up_octave(self, index: int) -> None: ...
    def down_octave(self, index: int) -> None: ...


class VoicesController:
    """Handles voice settings and keeps the view synchronized."""

    def __init__(self, view: View, voices: VoiceCollection) -> None:
        self._view = view
        self._voices = voices

        for index in range(len(voices)):
            view.on_select_instrument(index, partial(self.set_instrument, index))
            view.on_octave_decrease(index, partial(self.decrease_octave, index))
            view.on_octave_increase(index, partial(self.increase_octave, index))
            view.on_volume_decrease(index, partial(self.decrease_volume, index))
            view.on_volume_increase(index, partial(self.increase_volume, index))
            self._voice_changed(index)

    def set_instrument(self, index: int, instrument_id: InstrumentId) -> None:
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
        self._view.set_voice(index, self._voices[index])
