"""Application composition root wiring the Pygame View to the MVC controllers."""

from __future__ import annotations

import json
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
from model.player import FluidSynthEventPlayer, PygamePlayer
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
from model.text_file import ReadFailedError, TextFile, TextFileReader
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
from view.pygame.editor import PainelTextoView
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


def resource_directory() -> Path:
    if getattr(sys, 'frozen', False):
        meipass = getattr(sys, '_MEIPASS', None)
        if isinstance(meipass, str):
            return Path(meipass)
    return application_directory()


def resolve_soundfont(explicit_path: str | Path | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit_path is not None:
        candidates.append(Path(explicit_path))
    if env_path := os.environ.get('SOUNDFONT_PATH'):
        candidates.append(Path(env_path))
    candidates.append(application_directory() / 'GeneralUser-GS' / 'GeneralUser-GS.sf2')
    candidates.append(resource_directory() / 'GeneralUser-GS' / 'GeneralUser-GS.sf2')
    return next((c for c in candidates if c.is_file()), None)


def resolve_fluidsynth_library_dir(
    explicit_dir: str | Path | None = None,
) -> Path | None:
    candidates: list[Path] = []
    if explicit_dir is not None:
        candidates.append(Path(explicit_dir))
    if env_dir := os.environ.get('FLUIDSYNTH_LIB_DIR'):
        candidates.append(Path(env_dir))
    candidates.append(
        application_directory() / 'fluidsynth-v2.6.2-win10-x64-cpp11' / 'bin'
    )
    candidates.append(
        resource_directory() / 'fluidsynth-v2.6.2-win10-x64-cpp11' / 'bin'
    )
    return next((c for c in candidates if c.is_dir()), None)


class _SharedFluidSynthBackend:
    """Reuses one FluidSynthEventPlayer across consecutive Play calls."""

    def __init__(
        self,
        soundfont_path: Path,
        native_library_directory: str | Path | None = None,
        driver: str | None = None,
    ) -> None:
        self._soundfont_path = soundfont_path
        self._native_library_directory = native_library_directory
        self._driver = driver
        self._player: FluidSynthEventPlayer | None = None

    def create_playback(self, timeline: MusicTimeline) -> Playback:
        if self._player is None:
            self._player = FluidSynthEventPlayer(
                self._soundfont_path,
                native_library_directory=self._native_library_directory,
                driver=self._driver,
            )
        else:
            self._player.stop()
        return MusicTimelineFluidSynthPlayback(
            timeline,
            self._soundfont_path,
            player=self._player,
            close_player_on_close=False,
        )

    def close(self) -> None:
        if self._player is not None:
            self._player.close()
            self._player = None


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
            Voice(Volume(100), Octave(4), Instrument(InstrumentId.ACOUSTIC_GRAND_PIANO))
            for _ in range(4)
        ]
    )


class SessionStore:
    """Persists the last document path and v2 editor-text JSON payload."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._file = TextFile(TextPath(str(path)))

    def exists(self) -> bool:
        return self._path.exists()

    def save(self, current_file: Path | None, text: str) -> bool:
        path_line = '' if current_file is None else str(current_file)
        if '\n' in path_line:
            return False
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        payload = json.dumps({'version': 2, 'text': text}, ensure_ascii=False)
        return self._file.write(f'{path_line}\n{payload}')

    def load(self) -> tuple[Path | None, str] | None:
        try:
            content = self._file.read()
        except ReadFailedError:
            return None
        path_line, sep, raw = content.partition('\n')
        if not sep:
            return None
        try:
            payload: object = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not (
            isinstance(payload, dict)
            and payload.get('version') == 2
            and isinstance(payload.get('text'), str)
        ):
            return None
        return (Path(path_line) if path_line else None, payload['text'])


class PygameViewBridge(IViewObserver):
    """Bridges JanelaPrincipalView observer events to the 7 MVC controllers."""

    _INVALID_FILENAME_CHARS = frozenset('<>:"|?*')
    _RESERVED_WINDOWS_NAMES = frozenset({
        'CON', 'PRN', 'AUX', 'NUL',
        *(f'COM{i}' for i in range(1, 10)),
        *(f'LPT{i}' for i in range(1, 10)),
    })

    def __init__(
        self,
        janela: JanelaPrincipalView,
        *,
        data_directory: Path,
        working_midi_path: MidiPath,
        working_text_path: TextPath | None = None,
        clipboard: Clipboard | None = None,
        use_fluidsynth: bool = False,
        session: SessionStore | None = None,
        audio_status: str = '',
    ) -> None:
        self._janela = janela
        self._data_directory = data_directory
        self._working_midi_path = working_midi_path
        self._working_text_path = working_text_path or TextPath(str(data_directory / 'atual.txt'))
        self._clipboard: Clipboard = clipboard or ClipboardPygame()
        self._use_fluidsynth = use_fluidsynth
        self._session = session
        self._current_file: Path | None = None
        self._last_errors: Errors = ()
        self._error_occurred = False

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

        self._handlers: dict[str, Callable[[EventData], None]] = {
            'PLAY_PRESSIONADO': lambda _: self._handle_play(),
            'PAUSE_PRESSIONADO': lambda _: self._call(self._on_pause),
            'STOP_PRESSIONADO': lambda _: self._call(self._on_stop),
            'BPM_GLOBAL_ALTERADO': self._handle_bpm,
            'VOZ_PAINEL_CLICADA': self._handle_select_voice,
            'VOZ_CLICADA': self._handle_select_voice,
            'INST_SELECIONADO': self._handle_select_instrument,
            'PARAMETRO_VOZ_ALTERADO': self._handle_voice_param,
            'VOLUME_GLOBAL_ALTERADO': lambda d: self._apply_all('volume', int(d.get('delta', 0))),
            'OITAVA_GLOBAL_ALTERADA': lambda d: self._apply_all('oitava', int(d.get('delta', 0))),
            'ATALHO_TECLADO': lambda d: self._janela.inserir_texto_cursor(str(d['atalho'])),
            'COPIAR_TEXTO': self._copy_text,
            'COLAR_TEXTO': self._paste_text,
            'LIMPAR_TEXTO': self._clear_text,
            'CARREGAR_TXT': lambda d: self._handle_load_txt(str(d.get('nome_arquivo', ''))),
            'SALVAR_TXT': lambda d: self._handle_save_txt(str(d.get('nome_arquivo', ''))),
            'EXPORTAR_MIDI': lambda d: self._handle_export_midi(str(d.get('nome_arquivo', ''))),
        }
        self._janela.definir_observer(self)
        self._restore_session()
        if not self._janela.status and audio_status:
            self._janela.definir_status(audio_status)

    # --- Feedback & Controller View Protocols ---
    def show_success(self, text: str) -> None: self._janela.definir_status(text)
    def show_error(self, text: str) -> None:
        self._error_occurred = True
        self._janela.definir_status(text)
    def on_bpm_decrease(self, action: Action) -> None: self._on_bpm_decrease = action
    def on_bpm_increase(self, action: Action) -> None: self._on_bpm_increase = action
    def show_bpm(self, bpm: int) -> None: self._janela.transporte.definir_bpm(bpm)
    def on_select_instrument(self, voice: int, callback: Callable[[InstrumentId], None]) -> None: self._on_select_instrument[voice] = callback
    def on_octave_decrease(self, voice: int, action: Action) -> None: self._on_octave_decrease[voice] = action
    def on_octave_increase(self, voice: int, action: Action) -> None: self._on_octave_increase[voice] = action
    def on_volume_decrease(self, voice: int, action: Action) -> None: self._on_volume_decrease[voice] = action
    def on_volume_increase(self, voice: int, action: Action) -> None: self._on_volume_increase[voice] = action
    def highlight_errors(self, errors: Errors) -> None:
        self._last_errors = tuple(errors)
        self._janela.editor.definir_erros(self._last_errors)
    def on_validate(self, callback: Callable[[str], bool]) -> None: self._on_validate = callback
    def on_generate(self, callback: Callable[[str], MidiFile | None]) -> None: self._on_generate = callback
    def on_load(self, callback: Callable[[MidiFile], None]) -> None: self._on_load = callback
    def on_play(self, callback: Action) -> None: self._on_play = callback
    def on_pause(self, callback: Action) -> None: self._on_pause = callback
    def on_stop(self, callback: Action) -> None: self._on_stop = callback
    def on_import_text(self, callback: Callable[[TextPath], str]) -> None: self._on_import_text = callback
    def on_export_text(self, callback: ExportCallback[TextPath]) -> None: self._on_export_text = callback
    def on_export_midi(self, callback: ExportCallback[MidiPath]) -> None: self._on_export_midi = callback

    def set_voice(self, voice: int, details: Voice) -> None:
        self._janela.vozes.voz(voice).sincronizar(
            volume=details.volume().value(),
            oitava=details.octave().value(),
            instrumento=details.instrument().id(),
        )
        if voice == self._janela.vozes.voz_ativa:
            self._janela.instrumentos.instrumento_selecionado = details.instrument().id()

    def notificar_evento(self, tipo_evento: str, dados: EventData) -> None:
        if handler := self._handlers.get(tipo_evento):
            handler(dados)

    @staticmethod
    def _call(action: Action | None, times: int = 1) -> None:
        if action is not None:
            for _ in range(times):
                action()

    def save_session(self) -> bool:
        if self._session is None:
            return True
        return self._session.save(self._current_file, self._janela.texto())

    def _restore_session(self) -> None:
        if self._session is None or not self._session.exists():
            return
        loaded = self._session.load()
        if loaded is None:
            self._janela.definir_status('A sessão salva está inválida.')
            return
        saved_path, text = loaded
        self._current_file = saved_path
        self._janela.definir_texto(text)
        if saved_path is not None:
            self._janela.definir_nome_arquivo(saved_path.name)

    def _target_panel(self, dados: EventData) -> PainelTextoView:
        if dados.get('alvo') == 'nome_arquivo':
            return self._janela.barra_superior.campo_nome
        return self._janela.editor

    def _copy_text(self, dados: EventData) -> None:
        self._clipboard.copiar(self._target_panel(dados).copiar_texto())
        self._janela.definir_status('Texto copiado.')

    def _paste_text(self, dados: EventData) -> None:
        if texto := self._clipboard.colar():
            self._target_panel(dados).colar_texto(texto)

    def _clear_text(self, dados: EventData) -> None:
        painel = self._target_panel(dados)
        painel.limpar_texto()
        if painel is self._janela.editor:
            self._janela.definir_status('Editor limpo.')

    def _handle_bpm(self, dados: EventData) -> None:
        delta = int(dados.get('delta', 0))
        if delta > 0:
            self._call(self._on_bpm_increase)
        elif delta < 0:
            self._call(self._on_bpm_decrease)

    def _handle_select_voice(self, dados: EventData) -> None:
        voz = int(dados['voz'])
        self._janela.selecionar_voz(voz)
        self._janela.instrumentos.instrumento_selecionado = self._janela.vozes.voz(voz).estado.instrumento

    def _handle_select_instrument(self, dados: EventData) -> None:
        if cb := self._on_select_instrument.get(self._janela.vozes.voz_ativa):
            cb(InstrumentId(int(dados['instrumento'])))

    def _handle_voice_param(self, dados: EventData) -> None:
        voz, param, delta = int(dados['voz']), str(dados['parametro']), int(dados.get('delta', 0))
        actions = {
            'oitava': (self._on_octave_decrease, self._on_octave_increase),
            'volume': (self._on_volume_decrease, self._on_volume_increase),
        }.get(param)
        if actions is not None and delta != 0:
            self._call(actions[delta > 0].get(voz), abs(delta))

    def _apply_all(self, parametro: str, delta: int) -> None:
        for voz in range(4):
            self._handle_voice_param({'voz': voz, 'parametro': parametro, 'delta': delta})

    def _validate_text(self, text: str) -> bool:
        if self._on_validate is None or self._on_validate(text):
            return True
        if self._last_errors:
            row, start, _ = self._last_errors[0]
            if row >= TextLimiter.ROWS:
                status = (
                    f'Limite excedido na linha {row + 1} '
                    f'(máximo de {TextLimiter.ROWS} vozes/linhas).'
                )
            else:
                status = f'Erro de validação na linha {row + 1}, coluna {start + 1}.'
        else:
            status = 'Texto inválido: confira os comandos e o limite de linhas.'
        self._janela.definir_status(status)
        return False

    def _handle_play(self) -> None:
        text = self._janela.texto()
        if not text.strip():
            self._janela.definir_status('Digite notas no editor antes de reproduzir.')
            return
        if not self._validate_text(text):
            return
        if self._on_generate is None:
            return
        self._data_directory.mkdir(parents=True, exist_ok=True)
        midi_file = self._on_generate(text)
        if midi_file is None:
            return
        if not self._use_fluidsynth and self._on_load is not None:
            self._on_load(midi_file)
        self._call(self._on_play)

    @staticmethod
    def _same_path(first: Path, second: Path) -> bool:
        try:
            return first.resolve() == second.resolve()
        except OSError:
            return False

    def _resolve_file(
        self,
        name: str,
        default_stem: str,
        ext: str,
        *,
        for_read: bool = False,
    ) -> Path | None:
        raw = name.strip() or f'{default_stem}{ext}'
        if any(ord(c) < 32 for c in raw):
            self._janela.definir_status('Nome de arquivo inválido.')
            return None
        candidate = Path(raw)
        rel_parts = candidate.parts[1:] if candidate.anchor else candidate.parts
        if (
            not rel_parts
            or candidate.name in ('', '.', '..')
            or any(c in self._INVALID_FILENAME_CHARS for part in rel_parts for c in part)
            or any(part.endswith((' ', '.')) for part in rel_parts)
        ):
            self._janela.definir_status('Nome de arquivo inválido.')
            return None
        if candidate.suffix.lower() in {'.txt', '.mid', '.midi'}:
            candidate = candidate.with_suffix(ext)
        else:
            candidate = Path(f'{raw}{ext}')
        stem = candidate.stem.strip(' .')
        if not stem or stem.upper() in self._RESERVED_WINDOWS_NAMES:
            self._janela.definir_status('Nome de arquivo inválido.')
            return None
        if not candidate.is_absolute():
            primary = self._data_directory / candidate
            if for_read and not primary.is_file():
                alt = application_directory() / candidate
                if alt.is_file():
                    return alt
            return primary
        return candidate

    def _handle_load_txt(self, nome: str) -> None:
        if self._on_import_text is None:
            return
        target = self._resolve_file(nome, 'composicao', '.txt', for_read=True)
        if target is None:
            return
        self._error_occurred = False
        content = self._on_import_text(TextPath(str(target)))
        if self._error_occurred:
            return
        self._current_file = target
        self._janela.definir_texto(content)
        self._janela.definir_nome_arquivo(target.name)
        self._janela.definir_status(f'Arquivo carregado: {target.name}')

    def _handle_save_txt(self, nome: str) -> None:
        target = self._resolve_file(nome, 'composicao', '.txt')
        if target is None:
            return
        try:
            self._data_directory.mkdir(parents=True, exist_ok=True)
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            self._janela.definir_status(f'Não foi possível salvar "{target.name}".')
            return
        if self._on_export_text is not None:
            if not TextFile(self._working_text_path).write(self._janela.texto()):
                self._janela.definir_status(f'Não foi possível salvar "{target.name}".')
                return
            if not self._same_path(target, Path(self._working_text_path.full())):
                if not self._on_export_text(self._working_text_path, TextPath(str(target))):
                    return
            else:
                self._janela.definir_status(f'Arquivo "{target}" exportado com sucesso!')
        else:
            if not TextFile(TextPath(str(target))).write(self._janela.texto()):
                self._janela.definir_status(f'Não foi possível salvar "{target.name}".')
                return
            self._janela.definir_status(f'Arquivo salvo: {target.name}')
        self._current_file = target
        self._janela.definir_nome_arquivo(target.name)

    def _handle_export_midi(self, nome: str) -> None:
        if self._on_generate is None or self._on_export_midi is None:
            return
        text = self._janela.texto()
        if not text.strip():
            self._janela.definir_status('Digite notas antes de exportar MIDI.')
            return
        if not self._validate_text(text):
            return
        target = self._resolve_file(nome, 'composicao', '.mid')
        if target is None:
            return
        try:
            self._data_directory.mkdir(parents=True, exist_ok=True)
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            self._janela.definir_status(f'Não foi possível salvar "{target.name}".')
            return
        if self._on_generate(text) is None:
            return
        if self._same_path(target, Path(self._working_midi_path.full())):
            self._janela.definir_status(f'Arquivo "{target.name}" exportado com sucesso!')
            return
        if self._on_export_midi(self._working_midi_path, MidiPath(str(target))):
            if not self._janela.barra_superior.nome_arquivo.strip():
                self._janela.definir_nome_arquivo(target.stem)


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
    audio_backend: _SharedFluidSynthBackend | None = None

    def save_session(self) -> bool:
        return self.bridge.save_session()

    def close(self) -> None:
        try:
            self.bridge.save_session()
        finally:
            try:
                self.playback.close()
            finally:
                if self.audio_backend is not None:
                    self.audio_backend.close()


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
    working_text = TextPath(str(data_dir / 'atual.txt'))

    audio_backend: _SharedFluidSynthBackend | None = None
    resolved_sf2 = None if music_playback_creator is not None else resolve_soundfont(soundfont_path)
    if music_playback_creator is None and resolved_sf2 is not None:
        lib_dir = resolve_fluidsynth_library_dir(native_library_directory)
        audio_backend = _SharedFluidSynthBackend(resolved_sf2, lib_dir)
        music_playback_creator = audio_backend.create_playback
        audio_status = f'Áudio: FluidSynth ({resolved_sf2.name})'
    elif music_playback_creator is not None:
        audio_status = 'Áudio: FluidSynth ativo.'
    else:
        audio_status = 'Áudio: MIDI/Pygame (defina SOUNDFONT_PATH para FluidSynth).'

    if midi_playback_creator is None:

        def _create_pygame_midi(midi_file: MidiFile) -> Playback:
            import pygame

            if not pygame.mixer.get_init():
                pygame.mixer.init()
            return MidiPlayback(midi_file, PygamePlayer(pygame.mixer.music))

        midi_playback_creator = _create_pygame_midi

    voices_collection = default_voices()
    music_control = MusicControl(Music(Bpm(Bpm.DEFAULT), voices_collection))
    rules: Sequence[Rule] = default_music_rules(music_control)
    janela = JanelaPrincipalView()
    use_fluidsynth = music_playback_creator is not None
    bridge = PygameViewBridge(
        janela,
        data_directory=data_dir,
        working_midi_path=working_midi,
        working_text_path=working_text,
        clipboard=clipboard,
        use_fluidsynth=use_fluidsynth,
        session=SessionStore(data_dir / 'session.txt'),
        audio_status=audio_status,
    )
    playback = PlaybackController(
        bridge, bridge, midi_playback_creator, music_creator=music_playback_creator
    )
    music_generator = MusicGeneratorController(
        bridge,
        bridge,
        working_midi,
        TextParser(music_control, TextCommander(rules)),
        MidiFileGenerator(),
        on_timeline_generated=playback.load_music if use_fluidsynth else None,
    )
    return WiredApplication(
        janela=janela,
        bridge=bridge,
        global_controls=GlobalControlsController(bridge, music_control),
        voices=VoicesController(bridge, voices_collection),
        validator=ValidatorController(bridge, TextValidator(rules), TextLimiter()),
        music_generator=music_generator,
        playback=playback,
        importer=ImporterController(bridge, bridge, TextFileReader()),
        exporter=ExporterController(bridge, bridge, ShutilCopier()),
        audio_backend=audio_backend,
    )


def _run_smoke_check(report_path: Path) -> None:
    import tempfile
    import pygame
    from view.pygame import RenderizadorPygame

    pygame.init()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_application(data_directory=Path(tmp))
            try:
                renderizador = RenderizadorPygame(app.janela)
                app.janela.definir_texto('C:3D:3E:3')
                renderizador.desenhar(pygame.Surface((1280, 720)))
                midi = app.music_generator.generate(app.janela.texto())
                report = {
                    'ok': midi is not None,
                    'frozen': bool(getattr(sys, 'frozen', False)),
                    'fluidsynth_ready': (
                        app.audio_backend is not None
                        and app.audio_backend._player is not None
                    ),
                }
            finally:
                app.close()
    finally:
        pygame.quit()
    report_path.write_text(
        json.dumps(report, ensure_ascii=False), encoding='utf-8'
    )


def main(configuracao: ConfiguracaoAplicacao | None = None) -> None:
    if smoke_report := os.environ.get('GERADOR_SMOKE_REPORT'):
        _run_smoke_check(Path(smoke_report))
        return
    app = create_application()
    LoopPygame(app.janela, configuracao=configuracao, on_close=app.close).executar()


if __name__ == '__main__':
    main()
