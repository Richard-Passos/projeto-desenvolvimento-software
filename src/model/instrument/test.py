import unittest

from .catalog import (
    INSTRUMENTOS_GM,
    InstrumentDefinition,
    default_instrument_collection,
)
from .root import Instrument, InstrumentId, InstrumentOutOfRangeError
from utils.error import OutOfRangeError


# IA Code
class TestInstrumentId(unittest.TestCase):
    def test_defines_one_instrument_for_each_program_id(self) -> None:
        program_ids = [member.value for member in InstrumentId.__members__.values()]

        self.assertCountEqual(program_ids, range(128))


class TestInstrument(unittest.TestCase):
    def test_id_returns_integer_value_of_selected_instrument(self) -> None:
        for instrument_id in InstrumentId:
            with self.subTest(instrument=instrument_id.name):
                instrument = Instrument(instrument_id)
                result = instrument.id()

                self.assertIs(type(result), int)
                self.assertEqual(result, instrument_id.value)

    def test_accepts_an_integer_program_id(self) -> None:
        self.assertEqual(Instrument(42).id(), 42)

    def test_rejects_program_ids_outside_the_general_midi_range(self) -> None:
        with self.assertRaises(InstrumentOutOfRangeError):
            Instrument(Instrument.MIN - 1)
        with self.assertRaises(InstrumentOutOfRangeError):
            Instrument(Instrument.MAX + 1)

    def test_range_error_remains_catchable_as_shared_error(self) -> None:
        with self.assertRaises(OutOfRangeError):
            Instrument(Instrument.MAX + 1)


class TestInstrumentCatalog(unittest.TestCase):
    def test_defines_all_128_general_midi_instruments(self) -> None:
        self.assertEqual(len(INSTRUMENTOS_GM), 128)
        self.assertEqual(
            [item.programa_midi for item in INSTRUMENTOS_GM], list(range(128))
        )
        self.assertEqual(INSTRUMENTOS_GM[0].nome, 'Acoustic Grand Piano')

    def test_validates_definition_bounds_and_labels(self) -> None:
        with self.assertRaises(InstrumentOutOfRangeError):
            InstrumentDefinition(128, 'Invalid', 'None')
        with self.assertRaises(ValueError):
            InstrumentDefinition(0, '', 'Pianos')

    def test_builds_compatible_instrument_collection(self) -> None:
        collection = default_instrument_collection()
        self.assertEqual(len(collection), 128)
        item = collection.get(InstrumentId.VIOLIN)
        self.assertIsNotNone(item)
        assert item is not None
        self.assertEqual(item.name(), 'Violin')
        self.assertEqual(item.instrument().id(), InstrumentId.VIOLIN)


if __name__ == '__main__':
    unittest.main()
