import re
import unittest
from unittest.mock import Mock

from model.command import Command
from utils.type import Match

from .root import NoMatchError, TextCommander


# IA Code
class FakeRule:
    def __init__(self, pattern: str) -> None:
        self._pattern = pattern
        self.command = Mock(return_value=Mock(spec=Command))

    def match(self, text: str) -> Match | None:
        return re.match(self._pattern, text)


class TestTextCommander(unittest.TestCase):
    def test_empty_text_produces_no_commands(self) -> None:
        commander = TextCommander([])

        self.assertEqual(commander.commands(''), [])

    def test_consumes_tokens_in_order(self) -> None:
        first = FakeRule('[A-G]')
        second = FakeRule(r'[+-]\d+')
        commander = TextCommander([FakeRule(''), first, second])

        commands = list(commander.commands('C+12D-3'))

        self.assertEqual(len(commands), 4)
        self.assertEqual(first.command.call_count, 2)
        self.assertEqual(second.command.call_count, 2)

    def test_first_matching_rule_wins(self) -> None:
        first = FakeRule('A')
        second = FakeRule('AB')
        third = FakeRule('B')
        commander = TextCommander([first, second, third])

        commander.commands('AB')

        first.command.assert_called_once()
        second.command.assert_not_called()
        third.command.assert_called_once()

    def test_unrecognized_character_raises(self) -> None:
        commander = TextCommander([FakeRule('A')])

        with self.assertRaises(NoMatchError):
            commander.commands('A?')


if __name__ == '__main__':
    unittest.main()
