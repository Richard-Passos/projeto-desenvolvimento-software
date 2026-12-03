import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from bootstrap import create_application, main
from controller.playback.root import Playback
from model.midi_file import MidiFile
from model.music import MusicTimeline
from model.playback import MusicTimelineEventAdapter, TipoEventoMusical
from view import RollPlaybackState


class _MemoryClipboard:
    def __init__(self) -> None:
        self.value = ''

    def copiar(self, texto: str) -> None:
        self.value = texto

    def colar(self) -> str:
        return self.value


class TestBootstrapIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._data_dir = Path(self._tmp.name)
        self._clipboard = _MemoryClipboard()
        self._played_timelines: list[MusicTimeline] = []
        self._played_midis: list[MidiFile] = []
        self._active_playback = Mock(spec=Playback)
        self._active_playback.playing.return_value = False
        self._active_playback.paused.return_value = False
        self._active_playback.position.return_value = 0.0
        self._active_playback.play.side_effect = self._set_playing
        self._active_playback.pause.side_effect = self._set_paused
        self._active_playback.stop.side_effect = self._set_stopped
        self._active_playback.close.side_effect = self._set_stopped

    def _set_playing(self) -> None:
        self._active_playback.playing.return_value = True
        self._active_playback.paused.return_value = False

    def _set_paused(self) -> None:
        self._active_playback.playing.return_value = False
        self._active_playback.paused.return_value = True

    def _set_stopped(self) -> None:
        self._active_playback.playing.return_value = False
        self._active_playback.paused.return_value = False
        self._active_playback.position.return_value = 0.0

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _music_creator(self, timeline: MusicTimeline) -> Playback:
        self._played_timelines.append(timeline)
        return self._active_playback

    def _midi_creator(self, midi_file: MidiFile) -> Playback:
        self._played_midis.append(midi_file)
        return self._active_playback

    def test_wires_ui_play_through_remote_parser_and_fluidsynth_playback(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_texto('C:2 D:2\nE:2')
        app.janela.transporte.alterar_bpm(10)
        app.janela.vozes.solicitar_selecao_voz(1)
        app.janela.instrumentos.selecionar(40)
        app.janela.vozes.voz(0).alterar('oitava', 1)

        app.janela.transporte.play()

        self.assertEqual(app.janela.transporte.bpm, 130)
        self.assertEqual(app.janela.vozes.voz(1).estado.instrumento, 40)
        self.assertEqual(app.janela.vozes.voz(0).estado.oitava, 5)
        self.assertEqual(len(self._played_timelines), 1)
        self._active_playback.play.assert_called_once()

        events = MusicTimelineEventAdapter().convert(self._played_timelines[0])
        notes = [
            e for e in events if e.tipo == TipoEventoMusical.TOCAR_NOTA.value
        ]
        self.assertEqual([n.nota_midi for n in notes], [72, 64, 74])
        instruments = [
            e for e in events if e.tipo == TipoEventoMusical.DEFINIR_INSTRUMENTO.value
        ]
        self.assertTrue(any(e.canal == 1 and e.id_midi == 40 for e in instruments))

        app.janela.transporte.pause()
        self._active_playback.pause.assert_called_once()
        app.janela.transporte.stop()
        self._active_playback.stop.assert_called_once()
        app.close()
        self._active_playback.close.assert_called_once()

    def test_falls_back_to_pygame_midi_playback_when_soundfont_is_absent(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            soundfont_path=self._data_dir / 'missing.sf2',
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
        )
        app.janela.definir_texto('C:2')

        app.janela.transporte.play()

        self.assertEqual(len(self._played_midis), 1)
        self.assertTrue(Path(self._played_midis[0].path().full()).is_file())
        self._active_playback.play.assert_called_once()

    def test_shortcuts_clipboard_and_text_file_roundtrip(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.teclado_virtual.pressionar('C')
        app.janela.teclado_virtual.pressionar(':2')
        self.assertEqual(app.janela.texto(), 'C:2')

        app.janela.editor.solicitar_copia()
        self.assertEqual(self._clipboard.value, 'C:2')
        app.janela.editor.solicitar_limpeza()
        self.assertEqual(app.janela.texto(), '')
        app.janela.editor.solicitar_colagem()
        self.assertEqual(app.janela.texto(), 'C:2')

        app.janela.definir_nome_arquivo('demo.txt')
        app.janela.barra_superior.salvar_txt()
        app.janela.limpar_texto()
        app.janela.barra_superior.carregar_txt('demo.txt')
        self.assertEqual(app.janela.texto(), 'C:2')

        app.janela.barra_superior.exportar_midi()
        self.assertTrue((self._data_dir / 'demo.mid').is_file())

    def test_repeated_play_after_bpm_change_keeps_global_bpm(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_texto('C:2 > D:2')
        app.janela.transporte.play()
        app.janela.transporte.alterar_bpm(10)
        self.assertEqual(app.janela.transporte.bpm, 130)

        app.janela.definir_texto('E:2')
        app.janela.transporte.play()
        bpms = dict(self._played_timelines[-1].bpms())
        self.assertEqual({k: v.value() for k, v in bpms.items()}, {0: 130})

    def test_saves_and_restores_session_across_launches(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_nome_arquivo('tema.txt')
        app.janela.definir_texto('C:3 D:3\nE:3')
        app.janela.barra_superior.salvar_txt()
        app.close()

        restored = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        self.assertEqual(restored.janela.texto(), 'C:3 D:3\nE:3')
        self.assertEqual(restored.janela.barra_superior.nome_arquivo, 'tema.txt')

    def test_corrupted_session_sets_status_without_raising(self) -> None:
        (self._data_dir / 'session.txt').write_text('not-valid-session', encoding='utf-8')

        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        self.assertEqual(app.janela.texto(), '')
        self.assertEqual(app.janela.status, 'A sessão salva está inválida.')

    def test_validation_error_blocks_play_and_export_and_clears_on_edit(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_texto('C:3\nD:3\nE:3\nF:3\nG:3')

        app.janela.transporte.play()
        self.assertEqual(len(self._played_timelines), 0)
        self.assertTrue(app.janela.editor.erros())
        self.assertIn('linha 5', app.janela.status)

        app.janela.barra_superior.exportar_midi()
        self.assertFalse((self._data_dir / 'composicao.mid').exists())

        app.janela.inserir_texto_cursor(' ')
        self.assertEqual(app.janela.editor.erros(), ())

    def test_empty_clipboard_paste_preserves_selected_text(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_texto('C:3 D:3')
        app.janela.editor.selecionar_tudo()
        self._clipboard.value = ''

        app.janela.editor.solicitar_colagem()

        self.assertEqual(app.janela.texto(), 'C:3 D:3')
        self.assertTrue(app.janela.editor.tem_selecao())

    def test_shared_fluidsynth_backend_reuses_one_player_until_app_closes(self) -> None:
        sf2 = self._data_dir / 'soundfont.sf2'
        sf2.touch()
        fake_player = Mock()
        with patch('bootstrap.FluidSynthEventPlayer', return_value=fake_player) as ctor:
            app = create_application(
                data_directory=self._data_dir,
                soundfont_path=sf2,
                clipboard=self._clipboard,
                midi_playback_creator=self._midi_creator,
            )
            self.assertIn('FluidSynth (soundfont.sf2)', app.janela.status)

            app.janela.definir_texto('C:3')
            app.janela.transporte.play()
            app.janela.definir_texto('D:3')
            app.janela.transporte.play()

            ctor.assert_called_once()
            self.assertEqual(fake_player.play.call_count, 2)
            fake_player.stop.assert_called()
            fake_player.close.assert_not_called()

            app.close()
            fake_player.close.assert_called_once()

    def test_startup_status_reports_fallback_without_overwriting_corrupted_session(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != 'SOUNDFONT_PATH'}
        with patch.dict(os.environ, env, clear=True):
            app = create_application(
                data_directory=self._data_dir,
                soundfont_path=self._data_dir / 'missing.sf2',
                clipboard=self._clipboard,
                midi_playback_creator=self._midi_creator,
            )
            self.assertIn('MIDI/Pygame', app.janela.status)

        (self._data_dir / 'session.txt').write_text('bad', encoding='utf-8')
        corrupted = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        self.assertEqual(corrupted.janela.status, 'A sessão salva está inválida.')

    def test_virtual_keyboard_rest_inserts_pause_without_doubling_volume(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        for token in ('C', ':3', '[1]', 'D', ':3'):
            app.janela.teclado_virtual.pressionar(token)

        self.assertEqual(app.janela.texto(), 'C:3[1]D:3')
        app.janela.transporte.play()

        events = [
            e
            for e in MusicTimelineEventAdapter().convert(self._played_timelines[-1])
            if e.tipo != TipoEventoMusical.DEFINIR_INSTRUMENTO.value
        ]
        self.assertEqual(
            [(e.tempo_em_segundos, e.tipo, e.nota_midi, e.volume) for e in events],
            [
                (0.0, TipoEventoMusical.TOCAR_NOTA.value, 60, 100),
                (0.5, TipoEventoMusical.PARAR_NOTA.value, 60, 100),
                (1.0, TipoEventoMusical.TOCAR_NOTA.value, 62, 100),
                (1.5, TipoEventoMusical.PARAR_NOTA.value, 62, 100),
            ],
        )

    def test_smoke_check_hook_writes_verification_report(self) -> None:
        report_path = self._data_dir / 'report.json'
        with patch.dict(
            os.environ,
            {'GERADOR_SMOKE_REPORT': str(report_path), 'SOUNDFONT_PATH': ''},
        ):
            main()

        self.assertTrue(report_path.is_file())
        report = json.loads(report_path.read_text(encoding='utf-8'))
        self.assertTrue(report['ok'])

    def test_top_bar_hitboxes_save_load_and_export_midi_end_to_end(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_texto('C:3 D:3 E:3')
        app.janela.barra_superior.campo_nome.inserir_texto_cursor('minha_peca')

        self.assertEqual(app.janela.processar_clique(1095, 115), 'salvar_txt')
        saved_txt = self._data_dir / 'minha_peca.txt'
        self.assertTrue(saved_txt.is_file())
        self.assertEqual(saved_txt.read_text(encoding='utf-8'), 'C:3 D:3 E:3')
        self.assertIn('exportado com sucesso', app.janela.status)
        self.assertEqual(app.janela.barra_superior.nome_arquivo, 'minha_peca.txt')

        app.janela.limpar_texto()
        self.assertEqual(app.janela.processar_clique(1050, 115), 'abrir_txt')
        self.assertEqual(app.janela.texto(), 'C:3 D:3 E:3')
        self.assertIn('Arquivo carregado', app.janela.status)

        self.assertEqual(app.janela.processar_clique(1140, 115), 'exportar_midi')
        self.assertTrue((self._data_dir / 'minha_peca.mid').is_file())
        self.assertIn('exportado com sucesso', app.janela.status)

        empty_txt = self._data_dir / 'vazio.txt'
        empty_txt.write_text('', encoding='utf-8')
        app.janela.definir_nome_arquivo('vazio')
        app.janela.processar_clique(1050, 115)
        self.assertEqual(app.janela.texto(), '')
        self.assertEqual(app.janela.barra_superior.nome_arquivo, 'vazio.txt')

        app.janela.definir_texto('C:3')
        app.janela.definir_nome_arquivo('nao_existe')
        app.janela.processar_clique(1050, 115)
        self.assertEqual(app.janela.texto(), 'C:3')
        self.assertIn('Não foi possível ler', app.janela.status)

    def test_filename_normalizes_uppercase_extensions_and_rejects_invalid_names(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_texto('C:2 G:2')
        app.janela.definir_nome_arquivo('TEMA.TXT')

        app.janela.barra_superior.salvar_txt()
        self.assertTrue((self._data_dir / 'TEMA.txt').is_file())
        app.janela.barra_superior.exportar_midi()
        self.assertTrue((self._data_dir / 'TEMA.mid').is_file())

        app.janela.definir_nome_arquivo('invalido?.txt')
        app.janela.barra_superior.salvar_txt()
        self.assertEqual(app.janela.status, 'Nome de arquivo inválido.')
        app.janela.barra_superior.exportar_midi()
        self.assertEqual(app.janela.status, 'Nome de arquivo inválido.')

    def test_clipboard_targets_filename_field_without_overwriting_editor(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.definir_texto('C:3 D:3')
        app.janela.definir_nome_arquivo('tema_principal')

        app.janela.barra_superior.campo_nome.solicitar_copia()
        self.assertEqual(self._clipboard.value, 'tema_principal')
        app.janela.barra_superior.campo_nome.limpar_texto()
        app.janela.barra_superior.campo_nome.solicitar_colagem()
        self.assertEqual(app.janela.barra_superior.nome_arquivo, 'tema_principal')
        self.assertEqual(app.janela.texto(), 'C:3 D:3')

    def test_piano_roll_updates_live_with_text_octaves_and_syncs_playback(self) -> None:
        app = create_application(
            data_directory=self._data_dir,
            clipboard=self._clipboard,
            midi_playback_creator=self._midi_creator,
            music_playback_creator=self._music_creator,
        )
        app.janela.editor.definir_texto('C:3 D:3\n[2]E:2 > G:4')

        v0 = app.janela.piano_roll.notas_da_voz(0)
        v1 = app.janela.piano_roll.notas_da_voz(1)
        self.assertEqual(
            [(n.midi_pitch, n.start_beat, n.duration_beats) for n in v0],
            [(60, 0.0, 1.0), (62, 1.0, 1.0)],
        )
        self.assertEqual(
            [(n.midi_pitch, n.start_beat, n.duration_beats) for n in v1],
            [(64, 2.0, 2.0), (67, 4.0, 0.5)],
        )
        self.assertEqual(app.janela.piano_roll.bpm_timeline().get_at(0.0), 120)
        self.assertEqual(app.janela.piano_roll.bpm_timeline().get_at(4.0), 130)

        app.janela.vozes.voz(0).alterar('oitava', 1)
        self.assertEqual(
            [n.midi_pitch for n in app.janela.piano_roll.notas_da_voz(0)],
            [72, 74],
        )

        app.janela.transporte.play()
        self.assertEqual(app.janela.piano_roll.estado(), RollPlaybackState.PLAYING)
        self._active_playback.position.return_value = 0.5
        app.janela.atualizar_relogio_piano_roll(0.5)
        self.assertAlmostEqual(app.janela.piano_roll.current_beat(), 1.0, places=5)
        self.assertGreater(app.janela.transporte.progresso, 0.2)
        self.assertEqual(app.janela.transporte.texto_timer(), '00:00')

        self._active_playback.position.return_value = 1.5
        app.janela.atualizar_relogio_piano_roll(1.0)
        self.assertEqual(app.janela.transporte.texto_timer(), '00:01')
        progresso_pausado = app.janela.transporte.progresso

        app.janela.transporte.pause()
        self.assertEqual(app.janela.piano_roll.estado(), RollPlaybackState.PAUSED)
        app.janela.atualizar_relogio_piano_roll(0.5)
        self.assertAlmostEqual(app.janela.piano_roll.current_beat(), 3.0, places=5)
        self.assertEqual(app.janela.transporte.progresso, progresso_pausado)
        self.assertEqual(app.janela.transporte.texto_timer(), '00:01')

        app.janela.transporte.stop()
        self.assertEqual(app.janela.piano_roll.estado(), RollPlaybackState.STOPPED)
        self.assertEqual(app.janela.piano_roll.current_beat(), 0.0)
        self.assertEqual(app.janela.transporte.progresso, 0.0)
        self.assertEqual(app.janela.transporte.texto_timer(), '00:00')


if __name__ == '__main__':
    unittest.main()
