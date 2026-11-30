from model.instrument import Instrument

from .collection import InstrumentCollection

_INSTRUMENT_NAMES = (
    # 0–7
    'Piano de cauda acústico',
    'Piano acústico brilhante',
    'Piano de cauda elétrico',
    'Piano honky-tonk',
    'Piano elétrico 1',
    'Piano elétrico 2',
    'Cravo',
    'Clavinete',
    # 8–15
    'Celesta',
    'Glockenspiel',
    'Caixa de música',
    'Vibrafone',
    'Marimba',
    'Xilofone',
    'Sinos tubulares',
    'Dulcimer',
    # 16–23
    'Órgão de barras',
    'Órgão percussivo',
    'Órgão de rock',
    'Órgão de igreja',
    'Harmônio',
    'Acordeão',
    'Gaita de boca',
    'Bandoneón',
    # 24–31
    'Violão de nylon',
    'Violão de aço',
    'Guitarra de jazz',
    'Guitarra limpa',
    'Guitarra abafada',
    'Guitarra com overdrive',
    'Guitarra com distorção',
    'Harmônicos de guitarra',
    # 32–39
    'Baixo acústico',
    'Baixo elétrico com dedos',
    'Baixo elétrico com palheta',
    'Baixo sem trastes',
    'Baixo slap 1',
    'Baixo slap 2',
    'Baixo sintetizado 1',
    'Baixo sintetizado 2',
    # 40–47
    'Violino',
    'Viola de arco',
    'Violoncelo',
    'Contrabaixo de arco',
    'Cordas em tremolo',
    'Cordas em pizzicato',
    'Harpa orquestral',
    'Tímpanos',
    # 48–55
    'Conjunto de cordas 1',
    'Conjunto de cordas 2',
    'Cordas sintetizadas 1',
    'Cordas sintetizadas 2',
    'Coro em “ah”',
    'Voz em “oh”',
    'Voz sintetizada',
    'Ataque orquestral',
    # 56–63
    'Trompete',
    'Trombone',
    'Tuba',
    'Trompete com surdina',
    'Trompa',
    'Conjunto de metais',
    'Metais sintetizados 1',
    'Metais sintetizados 2',
    # 64–71
    'Saxofone soprano',
    'Saxofone alto',
    'Saxofone tenor',
    'Saxofone barítono',
    'Oboé',
    'Corne inglês',
    'Fagote',
    'Clarinete',
    # 72–79
    'Flautim',
    'Flauta transversal',
    'Flauta doce',
    'Flauta de Pã',
    'Sopro em garrafa',
    'Shakuhachi',
    'Assobio',
    'Ocarina',
    # 80–87
    'Lead de onda quadrada',
    'Lead de onda dente de serra',
    'Lead de órgão de vapor',
    'Lead de chiffer',
    'Lead de charango',
    'Lead de voz',
    'Lead de quintas',
    'Lead com baixo',
    # 88–95
    'Pad new age',
    'Pad quente',
    'Pad polissintético',
    'Pad de coro',
    'Pad de cordas com arco',
    'Pad metálico',
    'Pad de halo',
    'Pad de varredura',
    # 96–103
    'Efeito de chuva',
    'Efeito de trilha sonora',
    'Efeito de cristal',
    'Efeito de atmosfera',
    'Efeito de brilho',
    'Efeito de duendes',
    'Efeito de ecos',
    'Efeito de ficção científica',
    # 104–111
    'Sitar',
    'Banjo',
    'Shamisen',
    'Koto',
    'Kalimba',
    'Gaita de foles',
    'Rabeca',
    'Shanai',
    # 112–119
    'Sino metálico',
    'Agogô',
    'Tambores de aço',
    'Bloco de madeira',
    'Tambor taiko',
    'Tom melódico',
    'Tambor sintetizado',
    'Prato invertido',
    # 120–127
    'Ruído de trastes',
    'Ruído de respiração',
    'Ondas do mar',
    'Canto de pássaros',
    'Telefone tocando',
    'Helicóptero',
    'Aplausos',
    'Disparo',
)


def default_instruments() -> InstrumentCollection:
    """Returns all 128 General MIDI instruments indexed by program number."""

    instruments = InstrumentCollection()
    for id, name in enumerate(_INSTRUMENT_NAMES):
        instruments.add(name, Instrument(id))

    return instruments
