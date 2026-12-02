import unittest
from unittest.mock import Mock

from model.instrument import Instrument, InstrumentId
from model.octave import Octave
from model.volume import Volume

from .collection import VoiceCollection
from .root import Voice


# IA Code
class TestVoiceCollection(unittest.TestCase):
    def setUp(self) -> None:
        self._volume = Mock(spec=Volume)
        self._octave = Mock(spec=Octave)
        self._instrument = Mock(spec=Instrument)
        self._voice = Voice(self._volume, self._octave, self._instrument)
        self._other = Mock(spec=Voice)
        self._collection = VoiceCollection([self._other, self._voice])

    def test_returns_voices_in_the_given_order(self) -> None:
        expected = [self._other, self._voice]

        self.assertEqual(list(self._collection.voices()), expected)
        self.assertEqual(list(self._collection), expected)
        self.assertEqual(len(self._collection), 2)
        self.assertIs(self._collection[1], self._voice)

    def test_set_instrument_replaces_the_selected_voices_instrument(self) -> None:
        self._collection.set_instrument(1, InstrumentId.AGOGO)

        self.assertEqual(self._collection[1].instrument().id(), InstrumentId.AGOGO)
        self.assertIs(self._voice.instrument(), self._instrument)
        self.assertIs(self._collection[0], self._other)

    def test_increase_volume_stores_the_increased_volume(self) -> None:
        increased = Mock(spec=Volume)
        self._volume.increase.return_value = increased
        self._collection.increase_volume(1)
        self.assertIs(self._collection[1].volume(), increased)

    def test_decrease_volume_stores_the_decreased_volume(self) -> None:
        decreased = Mock(spec=Volume)
        self._volume.decrease.return_value = decreased
        self._collection.decrease_volume(1)
        self.assertIs(self._collection[1].volume(), decreased)

    def test_up_octave_stores_the_higher_octave(self) -> None:
        higher = Mock(spec=Octave)
        self._octave.up.return_value = higher
        self._collection.up_octave(1)
        self.assertIs(self._collection[1].octave(), higher)

    def test_down_octave_stores_the_lower_octave(self) -> None:
        lower = Mock(spec=Octave)
        self._octave.down.return_value = lower
        self._collection.down_octave(1)
        self.assertIs(self._collection[1].octave(), lower)


if __name__ == '__main__':
    unittest.main()
