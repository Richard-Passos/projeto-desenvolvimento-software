import unittest
from unittest.mock import Mock

from model.command import Command
from model.instrument import InstrumentId
from model.note import NoteId

from .music import (
    BpmDecreaseRule,
    BpmIncreaseRule,
    InstrumentAddRule,
    InstrumentShiftRule,
    NoteAddRule,
    OctaveDownRule,
    OctaveUpRule,
    RedoRule,
    RestRule,
    VolumeDoubleRule,
)


# IA Code
class TestBasicRules(unittest.TestCase):
    def setUp(self) -> None:
        self._command = Mock(spec=Command)

    def test_matches_bpm_increase(self) -> None:
        rule = BpmIncreaseRule(self._command)
        self.assertIsNotNone(rule.match('>'))

    def test_matches_bpm_decrease(self) -> None:
        rule = BpmDecreaseRule(self._command)
        self.assertIsNotNone(rule.match('<'))

    def test_matches_octave_up(self) -> None:
        rule = OctaveUpRule(self._command)
        self.assertIsNotNone(rule.match('?'))

    def test_matches_octave_down(self) -> None:
        rule = OctaveDownRule(self._command)
        self.assertIsNotNone(rule.match('V'))

    def test_matches_volume_double(self) -> None:
        rule = VolumeDoubleRule(self._command)
        self.assertIsNotNone(rule.match(' '))

    def test_matches_redo(self) -> None:
        rule = RedoRule(self._command)
        self.assertIsNotNone(rule.match('.'))

    def test_returns_the_given_command(self) -> None:
        rule = BpmIncreaseRule(self._command)
        self.assertIs(rule.command(), self._command)


class TestCreatorRules(unittest.TestCase):
    def test_creates_a_rest_with_the_given_duration(self) -> None:
        creator = Mock()
        rule = RestRule(creator)
        rule.match('[12]')
        rule.command()
        creator.assert_called_once_with(12)

    def test_creates_an_instrument_shift_with_the_given_amount(self) -> None:
        creator = Mock()
        rule = InstrumentShiftRule(creator)
        rule.match('4')
        rule.command()
        creator.assert_called_once_with(4)

    def test_creates_an_instrument_with_the_matching_id(self) -> None:
        creator = Mock()
        rule = InstrumentAddRule(creator)
        rule.match('!')
        rule.command()
        creator.assert_called_once_with(InstrumentId.TANGO_ACCORDION)

    def test_creates_a_note_with_the_matching_id_and_duration(self) -> None:
        creator = Mock()
        rule = NoteAddRule(creator)
        rule.match('C#:4')
        rule.command()
        creator.assert_called_once_with(NoteId.C_SHARP, 4)


if __name__ == '__main__':
    unittest.main()
