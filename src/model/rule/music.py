from typing import ClassVar

from model.command import Command
from model.instrument import InstrumentId
from model.note import Note, NoteId

from .root import BasicRule, CreatorRule


class BpmIncreaseRule(BasicRule):
    def pattern(self) -> str:
        return r'>'


class BpmDecreaseRule(BasicRule):
    def pattern(self) -> str:
        return r'<'


class OctaveUpRule(BasicRule):
    def pattern(self) -> str:
        return r'[?.]'


class OctaveDownRule(BasicRule):
    def pattern(self) -> str:
        return r'V'


class VolumeDoubleRule(BasicRule):
    def pattern(self) -> str:
        return r' '


class RedoRule(BasicRule):
    def pattern(self) -> str:
        return r'.|\s'


class RestRule(CreatorRule[int]):
    def pattern(self) -> str:
        return r'\[(?P<DURATION>\d+)\]'

    def command(self) -> Command:
        match = self._internal_match()
        duration = int(match['DURATION'])
        return self._creator(duration)


class InstrumentShiftRule(CreatorRule[int]):
    def pattern(self) -> str:
        return r'(?P<AMOUNT>[2468])'

    def command(self) -> Command:
        match = self._internal_match()
        amount = int(match['AMOUNT'])
        return self._creator(amount)


class InstrumentAddRule(CreatorRule[InstrumentId]):
    MAP: ClassVar = {
        '!': InstrumentId.TANGO_ACCORDION,
        ',': InstrumentId.AGOGO,
        ';': InstrumentId.TUBULAR_BELLS,
        '1': InstrumentId.TUBULAR_BELLS,
        '3': InstrumentId.TUBULAR_BELLS,
        '5': InstrumentId.TUBULAR_BELLS,
        '7': InstrumentId.TUBULAR_BELLS,
        '9': InstrumentId.TUBULAR_BELLS,
    }

    def pattern(self) -> str:
        ids = r'|'.join(self.MAP)
        return rf'(?P<ID>{ids})'

    def command(self) -> Command:
        match = self._internal_match()
        id = self.MAP[match['ID']]
        return self._creator(id)


class NoteAddRule(CreatorRule[NoteId, int]):
    MAP: ClassVar = {
        r'Cb': NoteId.C_FLAT,
        r'C': NoteId.C,
        r'C#': NoteId.C_SHARP,
        r'Db': NoteId.D_FLAT,
        r'D': NoteId.D,
        r'D#': NoteId.D_SHARP,
        r'Eb': NoteId.E_FLAT,
        r'E': NoteId.E,
        r'E#': NoteId.E_SHARP,
        r'Fb': NoteId.F_FLAT,
        r'F': NoteId.F,
        r'F#': NoteId.F_SHARP,
        r'Gb': NoteId.G_FLAT,
        r'G': NoteId.G,
        r'G#': NoteId.G_SHARP,
        r'Ab': NoteId.A_FLAT,
        r'A': NoteId.A,
        r'A#': NoteId.A_SHARP,
        r'Bb': NoteId.B_FLAT,
        r'B': NoteId.B,
        r'B#': NoteId.B_SHARP,
    }

    def pattern(self) -> str:
        notes = r'|'.join(self.MAP)
        duration = rf'[{Note.MIN_DURATION}-{Note.MAX_DURATION}]'
        return rf'(?P<NOTE>{notes}):(?P<DURATION>{duration})'

    def command(self) -> Command:
        match = self._internal_match()
        note = self.MAP[match['NOTE']]
        duration = int(match['DURATION'])
        return self._creator(note, duration)
