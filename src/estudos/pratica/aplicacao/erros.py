"""Erros dos casos de uso de Prática."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId


class CardNaoEncontrado(ErroDeAplicacao):
    def __init__(self, card_id: CardId) -> None:
        super().__init__(f"Card {card_id} não encontrado.")
        self.card_id = card_id


class ConceitoInexistente(ErroDeAplicacao):
    def __init__(self, conceito_id: ConceitoId) -> None:
        super().__init__(f"Conceito {conceito_id} não existe.")
        self.conceito_id = conceito_id


class ConceitoDescartado(ErroDeAplicacao):
    def __init__(self, conceito_id: ConceitoId) -> None:
        super().__init__(f"Conceito {conceito_id} foi descartado: não aceita cards.")
        self.conceito_id = conceito_id


class PedidoGrandeDemais(ErroDeAplicacao):
    """Um pedido de cards passou do limite por chamada (ADR 0027)."""


class ConceitoNaoAprovado(ErroDeAplicacao):
    def __init__(self, conceito_id: ConceitoId) -> None:
        super().__init__(f"Aprove o conceito {conceito_id} antes de aprovar os cards dele.")
        self.conceito_id = conceito_id


class ConceitoComArquivados(ErroDeAplicacao):
    def __init__(self, conceito_id: ConceitoId) -> None:
        super().__init__(
            "Este conceito tem cards no Arquivo. Traga a área de volta ou descarte um a um."
        )
        self.conceito_id = conceito_id
