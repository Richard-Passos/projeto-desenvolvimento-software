import unittest
from unittest.mock import Mock

from model.timeline import Timeline

from .timeline import VoiceTimeline


# IA Code
class TestVoiceTimeline(unittest.TestCase):
    def setUp(self) -> None:
        self._notes = Mock(spec=Timeline)
        self._instruments = Mock(spec=Timeline)
        self._timeline = VoiceTimeline(self._notes, self._instruments)

    def test_notes_returns_the_given_notes_timeline(self) -> None:
        self.assertIs(self._timeline.notes(), self._notes)

    def test_instruments_returns_the_given_instruments_timeline(self) -> None:
        self.assertIs(self._timeline.instruments(), self._instruments)


if __name__ == '__main__':
    unittest.main()
