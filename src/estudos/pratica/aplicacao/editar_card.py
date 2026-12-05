"""Caso de uso: o Rafael corrige a frente ou o verso de um card proposto (ADR 0024)."""

from __future__ import annotations

from estudos.pratica.aplicacao.erros import CardNaoEncontrado
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.conteudo import PerguntaResposta


class EditarCard:
    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(self, *, card_id: CardId, frente: str, verso: str) -> None:
        card = self._cards.obter(card_id)
        if card is None:
            raise CardNaoEncontrado(card_id)
        card.editar(conteudo=PerguntaResposta(frente=frente, verso=verso))
        self._cards.salvar(card)
