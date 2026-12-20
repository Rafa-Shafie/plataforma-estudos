"""Caso de uso: quantos cards em revisão cada conceito tem, para a lista de Conceitos na PWA."""

from __future__ import annotations

from collections import Counter

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.dominio.card import SituacaoDoCard


class ContarCardsPorConceito:
    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(self) -> dict[ConceitoId, int]:
        """Só os cards ativos contam; conceito sem card ativo fica de fora."""
        ativos = self._cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)
        return dict(Counter(card.conceito_id for card in ativos))
