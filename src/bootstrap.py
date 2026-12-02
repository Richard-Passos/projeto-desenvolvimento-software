"""Application composition root wiring the Pygame View to the MVC controllers."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from controller.exporter import ExporterController
from controller.global_controls import GlobalControlsController
from controller.importer import ImporterController
from controller.music_generator import MusicGeneratorController
from controller.playback import PlaybackController
from controller.playback.root import Playback
from controller.validator import ValidatorController
from controller.validator.root import Errors
from controller.voices import VoicesController
from model.bpm import Bpm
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
from model.copier import ShutilCopier
from model.instrument import Instrument, InstrumentId
from model.midi_file import MidiFile, MidiFileGenerator
from model.music import Music, MusicControl, MusicTimeline
from model.octave import Octave
from model.path import MidiPath, Path as AppPath, TextPath
from model.playback import MusicTimelineFluidSynthPlayback, Playback as MidiPlayback
from model.player import PygamePlayer
from model.rule import Rule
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
from model.text_file import TextFile, TextFileReader
from model.text_limiter import TextLimiter
from model.text_parser import TextParser
from model.text_validator import TextValidator
from model.voice import Voice, VoiceCollection
from model.volume import Volume
from view.pygame import (
    ClipboardPygame,
    ConfiguracaoAplicacao,
    JanelaPrincipalView,
    LoopPygame,
)
from view.root import EventData, IViewObserver

type Action = Callable[[], None]
type ExportCallback[T: AppPath] = Callable[[T, T], bool]


class Clipboard(Protocol):
    def copiar(self, texto: str) -> None: ...
    def colar(self) -> str: ...


def application_directory() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resolve_soundfont(explicit_path: str | Path | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit_path is not None:
        candidates.append(Path(explicit_path))
    env_path = os.environ.get('SOUNDFONT_PATH')
    if env_path:
        candidates.append(Path(env_path))
    candidates.append(
        application_directory() / 'GeneralUser-GS' / 'GeneralUser-GS.sf2'
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def default_music_rules(control: MusicControl) -> tuple[Rule, ...]:
    return (
        NoteAddRule(lambda note, duration: NoteAddCommand(control, note, duration)),
        RestRule(lambda duration: RestCommand(control, duration)),
        BpmIncreaseRule(BpmIncreaseCommand(control)),
        BpmDecreaseRule(BpmDecreaseCommand(control)),
        OctaveUpRule(OctaveUpCommand(control)),
        OctaveDownRule(OctaveDownCommand(control)),
        VolumeDoubleRule(VolumeDoubleCommand(control)),
        InstrumentAddRule(lambda inst_id: InstrumentAddCommand(control, inst_id)),
        InstrumentShiftRule(lambda amount: InstrumentShiftCommand(control, amount)),
        RedoRule(RedoCommand(control)),
    )


def default_voices() -> VoiceCollection:
    return VoiceCollection(
        [
            Voice(
                Volume(100),
                Octave(4),
                Instrument(InstrumentId.ACOUSTIC_GRAND_PIANO),
            )
            for _ in range(4)
        ]
    )


class PygameViewBridge(IViewObserver):
    """Bridges JanelaPrincipalView observer events to the 7 MVC controllers."""

    def __init__(
        self,
        janela: JanelaPrincipalView,
        *,
        data_directory: Path,
        working_midi_path: MidiPath,
        clipboard: Clipboard | None = None,
        use_fluidsynth: bool = False,
    ) -> None:
        self._janela = janela
        self._data_directory = data_directory
        self._working_midi_path = working_midi_path
        self._clipboard: Clipboard = clipboard or ClipboardPygame()
        self._use_fluidsynth = use_fluidsynth
        self._last_errors: Errors = ()

        self._on_bpm_decrease: Action | None = None
        self._on_bpm_increase: Action | None = None
        self._on_select_instrument: dict[int, Callable[[InstrumentId], None]] = {}
        self._on_octave_decrease: dict[int, Action] = {}
        self._on_octave_increase: dict[int, Action] = {}
        self._on_volume_decrease: dict[int, Action] = {}
        self._on_volume_increase: dict[int, Action] = {}
        self._on_validate: Callable[[str], bool] | None = None
        self._on_generate: Callable[[str], MidiFile | None] | None = None
        self._on_load: Callable[[MidiFile], None] | None = None
        self._on_play: Action | None = None
        self._on_pause: Action | None = None
        self._on_stop: Action | None = None
        self._on_import_text: Callable[[TextPath], str] | None = None
        self._on_export_text: ExportCallback[TextPath] | None = None
        self._on_export_midi: ExportCallback[MidiPath] | None = None

        self._janela.definir_observer(self)

    # --- Feedback protocol ---
    def show_success(self, text: str) -> None:
        self._janela.definir_status(text)

    def show_error(self, text: str) -> None:
        self._janela.definir_status(text)

    # --- GlobalControlsController View protocol ---
    def on_bpm_decrease(self, action: Action) -> None:
        self._on_bpm_decrease = action

    def on_bpm_increase(self, action: Action) -> None:
        self._on_bpm_increase = action

    def show_bpm(self, bpm: int) -> None:
        self._janela.transporte.definir_bpm(bpm)

    # --- VoicesController View protocol ---
    def set_voice(self, voice: int, details: Voice) -> None:
        self._janela.vozes.voz(voice).sincronizar(
            volume=details.volume().value(),
            oitava=details.octave().value(),
            instrumento=details.instrument().id(),
        )
        if voice == self._janela.vozes.voz_ativa:
            self._janela.instrumentos.instrumento_selecionado = (
                details.instrument().id()
            )

    def on_select_instrument(
        self, voice: int, callback: Callable[[InstrumentId], None]
    ) -> None:
        self._on_select_instrument[voice] = callback

    def on_octave_decrease(self, voice: int, action: Action) -> None:
        self._on_octave_decrease[voice] = action

    def on_octave_increase(self, voice: int, action: Action) -> None:
        self._on_octave_increase[voice] = action

    def on_volume_decrease(self, voice: int, action: Action) -> None:
        self._on_volume_decrease[voice] = action

    def on_volume_increase(self, voice: int, action: Action) -> None:
        self._on_volume_increase[voice] = action

    # --- ValidatorController View protocol ---
    def highlight_errors(self, errors: Errors) -> None:
        self._last_errors = tuple(errors)

    def on_validate(self, callback: Callable[[str], bool]) -> None:
        self._on_validate = callback

    # --- MusicGeneratorController View protocol ---
    def on_generate(self, callback: Callable[[str], MidiFile | None]) -> None:
        self._on_generate = callback

    # --- PlaybackController View protocol ---
    def on_load(self, callback: Callable[[MidiFile], None]) -> None:
        self._on_load = callback

    def on_play(self, callback: Action) -> None:
        self._on_play = callback

    def on_pause(self, callback: Action) -> None:
        self._on_pause = callback

    def on_stop(self, callback: Action) -> None:
        self._on_stop = callback

    # --- ImporterController / ExporterController View protocols ---
    def on_import_text(self, callback: Callable[[TextPath], str]) -> None:
        self._on_import_text = callback

    def on_export_text(self, callback: ExportCallback[TextPath]) -> None:
        self._on_export_text = callback

    def on_export_midi(self, callback: ExportCallback[MidiPath]) -> None:
        self._on_export_midi = callback

    # --- IViewObserver event dispatch ---
    def notificar_evento(self, tipo_evento: str, dados: EventData) -> None:
        if tipo_evento == 'PLAY_PRESSIONADO':
            self._handle_play()
        elif tipo_evento == 'PAUSE_PRESSIONADO':
            if self._on_pause is not None:
                self._on_pause()
        elif tipo_evento == 'STOP_PRESSIONADO':
            if self._on_stop is not None:
                self._on_stop()
        elif tipo_evento == 'BPM_GLOBAL_ALTERADO':
            delta = int(dados.get('delta', 0))
            if delta > 0 and self._on_bpm_increase is not None:
                self._on_bpm_increase()
            elif delta < 0 and self._on_bpm_decrease is not None:
                self._on_bpm_decrease()
        elif tipo_evento in ('VOZ_PAINEL_CLICADA', 'VOZ_CLICADA'):
            voz = int(dados['voz'])
            self._janela.selecionar_voz(voz)
            self._janela.instrumentos.instrumento_selecionado = (
                self._janela.vozes.voz(voz).estado.instrumento
            )
        elif tipo_evento == 'INST_SELECIONADO':
            voz = self._janela.vozes.voz_ativa
            callback = self._on_select_instrument.get(voz)
            if callback is not None:
                callback(InstrumentId(int(dados['instrumento'])))
        elif tipo_evento == 'PARAMETRO_VOZ_ALTERADO':
            self._handle_voice_param(dados)
        elif tipo_evento == 'VOLUME_GLOBAL_ALTERADO':
            self._apply_all_voices('volume', int(dados.get('delta', 0)))
        elif tipo_evento == 'OITAVA_GLOBAL_ALTERADA':
            self._apply_all_voices('oitava', int(dados.get('delta', 0)))
        elif tipo_evento == 'ATALHO_TECLADO':
            self._janela.inserir_texto_cursor(str(dados['atalho']))
        elif tipo_evento == 'COPIAR_TEXTO':
            self._clipboard.copiar(self._janela.copiar_texto())
            self._janela.definir_status('Texto copiado.')
        elif tipo_evento == 'COLAR_TEXTO':
            self._janela.colar_texto(self._clipboard.colar())
        elif tipo_evento == 'LIMPAR_TEXTO':
            self._janela.limpar_texto()
            self._janela.definir_status('Editor limpo.')
        elif tipo_evento == 'CARREGAR_TXT':
            self._handle_load_txt(str(dados.get('nome_arquivo', '')))
        elif tipo_evento == 'SALVAR_TXT':
            self._handle_save_txt(str(dados.get('nome_arquivo', '')))
        elif tipo_evento == 'EXPORTAR_MIDI':
            self._handle_export_midi(str(dados.get('nome_arquivo', '')))

    def _handle_play(self) -> None:
        text = self._janela.texto()
        if not text.strip():
            self._janela.definir_status('Digite notas no editor antes de reproduzir.')
            return

        if self._on_validate is not None and not self._on_validate(text):
            self._janela.definir_status(
                'Texto inválido: confira os comandos e o limite de linhas.'
            )
            return

        if self._on_generate is None:
            return

        self._data_directory.mkdir(parents=True, exist_ok=True)
        midi_file = self._on_generate(text)
        if midi_file is None:
            return

        if not self._use_fluidsynth and self._on_load is not None:
            self._on_load(midi_file)

        if self._on_play is not None:
            self._on_play()

    def _handle_voice_param(self, dados: EventData) -> None:
        voz = int(dados['voz'])
        parametro = str(dados['parametro'])
        delta = int(dados.get('delta', 0))
        if parametro == 'oitava':
            self._step_action(
                self._on_octave_increase.get(voz)
                if delta > 0
                else self._on_octave_decrease.get(voz),
                abs(delta),
            )
        elif parametro == 'volume':
            self._step_action(
                self._on_volume_increase.get(voz)
                if delta > 0
                else self._on_volume_decrease.get(voz),
                abs(delta),
            )

    def _apply_all_voices(self, parametro: str, delta: int) -> None:
        for voz in range(4):
            self._handle_voice_param(
                {'voz': voz, 'parametro': parametro, 'delta': delta}
            )

    @staticmethod
    def _step_action(action: Action | None, steps: int) -> None:
        if action is None:
            return
        for _ in range(steps):
            action()

    def _resolve_file_name(self, name: str, default_stem: str, ext: str) -> Path:
        raw = name.strip() or f'{default_stem}{ext}'
        path = Path(raw)
        if path.suffix.lower() != ext:
            path = path.with_suffix(ext)
        if not path.is_absolute():
            path = self._data_directory / path
        return path

    def _handle_load_txt(self, nome: str) -> None:
        if self._on_import_text is None:
            return
        target = self._resolve_file_name(nome, 'composicao', '.txt')
        content = self._on_import_text(TextPath(str(target)))
        if content:
            self._janela.definir_texto(content)
            self._janela.definir_nome_arquivo(target.name)
            self._janela.definir_status(f'Arquivo carregado: {target.name}')

    def _handle_save_txt(self, nome: str) -> None:
        self._data_directory.mkdir(parents=True, exist_ok=True)
        target = self._resolve_file_name(nome, 'composicao', '.txt')
        text_file = TextFile(TextPath(str(target)))
        if text_file.write(self._janela.texto()):
            self._janela.definir_nome_arquivo(target.name)
            self._janela.definir_status(f'Arquivo salvo: {target.name}')
        else:
            self._janela.definir_status(f'Não foi possível salvar "{target.name}".')

    def _handle_export_midi(self, nome: str) -> None:
        if self._on_generate is None or self._on_export_midi is None:
            return
        text = self._janela.texto()
        if not text.strip():
            self._janela.definir_status('Digite notas antes de exportar MIDI.')
            return
        self._data_directory.mkdir(parents=True, exist_ok=True)
        midi_file = self._on_generate(text)
        if midi_file is None:
            return
        target = self._resolve_file_name(nome, 'composicao', '.mid')
        if target.resolve() == Path(self._working_midi_path.full()).resolve():
            self._janela.definir_status(f'Arquivo "{target.name}" exportado com sucesso!')
            return
        self._on_export_midi(self._working_midi_path, MidiPath(str(target)))


@dataclass(frozen=True)
class WiredApplication:
    janela: JanelaPrincipalView
    bridge: PygameViewBridge
    global_controls: GlobalControlsController
    voices: VoicesController
    validator: ValidatorController
    music_generator: MusicGeneratorController
    playback: PlaybackController
    importer: ImporterController
    exporter: ExporterController

    def close(self) -> None:
        self.playback.close()


def create_application(
    *,
    data_directory: Path | None = None,
    soundfont_path: str | Path | None = None,
    native_library_directory: str | Path | None = None,
    clipboard: Clipboard | None = None,
    midi_playback_creator: Callable[[MidiFile], Playback] | None = None,
    music_playback_creator: Callable[[MusicTimeline], Playback] | None = None,
) -> WiredApplication:
    data_dir = data_directory or (application_directory() / 'dados')
    working_midi = MidiPath(str(data_dir / 'atual.mid'))

    resolved_sf2 = (
        None
        if music_playback_creator is not None
        else resolve_soundfont(soundfont_path)
    )
    if music_playback_creator is None and resolved_sf2 is not None:
        sf2 = resolved_sf2

        def _create_fluidsynth(timeline: MusicTimeline) -> Playback:
            return MusicTimelineFluidSynthPlayback(
                timeline,
                sf2,
                native_library_directory=native_library_directory,
            )

        music_playback_creator = _create_fluidsynth

    if midi_playback_creator is None:

        def _create_pygame_midi(midi_file: MidiFile) -> Playback:
            import pygame

            if not pygame.mixer.get_init():
                pygame.mixer.init()
            return MidiPlayback(midi_file, PygamePlayer(pygame.mixer.music))

        midi_playback_creator = _create_pygame_midi

    voices_collection = default_voices()
    music = Music(Bpm(Bpm.DEFAULT), voices_collection)
    music_control = MusicControl(music)
    rules: Sequence[Rule] = default_music_rules(music_control)
    parser = TextParser(music_control, TextCommander(rules))
    validator_model = TextValidator(rules)
    limiter = TextLimiter()

    janela = JanelaPrincipalView()
    use_fluidsynth = music_playback_creator is not None
    bridge = PygameViewBridge(
        janela,
        data_directory=data_dir,
        working_midi_path=working_midi,
        clipboard=clipboard,
        use_fluidsynth=use_fluidsynth,
    )

    playback = PlaybackController(
        bridge,
        bridge,
        midi_playback_creator,
        music_creator=music_playback_creator,
    )
    music_generator = MusicGeneratorController(
        bridge,
        bridge,
        working_midi,
        parser,
        MidiFileGenerator(),
        on_timeline_generated=playback.load_music if use_fluidsynth else None,
    )
    global_controls = GlobalControlsController(bridge, music_control)
    voices = VoicesController(bridge, voices_collection)
    validator = ValidatorController(bridge, validator_model, limiter)
    importer = ImporterController(bridge, bridge, TextFileReader())
    exporter = ExporterController(bridge, bridge, ShutilCopier())

    return WiredApplication(
        janela=janela,
        bridge=bridge,
        global_controls=global_controls,
        voices=voices,
        validator=validator,
        music_generator=music_generator,
        playback=playback,
        importer=importer,
        exporter=exporter,
    )


def main(configuracao: ConfiguracaoAplicacao | None = None) -> None:
    app = create_application()
    loop = LoopPygame(
        app.janela,
        configuracao=configuracao,
        on_close=app.close,
    )
    loop.executar()


if __name__ == '__main__':
    main()
