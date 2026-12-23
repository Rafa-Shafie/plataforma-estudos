"""Erros dos casos de uso de Conhecimento."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao
from estudos.conhecimento.contratos.conceito import ConceitoId


class ConceitoNaoEncontrado(ErroDeAplicacao):
    def __init__(self, conceito_id: ConceitoId) -> None:
        super().__init__(f"Conceito {conceito_id} não encontrado.")
        self.conceito_id = conceito_id


class ItemDaFilaNaoEncontrado(ErroDeAplicacao):
    """Não há item da fila com esse identificador."""


class ItensDemaisNaFila(ErroDeAplicacao):
    """O pedido traz mais itens do que se aceita de uma vez."""


class CicloDePrerequisitos(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__(
            "Essa ligação faria um conceito precisar dele mesmo, direta ou indiretamente."
        )


class PrerequisitoNaoEncontrado(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esses dois conceitos não estão ligados.")


class PrerequisitosDemais(ErroDeAplicacao):
    def __init__(self, maximo: int) -> None:
        super().__init__(f"No máximo {maximo} ligações por vez.")
