import unittest

from .root import Instrument, InstrumentId


# IA Code
class TestInstrumentId(unittest.TestCase):
    def test_defines_one_instrument_for_each_program_id(self) -> None:
        program_ids = [member.value for member in InstrumentId.__members__.values()]
        self.assertCountEqual(program_ids, range(128))


class TestInstrument(unittest.TestCase):
    def test_id_returns_selected_instrument_id(self) -> None:
        instrument_id = InstrumentId.BRIGHT_ACOUSTIC_PIANO
        instrument = Instrument(instrument_id)
        self.assertIs(instrument.id(), instrument_id)


if __name__ == '__main__':
    unittest.main()
