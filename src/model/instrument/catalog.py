from dataclasses import dataclass

from .collection import InstrumentCollection
from .root import Instrument, InstrumentOutOfRangeError


@dataclass(frozen=True)
class InstrumentDefinition:
    programa_midi: int
    nome: str
    categoria: str

    def __post_init__(self) -> None:
        if not Instrument.in_range(self.programa_midi):
            raise InstrumentOutOfRangeError(
                self.programa_midi, Instrument.MIN, Instrument.MAX
            )
        if not self.nome or not self.categoria:
            raise ValueError('Instrument names and categories cannot be empty.')


_INSTRUMENTOS = (
    ('Acoustic Grand Piano', 'Pianos'),
    ('Bright Acoustic Piano', 'Pianos'),
    ('Electric Grand Piano', 'Pianos'),
    ('Honky-tonk Piano', 'Pianos'),
    ('Electric Piano 1', 'Pianos'),
    ('Electric Piano 2', 'Pianos'),
    ('Harpsichord', 'Pianos'),
    ('Clavi', 'Pianos'),
    ('Celesta', 'Percussão cromática'),
    ('Glockenspiel', 'Percussão cromática'),
    ('Music Box', 'Percussão cromática'),
    ('Vibraphone', 'Percussão cromática'),
    ('Marimba', 'Percussão cromática'),
    ('Xylophone', 'Percussão cromática'),
    ('Tubular Bells', 'Percussão cromática'),
    ('Dulcimer', 'Percussão cromática'),
    ('Drawbar Organ', 'Órgãos'),
    ('Percussive Organ', 'Órgãos'),
    ('Rock Organ', 'Órgãos'),
    ('Church Organ', 'Órgãos'),
    ('Reed Organ', 'Órgãos'),
    ('Accordion', 'Órgãos'),
    ('Harmonica', 'Órgãos'),
    ('Tango Accordion', 'Órgãos'),
    ('Acoustic Guitar (nylon)', 'Guitarras'),
    ('Acoustic Guitar (steel)', 'Guitarras'),
    ('Electric Guitar (jazz)', 'Guitarras'),
    ('Electric Guitar (clean)', 'Guitarras'),
    ('Electric Guitar (muted)', 'Guitarras'),
    ('Overdriven Guitar', 'Guitarras'),
    ('Distortion Guitar', 'Guitarras'),
    ('Guitar harmonics', 'Guitarras'),
    ('Acoustic Bass', 'Baixos'),
    ('Electric Bass (finger)', 'Baixos'),
    ('Electric Bass (pick)', 'Baixos'),
    ('Fretless Bass', 'Baixos'),
    ('Slap Bass 1', 'Baixos'),
    ('Slap Bass 2', 'Baixos'),
    ('Synth Bass 1', 'Baixos'),
    ('Synth Bass 2', 'Baixos'),
    ('Violin', 'Cordas'),
    ('Viola', 'Cordas'),
    ('Cello', 'Cordas'),
    ('Contrabass', 'Cordas'),
    ('Tremolo Strings', 'Cordas'),
    ('Pizzicato Strings', 'Cordas'),
    ('Orchestral Harp', 'Cordas'),
    ('Timpani', 'Cordas'),
    ('String Ensemble 1', 'Conjuntos'),
    ('String Ensemble 2', 'Conjuntos'),
    ('SynthStrings 1', 'Conjuntos'),
    ('SynthStrings 2', 'Conjuntos'),
    ('Choir Aahs', 'Conjuntos'),
    ('Voice Oohs', 'Conjuntos'),
    ('Synth Voice', 'Conjuntos'),
    ('Orchestra Hit', 'Conjuntos'),
    ('Trumpet', 'Metais'),
    ('Trombone', 'Metais'),
    ('Tuba', 'Metais'),
    ('Muted Trumpet', 'Metais'),
    ('French Horn', 'Metais'),
    ('Brass Section', 'Metais'),
    ('SynthBrass 1', 'Metais'),
    ('SynthBrass 2', 'Metais'),
    ('Soprano Sax', 'Saxofones e palhetas'),
    ('Alto Sax', 'Saxofones e palhetas'),
    ('Tenor Sax', 'Saxofones e palhetas'),
    ('Baritone Sax', 'Saxofones e palhetas'),
    ('Oboe', 'Saxofones e palhetas'),
    ('English Horn', 'Saxofones e palhetas'),
    ('Bassoon', 'Saxofones e palhetas'),
    ('Clarinet', 'Saxofones e palhetas'),
    ('Piccolo', 'Sopros'),
    ('Flute', 'Sopros'),
    ('Recorder', 'Sopros'),
    ('Pan Flute', 'Sopros'),
    ('Blown Bottle', 'Sopros'),
    ('Shakuhachi', 'Sopros'),
    ('Whistle', 'Sopros'),
    ('Ocarina', 'Sopros'),
    ('Lead 1 (square)', 'Leads'),
    ('Lead 2 (sawtooth)', 'Leads'),
    ('Lead 3 (calliope)', 'Leads'),
    ('Lead 4 (chiff)', 'Leads'),
    ('Lead 5 (charang)', 'Leads'),
    ('Lead 6 (voice)', 'Leads'),
    ('Lead 7 (fifths)', 'Leads'),
    ('Lead 8 (bass + lead)', 'Leads'),
    ('Pad 1 (new age)', 'Pads'),
    ('Pad 2 (warm)', 'Pads'),
    ('Pad 3 (polysynth)', 'Pads'),
    ('Pad 4 (choir)', 'Pads'),
    ('Pad 5 (bowed)', 'Pads'),
    ('Pad 6 (metallic)', 'Pads'),
    ('Pad 7 (halo)', 'Pads'),
    ('Pad 8 (sweep)', 'Pads'),
    ('FX 1 (rain)', 'Efeitos'),
    ('FX 2 (soundtrack)', 'Efeitos'),
    ('FX 3 (crystal)', 'Efeitos'),
    ('FX 4 (atmosphere)', 'Efeitos'),
    ('FX 5 (brightness)', 'Efeitos'),
    ('FX 6 (goblins)', 'Efeitos'),
    ('FX 7 (echoes)', 'Efeitos'),
    ('FX 8 (sci-fi)', 'Efeitos'),
    ('Sitar', 'Étnicos'),
    ('Banjo', 'Étnicos'),
    ('Shamisen', 'Étnicos'),
    ('Koto', 'Étnicos'),
    ('Kalimba', 'Étnicos'),
    ('Bag pipe', 'Étnicos'),
    ('Fiddle', 'Étnicos'),
    ('Shanai', 'Étnicos'),
    ('Tinkle Bell', 'Percussão'),
    ('Agogo', 'Percussão'),
    ('Steel Drums', 'Percussão'),
    ('Woodblock', 'Percussão'),
    ('Taiko Drum', 'Percussão'),
    ('Melodic Tom', 'Percussão'),
    ('Synth Drum', 'Percussão'),
    ('Reverse Cymbal', 'Percussão'),
    ('Guitar Fret Noise', 'Efeitos sonoros'),
    ('Breath Noise', 'Efeitos sonoros'),
    ('Seashore', 'Efeitos sonoros'),
    ('Bird Tweet', 'Efeitos sonoros'),
    ('Telephone Ring', 'Efeitos sonoros'),
    ('Helicopter', 'Efeitos sonoros'),
    ('Applause', 'Efeitos sonoros'),
    ('Gunshot', 'Efeitos sonoros'),
)

INSTRUMENTOS_GM = tuple(
    InstrumentDefinition(programa_midi, nome, categoria)
    for programa_midi, (nome, categoria) in enumerate(_INSTRUMENTOS)
)


def default_instrument_collection() -> InstrumentCollection:
    collection = InstrumentCollection()
    for definition in INSTRUMENTOS_GM:
        collection.add(definition.nome, Instrument(definition.programa_midi))
    return collection
