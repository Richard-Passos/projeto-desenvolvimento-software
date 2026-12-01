import unittest
from unittest.mock import Mock

from model.timeline import Timeline
from model.voice import VoiceTimeline

from .timeline import MusicTimeline


# IA Code
class TestMusicTimeline(unittest.TestCase):
    def setUp(self) -> None:
        self._bpms = Mock(spec=Timeline)
        self._voices = [Mock(spec=VoiceTimeline), Mock(spec=VoiceTimeline)]
        self._timeline = MusicTimeline(self._bpms, self._voices)

    def test_returns_the_given_bpms_and_voices(self) -> None:
        self.assertIs(self._timeline.bpms(), self._bpms)
        self.assertIs(self._timeline.voices(), self._voices)


if __name__ == '__main__':
    unittest.main()
