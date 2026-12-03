"""Application composition root wiring the Pygame View to the MVC controllers."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from controller.exporter import ExporterController
from controller.global_controls import GlobalControlsController
from controller.importer import ImporterController
from controller.music_generator import MusicGeneratorController
from controller.playback import PlaybackController
from controller.playback.root import Playback
from controller.validator import ValidatorController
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
from model.path import MidiPath, TextPath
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
from model.session import SessionStore
from model.text_commander import NoMatchError, TextCommander
from model.text_file import TextFileReader
from model.text_limiter import TextLimiter
from model.text_parser import TextParser
from model.text_validator import TextValidator
from model.voice import Voice, VoiceCollection
from model.voice.control import (
    NonPositiveDurationError as VoiceNonPositiveDurationError,
)
from model.volume import Volume
from view.pygame import (
    ConfiguracaoAplicacao,
    JanelaPrincipalView,
    LoopPygame,
)
from view.pygame.bridge import Clipboard, PygameViewBridge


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
    if explicit_path is not None:
        candidate = Path(explicit_path)
        return candidate if candidate.is_file() else None
    candidates: list[Path] = []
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

    @property
    def is_ready(self) -> bool:
        return self._player is not None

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
            Voice(Volume(100), Octave(4), Instrument(InstrumentId.ACOUSTIC_GRAND_PIANO)),
            Voice(Volume(80), Octave(3), Instrument(InstrumentId.AGOGO)),
            Voice(Volume(60), Octave(2), Instrument(InstrumentId.ACCORDION)),
            Voice(Volume(40), Octave(1), Instrument(InstrumentId.ALTO_SAX)),
        ]
    )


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
            playback = MidiPlayback(PygamePlayer(pygame.mixer.music))
            playback.load(midi_file)
            return playback

        midi_playback_creator = _create_pygame_midi

    voices_collection = default_voices()
    music_control = MusicControl(Music(Bpm(Bpm.DEFAULT), voices_collection))
    rules: Sequence[Rule] = default_music_rules(music_control)
    text_parser = TextParser(music_control, TextCommander(rules))

    def _preview_timeline(text: str) -> MusicTimeline | None:
        clipped = '\n'.join(text.splitlines()[: TextLimiter.ROWS])
        try:
            return text_parser.parse(clipped)
        except (NoMatchError, VoiceNonPositiveDurationError):
            music_control.clear()
            return None

    janela = JanelaPrincipalView()
    use_fluidsynth = music_playback_creator is not None
    bridge = PygameViewBridge(
        janela,
        data_directory=data_dir,
        working_midi_path=working_midi,
        working_text_path=working_text,
        fallback_read_directory=application_directory(),
        clipboard=clipboard,
        use_fluidsynth=use_fluidsynth,
        session=SessionStore(data_dir / 'session.txt'),
        preview_parser=_preview_timeline,
        audio_status=audio_status,
    )
    playback = PlaybackController(
        bridge, bridge, midi_playback_creator, music_creator=music_playback_creator
    )
    janela.definir_relogio_audio(
        lambda: (playback.is_playing(), playback.is_paused(), playback.position())
    )
    music_generator = MusicGeneratorController(
        bridge,
        bridge,
        working_midi,
        text_parser,
        MidiFileGenerator(),
        on_timeline_generated=playback.load_music if use_fluidsynth else None,
    )
    app = WiredApplication(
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
    bridge.refresh_piano_roll()
    return app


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
                        and app.audio_backend.is_ready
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
