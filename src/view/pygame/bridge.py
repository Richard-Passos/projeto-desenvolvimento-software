from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from controller.validator.root import Errors
from model.instrument import InstrumentId
from model.midi_file import MidiFile
from model.music import MusicTimeline
from model.path import MidiPath, Path as AppPath, TextPath
from model.session import SessionStore
from model.text_file import TextFile
from model.text_limiter import TextLimiter
from model.voice import Voice
from view.root import EventData, IViewObserver

from .clipboard import ClipboardPygame
from .editor import PainelTextoView
from .janela import JanelaPrincipalView
from .voice_roll import RollBpmTimeline, RollNote

type Action = Callable[[], None]
type ExportCallback[T: AppPath] = Callable[[T, T], bool]


class Clipboard(Protocol):
    """Clipboard abstraction for copying and pasting editor text."""

    def copiar(self, texto: str) -> None: ...
    def colar(self) -> str: ...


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
        fallback_read_directory: Path | None = None,
        clipboard: Clipboard | None = None,
        use_fluidsynth: bool = False,
        session: SessionStore | None = None,
        preview_parser: Callable[[str], MusicTimeline | None] | None = None,
        audio_status: str = '',
    ) -> None:
        self._janela = janela
        self._data_directory = data_directory
        self._working_midi_path = working_midi_path
        self._working_text_path = working_text_path or TextPath(
            str(data_directory / 'atual.txt')
        )
        self._fallback_read_directory = fallback_read_directory
        self._clipboard: Clipboard = clipboard or ClipboardPygame()
        self._use_fluidsynth = use_fluidsynth
        self._session = session
        self._preview_parser = preview_parser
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
            'PAUSE_PRESSIONADO': lambda _: self._handle_pause(),
            'STOP_PRESSIONADO': lambda _: self._handle_stop(),
            'BPM_GLOBAL_ALTERADO': self._handle_bpm,
            'VOZ_PAINEL_CLICADA': self._handle_select_voice,
            'VOZ_CLICADA': self._handle_select_voice,
            'INST_SELECIONADO': self._handle_select_instrument,
            'PARAMETRO_VOZ_ALTERADO': self._handle_voice_param,
            'VOLUME_GLOBAL_ALTERADO': lambda d: self._apply_all('volume', int(d.get('delta', 0))),
            'OITAVA_GLOBAL_ALTERADA': lambda d: self._apply_all('oitava', int(d.get('delta', 0))),
            'ATALHO_TECLADO': lambda d: self._janela.inserir_texto_cursor(str(d['atalho'])),
            'TEXTO_ALTERADO': lambda _: self.refresh_piano_roll(),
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
    def show_success(self, text: str) -> None:
        self._janela.definir_status(text)

    def show_error(self, text: str) -> None:
        self._error_occurred = True
        self._janela.definir_status(text)

    def on_bpm_decrease(self, action: Action) -> None:
        self._on_bpm_decrease = action

    def on_bpm_increase(self, action: Action) -> None:
        self._on_bpm_increase = action

    def show_bpm(self, bpm: int) -> None:
        self._janela.transporte.definir_bpm(bpm)
        self.refresh_piano_roll()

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

    def highlight_errors(self, errors: Errors) -> None:
        self._last_errors = tuple(errors)
        self._janela.editor.definir_erros(self._last_errors)

    def on_validate(self, callback: Callable[[str], bool]) -> None:
        self._on_validate = callback

    def on_generate(self, callback: Callable[[str], MidiFile | None]) -> None:
        self._on_generate = callback

    def on_load(self, callback: Callable[[MidiFile], None]) -> None:
        self._on_load = callback

    def on_play(self, callback: Action) -> None:
        self._on_play = callback

    def on_pause(self, callback: Action) -> None:
        self._on_pause = callback

    def on_stop(self, callback: Action) -> None:
        self._on_stop = callback

    def on_import_text(self, callback: Callable[[TextPath], str]) -> None:
        self._on_import_text = callback

    def on_export_text(self, callback: ExportCallback[TextPath]) -> None:
        self._on_export_text = callback

    def on_export_midi(self, callback: ExportCallback[MidiPath]) -> None:
        self._on_export_midi = callback

    def set_voice(self, voice: int, details: Voice) -> None:
        self._janela.sincronizar_voz(
            voice,
            volume=details.volume().value(),
            oitava=details.octave().value(),
            instrumento=details.instrument().id(),
        )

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
        return self._janela.painel_texto_por_alvo(dados.get('alvo'))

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
        self._janela.instrumentos.instrumento_selecionado = (
            self._janela.instrumento_da_voz(voz)
        )

    def _handle_select_instrument(self, dados: EventData) -> None:
        if cb := self._on_select_instrument.get(self._janela.vozes.voz_ativa):
            cb(InstrumentId(int(dados['instrumento'])))

    def _handle_voice_param(self, dados: EventData) -> None:
        voz = int(dados['voz'])
        param = str(dados['parametro'])
        delta = int(dados.get('delta', 0))
        actions = {
            'oitava': (self._on_octave_decrease, self._on_octave_increase),
            'volume': (self._on_volume_decrease, self._on_volume_increase),
        }.get(param)
        if actions is not None and delta != 0:
            self._call(actions[delta > 0].get(voz), abs(delta))
            self.refresh_piano_roll()

    def _apply_all(self, parametro: str, delta: int) -> None:
        for voz in range(4):
            self._handle_voice_param(
                {'voz': voz, 'parametro': parametro, 'delta': delta}
            )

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

    def _timeline_to_roll(
        self, timeline: MusicTimeline
    ) -> tuple[tuple[RollNote, ...], RollBpmTimeline]:
        notes: list[RollNote] = []
        for voice_index, voice in enumerate(timeline.voices()[:4]):
            for start, note in voice.notes():
                notes.append(
                    RollNote(
                        voice_index=voice_index,
                        midi_pitch=max(0, min(127, note.midi_pitch())),
                        start_beat=float(start),
                        duration_beats=note.beats(),
                    )
                )
        bpm_tl = RollBpmTimeline.from_points(
            ((float(beat), bpm.value()) for beat, bpm in timeline.bpms()),
            default_bpm=self._janela.transporte.bpm,
        )
        return tuple(notes), bpm_tl

    def refresh_piano_roll(self) -> None:
        text = self._janela.texto()
        if not text.strip():
            self._janela.atualizar_piano_roll(
                (),
                RollBpmTimeline.from_points(
                    (), default_bpm=self._janela.transporte.bpm
                ),
            )
            return
        if self._preview_parser is None:
            return
        timeline = self._preview_parser(text)
        if timeline is not None:
            notes, bpm_tl = self._timeline_to_roll(timeline)
            self._janela.atualizar_piano_roll(notes, bpm_tl)

    def _handle_pause(self) -> None:
        self._call(self._on_pause)
        self._janela.piano_roll.pausar_reproducao()

    def _handle_stop(self) -> None:
        self._call(self._on_stop)
        self._janela.piano_roll.parar_reproducao()
        self._janela.transporte.sincronizar_tempo(0.0, 0.0)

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
        self.refresh_piano_roll()
        if not self._use_fluidsynth and self._on_load is not None:
            self._on_load(midi_file)
        self._call(self._on_play)
        self._janela.piano_roll.iniciar_reproducao()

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
            if (
                for_read
                and not primary.is_file()
                and self._fallback_read_directory is not None
            ):
                alt = self._fallback_read_directory / candidate
                if alt.is_file():
                    return alt
            return primary
        return candidate

    def _ensure_parent_dirs(self, target: Path) -> bool:
        try:
            self._data_directory.mkdir(parents=True, exist_ok=True)
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            self._janela.definir_status(f'Não foi possível salvar "{target.name}".')
            return False
        return True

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
        if target is None or not self._ensure_parent_dirs(target):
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
        if target is None or not self._ensure_parent_dirs(target):
            return
        if self._on_generate(text) is None:
            return
        if self._same_path(target, Path(self._working_midi_path.full())):
            self._janela.definir_status(f'Arquivo "{target.name}" exportado com sucesso!')
            return
        if self._on_export_midi(self._working_midi_path, MidiPath(str(target))):
            if not self._janela.nome_arquivo().strip():
                self._janela.definir_nome_arquivo(target.stem)
