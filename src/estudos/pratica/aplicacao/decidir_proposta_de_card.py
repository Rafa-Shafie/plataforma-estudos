"""Casos de uso: o Rafael aprova ou descarta um card proposto."""

from __future__ import annotations

from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConsultaDeConceitos, SituacaoDeAprovacao
from estudos.pratica.aplicacao.erros import CardNaoEncontrado, ConceitoNaoAprovado
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.card import Aprovacao, Aprovador, Card


class AprovarCard:
    """Aprova um card. O conceito dele precisa estar aprovado antes."""

    def __init__(
        self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos, relogio: Relogio
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._relogio = relogio

    def executar(self, *, card_id: CardId) -> None:
        card = _obter(self._cards, card_id)
        if self._conceitos.situacao_do(card.conceito_id) is not SituacaoDeAprovacao.APROVADO:
            raise ConceitoNaoAprovado(card.conceito_id)
        card.aprovar(Aprovacao(em=self._relogio.agora(), por=Aprovador.RAFAEL))
        self._cards.salvar(card)


class DescartarCard:
    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(self, *, card_id: CardId) -> None:
        card = _obter(self._cards, card_id)
        card.descartar()
        self._cards.salvar(card)


def _obter(cards: RepositorioDeCards, card_id: CardId) -> Card:
    card = cards.obter(card_id)
    if card is None:
        raise CardNaoEncontrado(card_id)
    return card
