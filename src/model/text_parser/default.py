from model.command.music import (
    BpmDecreaseCommand,
    BpmIncreaseCommand,
    InstrumentAddCommand,
    InstrumentShiftCommand,
    NoteAddCommand,
    OctaveDownCommand,
    OctaveUpCommand,
    RedoCommand,
    RestCommand,
    VolumeDoubleCommand,
)
from model.music import MusicControl
from model.note import Note
from model.rule.music import (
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
from model.text_commander import TextCommander
from model.text_validator import TextValidator

from .root import TextParser


def default_parser(control: MusicControl) -> tuple[TextParser, TextValidator]:
    rules = [
        BpmDecreaseRule(lambda _: BpmDecreaseCommand(control)),
        BpmIncreaseRule(lambda _: BpmIncreaseCommand(control)),
        InstrumentAddRule(lambda id, _: InstrumentAddCommand(control, id)),
        InstrumentShiftRule(lambda amount, _: InstrumentShiftCommand(control, amount)),
        NoteAddRule(
            lambda id, duration, _: NoteAddCommand(control, id, duration),
            rf'[{Note.MIN_DURATION}-{Note.MAX_DURATION}]',
        ),
        OctaveDownRule(lambda _: OctaveDownCommand(control)),
        OctaveUpRule(lambda _: OctaveUpCommand(control)),
        RedoRule(lambda _: RedoCommand(control)),
        RestRule(lambda duration, _: RestCommand(control, duration)),
        VolumeDoubleRule(lambda _: VolumeDoubleCommand(control)),
    ]
    command = TextCommander(rules)

    return (TextParser(control, command), TextValidator(rules))
