from collections.abc import Sequence

from view.root import EventData, Observer


class PainelTextoView:
    """Single plain-text document with cursor and selection state."""

    def __init__(
        self,
        observer: Observer = None,
        *,
        multilinha: bool = True,
        alvo_eventos: str = 'editor',
    ) -> None:
        self._observer = observer
        self._multilinha = multilinha
        self._alvo_eventos = alvo_eventos
        self._texto = ''
        self._cursor = 0
        self._selection_anchor: int | None = None
        self._preferred_column: int | None = None
        self._erros: tuple[tuple[int, int, int], ...] = ()

    def definir_observer(self, observer: Observer) -> None:
        self._observer = observer

    def texto(self) -> str:
        return self._texto

    def definir_texto(self, texto: str) -> None:
        self._texto = self._normalizar_quebras_de_linha(texto)
        self._cursor = len(self._texto)
        self._selection_anchor = None
        self._preferred_column = None
        self._erros = ()
        self._notificar_texto_alterado()

    def definir_erros(self, erros: Sequence[tuple[int, int, int]]) -> None:
        self._erros = tuple(erros)

    def erros(self) -> tuple[tuple[int, int, int], ...]:
        return self._erros

    def copiar_texto(self) -> str:
        selecao = self.intervalo_selecao()
        if selecao is not None:
            inicio, fim = selecao
            return self._texto[inicio:fim]
        return self._texto

    def intervalo_selecao(self) -> tuple[int, int] | None:
        ancora = self._selection_anchor
        if ancora is None or ancora == self._cursor:
            return None
        return min(ancora, self._cursor), max(ancora, self._cursor)

    def tem_selecao(self) -> bool:
        return self.intervalo_selecao() is not None

    def posicao_cursor(self) -> int:
        return self._cursor

    def solicitar_copia(self) -> None:
        self._emitir('COPIAR_TEXTO', {'alvo': self._alvo_eventos})

    def solicitar_colagem(self) -> None:
        self._emitir('COLAR_TEXTO', {'alvo': self._alvo_eventos})

    def solicitar_limpeza(self) -> None:
        self._emitir('LIMPAR_TEXTO', {'alvo': self._alvo_eventos})

    def colar_texto(self, texto: str) -> None:
        self.inserir_texto_cursor(texto)

    def limpar_texto(self) -> None:
        self._texto = ''
        self._cursor = 0
        self._selection_anchor = None
        self._preferred_column = None
        self._erros = ()
        self._notificar_texto_alterado()

    def inserir_texto_cursor(self, texto: str) -> None:
        texto = self._normalizar_quebras_de_linha(texto)
        selecao = self.intervalo_selecao()
        if selecao is None:
            inicio = fim = min(self._cursor, len(self._texto))
        else:
            inicio, fim = selecao
        self._texto = self._texto[:inicio] + texto + self._texto[fim:]
        self._cursor = inicio + len(texto)
        self._selection_anchor = None
        self._preferred_column = None
        self._erros = ()
        self._notificar_texto_alterado()

    def _normalizar_quebras_de_linha(self, texto: str) -> str:
        normalizado = texto.replace('\r\n', '\n').replace('\r', '\n')
        return normalizado if self._multilinha else normalizado.replace('\n', '')

    def definir_cursor(self, posicao: int) -> None:
        self._cursor = max(0, min(posicao, len(self._texto)))
        self._selection_anchor = None
        self._preferred_column = None

    def mover_cursor_horizontal(
        self, deslocamento: int, selecionar: bool = False
    ) -> None:
        selecao = self.intervalo_selecao()
        if not selecionar and selecao is not None:
            posicao = selecao[0] if deslocamento < 0 else selecao[1]
        else:
            posicao = self._cursor + deslocamento
        self._mover_cursor(posicao, selecionar)

    def mover_cursor_vertical(
        self, deslocamento: int, selecionar: bool = False
    ) -> None:
        if not self._multilinha:
            return

        inicio_linha = self._texto.rfind('\n', 0, self._cursor) + 1
        coluna = self._preferred_column
        if coluna is None:
            coluna = self._cursor - inicio_linha

        if deslocamento < 0:
            if inicio_linha == 0:
                return
            fim_alvo = inicio_linha - 1
            inicio_alvo = self._texto.rfind('\n', 0, fim_alvo) + 1
        else:
            fim_linha = self._texto.find('\n', self._cursor)
            if fim_linha == -1:
                return
            inicio_alvo = fim_linha + 1
            fim_alvo = self._texto.find('\n', inicio_alvo)
            if fim_alvo == -1:
                fim_alvo = len(self._texto)

        posicao = min(inicio_alvo + coluna, fim_alvo)
        self._preferred_column = coluna
        self._mover_cursor(posicao, selecionar, preservar_coluna=True)

    def mover_cursor_linha(
        self, para_fim: bool, selecionar: bool = False
    ) -> None:
        inicio = self._texto.rfind('\n', 0, self._cursor) + 1
        fim = self._texto.find('\n', self._cursor)
        if fim == -1:
            fim = len(self._texto)
        self._mover_cursor(fim if para_fim else inicio, selecionar)

    def apagar_antes_do_cursor(self) -> None:
        selecao = self.intervalo_selecao()
        if selecao is not None:
            self._apagar_intervalo(*selecao)
            return
        if self._cursor > 0:
            self._apagar_intervalo(self._cursor - 1, self._cursor)

    def apagar_depois_do_cursor(self) -> None:
        selecao = self.intervalo_selecao()
        if selecao is not None:
            self._apagar_intervalo(*selecao)
            return
        if self._cursor < len(self._texto):
            self._apagar_intervalo(self._cursor, self._cursor + 1)

    def selecionar_tudo(self) -> None:
        self._selection_anchor = 0
        self._cursor = len(self._texto)

    def apagar_selecao(self) -> bool:
        selecao = self.intervalo_selecao()
        if selecao is None:
            return False
        self._apagar_intervalo(*selecao)
        return True

    def _mover_cursor(
        self,
        posicao: int,
        selecionar: bool,
        preservar_coluna: bool = False,
    ) -> None:
        posicao = max(0, min(posicao, len(self._texto)))
        if selecionar:
            if self._selection_anchor is None:
                self._selection_anchor = self._cursor
            if self._selection_anchor == posicao:
                self._selection_anchor = None
        else:
            self._selection_anchor = None
        self._cursor = posicao
        if not preservar_coluna:
            self._preferred_column = None

    def _apagar_intervalo(self, inicio: int, fim: int) -> None:
        self._texto = self._texto[:inicio] + self._texto[fim:]
        self._cursor = inicio
        self._selection_anchor = None
        self._preferred_column = None
        self._erros = ()
        self._notificar_texto_alterado()

    def _notificar_texto_alterado(self) -> None:
        if self._alvo_eventos == 'editor':
            self._emitir('TEXTO_ALTERADO', {'alvo': self._alvo_eventos})

    def _emitir(self, evento: str, dados: EventData) -> None:
        if self._observer is not None:
            self._observer.notificar_evento(evento, dados)
