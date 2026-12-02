from collections.abc import Iterator

from .root import Instrument, InstrumentId


# TODO tests
class InstrumentItem:
    """Represent an instrument and its associated name."""

    def __init__(self, name: str, instrument: Instrument) -> None:
        self._name = name
        self._instrument = instrument

    def name(self) -> str:
        return self._name

    def instrument(self) -> Instrument:
        return self._instrument


class InstrumentCollection:
    """Store and retrieve instruments by their ID."""

    def __init__(self) -> None:
        self._items: dict[InstrumentId, InstrumentItem] = {}

    def add(self, name: str, instrument: Instrument) -> None:
        self._items[instrument.id()] = InstrumentItem(name, instrument)

    def get(self, id: InstrumentId) -> InstrumentItem | None:
        return self._items.get(id)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[InstrumentItem]:
        return iter(self._items.values())
