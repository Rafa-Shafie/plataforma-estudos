"""Caso de uso: o Rafael corrige a frente ou o verso de um card proposto (ADR 0024)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from estudos.pratica.aplicacao.erros import CardNaoEncontrado
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.conteudo import corrigido


class EditarCard:
    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(
        self,
        *,
        card_id: CardId,
        frente: str,
        verso: str,
        detalhes: Mapping[str, Any] | None = None,
    ) -> None:
        card = self._cards.obter(card_id)
        if card is None:
            raise CardNaoEncontrado(card_id)
        card.editar(
            conteudo=corrigido(card.conteudo, frente=frente, verso=verso, detalhes=detalhes)
        )
        self._cards.salvar(card)
