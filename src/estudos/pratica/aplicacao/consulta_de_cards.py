"""A consulta que Prática publica sobre cards, para os outros contextos (ADR 0049)."""

from __future__ import annotations

from collections.abc import Collection, Mapping

from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId


class ConsultaDeCardsPeloRepositorio:
    """Cumpre `ConsultaDeCards`."""

    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def frentes(self, card_ids: Collection[CardId]) -> Mapping[CardId, str]:
        achados = (self._cards.obter(card_id) for card_id in card_ids)
        return {card.id: card.conteudo.frente for card in achados if card is not None}
