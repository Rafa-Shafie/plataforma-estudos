"""De que despejo cada card saiu, para quem vai conferir o card (ADR 0046)."""

from __future__ import annotations

from collections.abc import Collection, Mapping

from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from estudos.pratica.contratos.card import CardId


class TextosDosCards:
    def __init__(self, *, despejos: RepositorioDeDespejos) -> None:
        self._despejos = despejos

    def textos(self, card_ids: Collection[CardId]) -> Mapping[CardId, str]:
        """O texto do despejo de cada card. Card que não veio de um despejo fica de fora."""
        pedidos = set(card_ids)
        return {
            card_id: despejo.texto
            for despejo in self._despejos.listar_dos_cards(pedidos)
            for card_id in despejo.card_ids
            if card_id in pedidos
        }
