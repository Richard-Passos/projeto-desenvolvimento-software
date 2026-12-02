import unittest

import pygame

from view import ApplicationView, EventData, IViewObserver
from view.pygame.janela import JanelaPrincipalView
from view.pygame.renderizador import RenderizadorPygame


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
        view: ApplicationView = self._janela
        view.definir_texto('C:2 D:2')
        self.assertEqual(view.texto(), 'C:2 D:2')
        view.inserir_texto_cursor(' E:2')
        self.assertEqual(view.texto(), 'C:2 D:2 E:2')
        view.selecionar_voz(2)
        self.assertEqual(self._janela.vozes.voz_ativa, 2)
        view.selecionar_instrumento(2, 40)
        self.assertEqual(self._janela.vozes.voz(2).estado.instrumento, 40)
        view.definir_status('OK')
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
        self.assertEqual(self._janela.processar_clique(150, 980), 'play')
        self.assertEqual(self._janela.processar_clique(1588, 982), 'bpm_global_mais')
        self.assertEqual(self._janela.processar_clique(1691, 615), 'voz_0_oitava_mais')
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


if __name__ == '__main__':
    unittest.main()
