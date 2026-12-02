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


if __name__ == '__main__':
    unittest.main()
