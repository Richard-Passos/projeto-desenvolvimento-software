import unittest

from .collection import InstrumentCollection, InstrumentItem
from .root import Instrument, InstrumentId


# IA Code
class TestInstrumentItem(unittest.TestCase):
    def test_returns_the_given_name_and_instrument(self) -> None:
        piano = Instrument(InstrumentId.ACOUSTIC_GRAND_PIANO)
        item = InstrumentItem('Piano', piano)

        self.assertEqual(item.name(), 'Piano')
        self.assertIs(item.instrument(), piano)


# IA Code
class TestInstrumentCollection(unittest.TestCase):
    def setUp(self) -> None:
        self._collection = InstrumentCollection()
        self._piano = Instrument(InstrumentId.ACOUSTIC_GRAND_PIANO)
        self._violin = Instrument(InstrumentId.VIOLIN)

    def test_new_collection_is_empty(self) -> None:
        self.assertEqual(len(self._collection), 0)
        self.assertEqual(list(self._collection), [])

    def test_get_returns_none_for_an_instrument_that_was_never_added(self) -> None:
        self._collection.add('Piano', self._piano)
        self.assertIsNone(self._collection.get(InstrumentId.VIOLIN))

    def test_get_returns_the_item_for_the_given_instrument_id(self) -> None:
        self._collection.add('Piano', self._piano)
        self._collection.add('Violin', self._violin)

        item = self._collection.get(InstrumentId.VIOLIN)

        assert item is not None
        self.assertEqual(item.name(), 'Violin')
        self.assertIs(item.instrument(), self._violin)
        self.assertEqual(len(self._collection), 2)

    def test_adding_an_instrument_with_the_same_id_replaces_the_item(self) -> None:
        replacement = Instrument(InstrumentId.ACOUSTIC_GRAND_PIANO)
        self._collection.add('Piano', self._piano)
        self._collection.add('Grand Piano', replacement)

        item = self._collection.get(InstrumentId.ACOUSTIC_GRAND_PIANO)

        assert item is not None
        self.assertEqual(item.name(), 'Grand Piano')
        self.assertIs(item.instrument(), replacement)
        self.assertEqual(len(self._collection), 1)

    def test_iteration_returns_items_in_insertion_order(self) -> None:
        self._collection.add('Violin', self._violin)
        self._collection.add('Piano', self._piano)

        instruments = [item.instrument() for item in self._collection]
        self.assertEqual(instruments, [self._violin, self._piano])


if __name__ == '__main__':
    unittest.main()
