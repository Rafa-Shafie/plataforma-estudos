"""Erros dos casos de uso de Prática."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.contratos.espaco import EspacoId
from estudos.pratica.contratos.card import CardId, RevisaoId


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


class AreaInexistente(ErroDeAplicacao):
    def __init__(self, area: str) -> None:
        super().__init__("Nenhum conceito está nessa área.")
        self.area = area


class EspacoInexistente(ErroDeAplicacao):
    def __init__(self, espaco_id: EspacoId) -> None:
        super().__init__("Esse espaço não existe.")
        self.espaco_id = espaco_id


class CursoSemFoco(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Esse curso não existe, foi removido ou é só para acompanhar.")


class RevisaoNaoEncontrada(ErroDeAplicacao):
    def __init__(self, revisao_id: RevisaoId) -> None:
        super().__init__(f"Revisão {revisao_id} não encontrada.")
        self.revisao_id = revisao_id


class RespostaNaoEhAUltima(ErroDeAplicacao):
    """Só a última resposta pode ser desfeita (ADR 0032)."""

    def __init__(self) -> None:
        super().__init__("Só a última resposta pode ser desfeita.")


class DuvidaNaoEncontrada(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Essa dúvida não existe.")


class DuvidasDemais(ErroDeAplicacao):
    """Um pedido de dúvidas passou do limite por chamada."""


class TentativaNaoEncontrada(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("Essa tentativa não existe.")


class TentativasDemais(ErroDeAplicacao):
    pass


class LembreteIndisponivel(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("O servidor não está preparado para mandar avisos.")


class InscricaoNaoEncontrada(ErroDeAplicacao):
    def __init__(self) -> None:
        super().__init__("O lembrete não está ligado neste aparelho.")
