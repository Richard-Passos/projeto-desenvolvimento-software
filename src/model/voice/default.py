from model.instrument import Instrument
from model.octave import Octave
from model.volume import Volume

from .collection import VoiceCollection
from .root import Voice


def default_voices() -> VoiceCollection:
    return VoiceCollection(
        [
            Voice(Volume(100), Octave(7), Instrument(10)),
            Voice(Volume(80), Octave(6), Instrument(9)),
            Voice(Volume(60), Octave(5), Instrument(8)),
            Voice(Volume(40), Octave(4), Instrument(7)),
        ]
    )
