import pathlib
import unittest

import pygame

from view import EventData, IViewObserver
from view.pygame.barra_tempo import BarraTempoMusicalRenderer
from view.pygame.hitboxes import Circulo
from view.pygame.janela import JanelaPrincipalView
from view.pygame.renderizador import RenderizadorPygame
from view.pygame.voice_roll import (
    PainelPianoRollView,
    RollBpmTimeline,
    RollNote,
    RollPlaybackState,
    VoiceRollRenderer,
)


class _SpyObserver(IViewObserver):
    def __init__(self) -> None:
        self.eventos: list[tuple[str, EventData]] = []

    def notificar_evento(self, tipo_evento: str, dados: EventData) -> None:
        self.eventos.append((tipo_evento, dados))


class TestPygameView(unittest.TestCase):
    def setUp(self) -> None:
        self._observer = _SpyObserver()
        self._janela = JanelaPrincipalView(self._observer)

    def test_satisfies_application_view_contract(self) -> None:
        self._janela.definir_texto('C:2 D:2')
        self.assertEqual(self._janela.texto(), 'C:2 D:2')
        self._janela.inserir_texto_cursor(' E:2')
        self.assertEqual(self._janela.texto(), 'C:2 D:2 E:2')
        self._janela.selecionar_voz(2)
        self.assertEqual(self._janela.vozes.voz_ativa, 2)
        self._janela.sincronizar_voz(2, volume=90, oitava=5, instrumento=40)
        self.assertEqual(self._janela.vozes.voz(2).estado.instrumento, 40)
        self._janela.definir_status('OK')
        self.assertEqual(self._janela.status, 'OK')

    def test_editor_cursor_and_selection(self) -> None:
        editor = self._janela.editor
        editor.definir_texto('C:2\r\nD:2')
        self.assertEqual(editor.texto(), 'C:2\nD:2')
        editor.selecionar_tudo()
        self.assertEqual(editor.copiar_texto(), 'C:2\nD:2')
        editor.apagar_selecao()
        self.assertEqual(editor.texto(), '')

    def test_scrollable_instrument_grid_and_selection(self) -> None:
        fundo = self._janela.background
        self.assertEqual(fundo.instrumento_id_visivel(0), 0)
        fundo.rolar_instrumentos(2)
        self.assertEqual(fundo.instrumento_id_visivel(0), 10)
        nome = self._janela.processar_clique(1210, 120)
        self.assertEqual(nome, 'instrumento_0')
        self.assertEqual(
            self._observer.eventos[-1], ('INST_SELECIONADO', {'instrumento': 10})
        )

    def test_virtual_keyboard_emits_shortcuts_without_controller_dependency(self) -> None:
        self._janela.teclado_virtual.pressionar('C')
        self._janela.teclado_virtual.pressionar(':4')
        self._janela.teclado_virtual.pressionar('[1]')
        self.assertEqual(
            self._observer.eventos,
            [
                ('ATALHO_TECLADO', {'atalho': 'C'}),
                ('ATALHO_TECLADO', {'atalho': ':4'}),
                ('ATALHO_TECLADO', {'atalho': '[1]'}),
            ],
        )

    def test_transport_and_voice_hitboxes_emit_expected_events(self) -> None:
        play_hitbox = next(
            h for h in self._janela.background.hitboxes if h.nome == 'play'
        )
        self.assertEqual(play_hitbox.area, Circulo(153, 982, 39))
        self.assertIsNone(self._janela.nome_hitbox_em(112, 948))
        self.assertEqual(self._janela.processar_clique(153, 982), 'play')
        self.assertEqual(self._janela.processar_clique(1588, 982), 'bpm_global_mais')
        self.assertEqual(self._janela.processar_clique(1691, 615), 'voz_0_oitava_mais')
        editor_area = self._janela.background.EDITOR_TEXTO_AREA
        self.assertGreater(editor_area.esquerda, 58)
        self.assertLess(editor_area.esquerda + editor_area.largura, 1158)
        self.assertGreater(editor_area.topo, 189)
        self.assertEqual(self._janela.nome_hitbox_em(1055, 170), 'copiar_texto')
        self.assertIsNone(self._janela.nome_hitbox_em(57, 250))
        self.assertIsNone(self._janela.nome_hitbox_em(1160, 250))
        self.assertEqual(self._janela.nome_hitbox_em(500, 220), 'editor_texto')
        tipos = [tipo for tipo, _ in self._observer.eventos]
        self.assertEqual(
            tipos,
            ['PLAY_PRESSIONADO', 'BPM_GLOBAL_ALTERADO', 'PARAMETRO_VOZ_ALTERADO'],
        )

    def test_renderer_scales_fonts_and_draws_offscreen(self) -> None:
        pygame.font.init()
        try:
            renderizador = RenderizadorPygame(self._janela)
            self._janela.definir_texto('C:2 D:2')
            tela_720 = pygame.Surface((1280, 720))
            renderizador.desenhar(tela_720)
            altura_720 = renderizador.fonte_valor.get_height()

            tela_1080 = pygame.Surface((1920, 1080))
            renderizador.desenhar(tela_1080)
            altura_1080 = renderizador.fonte_valor.get_height()

            self.assertGreater(altura_1080, altura_720)
        finally:
            pygame.font.quit()

    def test_editor_stores_and_clears_validation_errors(self) -> None:
        editor = self._janela.editor
        editor.definir_texto('C:2\n\n\n\nD:2')
        editor.definir_erros([(0, 0, 2), (4, 0, 3)])
        self.assertEqual(editor.erros(), ((0, 0, 2), (4, 0, 3)))

        editor.inserir_texto_cursor(' ')
        self.assertEqual(editor.erros(), ())

        editor.definir_erros([(0, 0, 1)])
        editor.definir_texto('E:2')
        self.assertEqual(editor.erros(), ())

    def test_renderer_draws_character_and_excess_line_errors_offscreen(self) -> None:
        pygame.font.init()
        try:
            renderizador = RenderizadorPygame(self._janela)
            self._janela.definir_texto('C:2 D:2\n\n\n\n')
            self._janela.editor.definir_erros([(0, 0, 2), (4, 0, 0)])
            tela = pygame.Surface((1280, 720))
            renderizador.desenhar(tela)
        finally:
            pygame.font.quit()

    def test_single_line_filename_field_strips_newlines_and_targets_clipboard_events(self) -> None:
        campo = self._janela.barra_superior.campo_nome
        campo.definir_texto('tema\r\nnovo')
        self.assertEqual(campo.texto(), 'temanovo')
        self.assertEqual(self._janela.barra_superior.nome_arquivo, 'temanovo')

        campo.definir_cursor(4)
        campo.mover_cursor_vertical(-1)
        self.assertEqual(campo.posicao_cursor(), 4)
        campo.colar_texto('_v2\n')
        self.assertEqual(campo.texto(), 'tema_v2novo')

        campo.solicitar_copia()
        campo.solicitar_colagem()
        campo.solicitar_limpeza()
        self.assertEqual(
            self._observer.eventos[-3:],
            [
                ('COPIAR_TEXTO', {'alvo': 'nome_arquivo'}),
                ('COLAR_TEXTO', {'alvo': 'nome_arquivo'}),
                ('LIMPAR_TEXTO', {'alvo': 'nome_arquivo'}),
            ],
        )

    def test_top_bar_hitboxes_focus_filename_and_emit_file_events(self) -> None:
        self._janela.definir_nome_arquivo('minha_musica')
        self.assertEqual(self._janela.processar_clique(200, 110), 'nome_arquivo')
        self.assertEqual(self._janela.processar_clique(1050, 115), 'abrir_txt')
        self.assertEqual(self._janela.processar_clique(1095, 115), 'salvar_txt')
        self.assertEqual(self._janela.processar_clique(1140, 115), 'exportar_midi')
        self.assertEqual(
            self._observer.eventos,
            [
                ('CARREGAR_TXT', {'nome_arquivo': 'minha_musica'}),
                ('SALVAR_TXT', {'nome_arquivo': 'minha_musica'}),
                ('EXPORTAR_MIDI', {'nome_arquivo': 'minha_musica'}),
            ],
        )

    def test_renderer_draws_filename_box_and_maps_click_to_cursor(self) -> None:
        pygame.font.init()
        try:
            renderizador = RenderizadorPygame(self._janela)
            tela = pygame.Surface((1920, 1080))
            renderizador.desenhar(tela)

            self._janela.definir_nome_arquivo('composicao_teste')
            self._janela.barra_superior.campo_nome.selecionar_tudo()
            renderizador.foco_nome = True
            renderizador.desenhar(tela)

            pos_inicio = renderizador.cursor_nome_na_posicao((65, 110), (1920, 1080))
            pos_fim = renderizador.cursor_nome_na_posicao((900, 110), (1920, 1080))
            self.assertEqual(pos_inicio, 0)
            self.assertEqual(pos_fim, len('composicao_teste'))
        finally:
            pygame.font.quit()

    def test_voice_roll_renderer_handles_culling_clipping_pitch_order_and_glow(self) -> None:
        renderer = VoiceRollRenderer()
        surface = pygame.Surface((320, 120))
        surface.fill((0, 0, 0))
        track_rect = pygame.Rect(40, 20, 200, 66)

        offscreen = [
            RollNote(voice_index=0, midi_pitch=60, start_beat=-10.0, duration_beats=1.0),
            RollNote(voice_index=0, midi_pitch=64, start_beat=20.0, duration_beats=1.0),
        ]
        self.assertEqual(renderer.render_track(surface, track_rect, 0, offscreen, 0.0), 0)

        low_note = RollNote(voice_index=0, midi_pitch=55, start_beat=0.0, duration_beats=1.0)
        high_note = RollNote(voice_index=0, midi_pitch=75, start_beat=1.5, duration_beats=1.0)
        rendered = renderer.render_track(
            surface, track_rect, 0, [low_note, high_note], 0.25
        )
        self.assertEqual(rendered, 2)
        self.assertEqual(surface.get_clip(), surface.get_rect())

        # Pixels outside track_rect must stay black because of set_clip(track_rect)
        self.assertEqual(surface.get_at((10, 50))[:3], (0, 0, 0))
        self.assertEqual(surface.get_at((150, 10))[:3], (0, 0, 0))

        # Active note (start=0.0, dur=1.0 at beat=0.25) has bright white-tinted core
        playhead_x = track_rect.left + VoiceRollRenderer.PLAYHEAD_OFFSET_X
        active_x = playhead_x + round((0.0 - 0.25) * VoiceRollRenderer.PIXELS_PER_BEAT) + 6
        inactive_x = playhead_x + round((1.5 - 0.25) * VoiceRollRenderer.PIXELS_PER_BEAT) + 6
        active_ys = [
            y for y in range(track_rect.top, track_rect.bottom)
            if sum(surface.get_at((active_x, y))[:3]) > 350
        ]
        inactive_ys = [
            y for y in range(track_rect.top, track_rect.bottom)
            if sum(surface.get_at((inactive_x, y))[:3]) > 300
        ]
        self.assertTrue(active_ys)
        self.assertTrue(inactive_ys)
        # Higher pitch renders closer to track top (smaller Y coordinate)
        self.assertLess(max(inactive_ys), min(active_ys))
        # Active note center luminance exceeds inactive color sum due to white core pulse
        active_peak = max(sum(surface.get_at((active_x, y))[:3]) for y in active_ys)
        inactive_peak = max(sum(surface.get_at((inactive_x, y))[:3]) for y in inactive_ys)
        self.assertGreater(active_peak, inactive_peak)

    def test_roll_bpm_timeline_and_piano_roll_scroll_sync_without_jump(self) -> None:
        timeline = RollBpmTimeline.from_points(((0.0, 120), (2.0, 240)), default_bpm=120)
        self.assertEqual(timeline.get_at(0.0), 120)
        self.assertEqual(timeline.get_at(1.99), 120)
        self.assertEqual(timeline.get_at(2.0), 240)
        # First 2 beats at 120 BPM take 1.0s; next 2 beats at 240 BPM take 0.5s
        self.assertAlmostEqual(timeline.seconds_at_beat(2.0), 1.0, places=6)
        self.assertAlmostEqual(timeline.beat_at_seconds(1.0), 2.0, places=6)
        self.assertAlmostEqual(timeline.beat_at_seconds(1.5), 4.0, places=6)

        painel = PainelPianoRollView()
        painel.definir_dados(
            (RollNote(0, 60, 0.0, 4.0),),
            timeline,
        )
        self.assertEqual(painel.estado(), RollPlaybackState.STOPPED)
        self.assertEqual(painel.current_beat(), 0.0)
        self.assertAlmostEqual(
            painel.scroll_speed_px_per_sec(VoiceRollRenderer.PIXELS_PER_BEAT), 96.0
        )

        painel.iniciar_reproducao()
        painel.avancar(1.0)
        self.assertAlmostEqual(painel.current_beat(), 2.0, places=6)
        # At beat 2.0, active BPM switches to 240 -> 4 beats/sec -> 192 px/sec
        self.assertAlmostEqual(
            painel.scroll_speed_px_per_sec(VoiceRollRenderer.PIXELS_PER_BEAT), 192.0
        )
        painel.avancar(0.25)
        self.assertAlmostEqual(painel.current_beat(), 3.0, places=6)

        painel.pausar_reproducao()
        painel.avancar(1.0)
        self.assertAlmostEqual(painel.current_beat(), 3.0, places=6)

        painel.parar_reproducao()
        self.assertEqual(painel.current_beat(), 0.0)
        self.assertEqual(painel.estado(), RollPlaybackState.STOPPED)

    def test_voice_roll_module_has_no_model_or_controller_imports(self) -> None:
        source = pathlib.Path('src/view/pygame/voice_roll.py').read_text(encoding='utf-8')
        self.assertNotIn('from model', source)
        self.assertNotIn('import model', source)
        self.assertNotIn('from controller', source)
        self.assertNotIn('import controller', source)

    def test_timeline_bar_and_timer_render_and_sync(self) -> None:
        transporte = self._janela.transporte
        self.assertEqual(transporte.progresso, 0.0)
        self.assertEqual(transporte.texto_timer(), '00:00')

        transporte.sincronizar_tempo(12.0, 48.0)
        self.assertAlmostEqual(transporte.progresso, 0.25, places=6)
        self.assertEqual(transporte.texto_timer(), '00:12')

        transporte.sincronizar_tempo(65.0, 60.0)
        self.assertEqual(transporte.progresso, 1.0)
        self.assertEqual(transporte.texto_timer(), '01:05')

        transporte.sincronizar_tempo(24.0, 48.0)
        pygame.font.init()
        try:
            renderizador = RenderizadorPygame(self._janela)
            renderizador._atualizar_fontes(1.0)
            barra = BarraTempoMusicalRenderer(self._janela, renderizador._obter_fonte)
            tela = pygame.Surface((1920, 1080))
            tela.fill((0, 0, 0))
            barra.desenhar(tela, 1.0, 0, 0)

            y = BarraTempoMusicalRenderer.Y_CENTRO
            x_mid = BarraTempoMusicalRenderer.X_INICIO + round(
                (BarraTempoMusicalRenderer.X_FIM - BarraTempoMusicalRenderer.X_INICIO) * 0.5
            )
            self.assertEqual(
                tela.get_at((BarraTempoMusicalRenderer.X_INICIO, y))[:3],
                BarraTempoMusicalRenderer.COR_VERDE,
            )
            self.assertEqual(
                tela.get_at((x_mid, y - 8))[:3],
                BarraTempoMusicalRenderer.COR_VERDE,
            )
            self.assertEqual(
                tela.get_at((x_mid + 40, y))[:3],
                BarraTempoMusicalRenderer.COR_LINHA_BASE,
            )
            self.assertEqual(
                tela.get_at((BarraTempoMusicalRenderer.X_FIM, y))[:3],
                BarraTempoMusicalRenderer.COR_PONTO_FINAL,
            )
            timer_green = any(
                tela.get_at((x, y))[:3] == BarraTempoMusicalRenderer.COR_VERDE
                for x in range(
                    BarraTempoMusicalRenderer.X_TIMER,
                    BarraTempoMusicalRenderer.X_TIMER + 60,
                )
            )
            self.assertTrue(timer_green)
        finally:
            pygame.font.quit()


if __name__ == '__main__':
    unittest.main()
