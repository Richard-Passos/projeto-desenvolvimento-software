import unittest

from .root import Instrument, InstrumentId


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


if __name__ == '__main__':
    unittest.main()
