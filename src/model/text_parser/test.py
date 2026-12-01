import unittest
from unittest.mock import Mock

from model.command import Command

from .root import TextParser


# IA Code
class TestTextParser(unittest.TestCase):
    def setUp(self) -> None:
        self._control = Mock()
        self._commander = Mock()
        self._commander.commands.return_value = []
        self._parser = TextParser(self._control, self._commander)

    def test_empty_text_does_not_add_voices(self) -> None:
        self._parser.parse('')
        self._control.add_voice.assert_not_called()

    def test_each_line_adds_a_voice(self) -> None:
        self._parser.parse('C D\nE')
        self.assertEqual(self._control.add_voice.call_count, 2)

    def test_blank_line_adds_an_empty_voice(self) -> None:
        self._parser.parse('C\n\nD')
        self.assertEqual(self._control.add_voice.call_count, 3)

    def test_trailing_newline_does_not_add_an_extra_voice(self) -> None:
        self._parser.parse('C\n')
        self._control.add_voice.assert_called_once()

    def test_executes_each_command_returned_by_commander(self) -> None:
        commands = [Mock(spec=Command), Mock(spec=Command)]
        self._commander.commands.return_value = commands

        self._parser.parse('C D')

        for command in commands:
            command.execute.assert_called_once()


if __name__ == '__main__':
    unittest.main()
