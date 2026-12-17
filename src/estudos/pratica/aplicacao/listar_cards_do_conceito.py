"""Caso de uso: os cards de um conceito, para a página dele na PWA (ADR 0030)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.pratica.aplicacao.erros import ConceitoInexistente
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.card import SituacaoDoCard


@dataclass(frozen=True)
class CardDoConceito:
    card_id: CardId
    frente: str
    verso: str
    situacao: SituacaoDoCard
    tipo: str = "pergunta_resposta"
    detalhes: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CardsDoConceito:
    """Os ativos e os propostos, e quantos ficaram de fora.

    Contar os suspensos e os do Arquivo evita que a página pareça vazia e o Rafael escreva de
    novo um card que já existe.
    """

    cards: tuple[CardDoConceito, ...]
    suspensos: int
    arquivados: int


class ListarCardsDoConceito:
    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self, *, conceito_id: ConceitoId) -> CardsDoConceito:
        if self._conceitos.situacao_do(conceito_id) is None:
            raise ConceitoInexistente(conceito_id)

        encontrados = [
            card
            for situacao in (
                SituacaoDoCard.ATIVO,
                SituacaoDoCard.PROPOSTO,
                SituacaoDoCard.SUSPENSO,
            )
            for card in self._cards.listar_do_conceito(conceito_id=conceito_id, situacao=situacao)
        ]
        na_estante = [card for card in encontrados if not card.arquivado]
        a_vista = sorted(
            (card for card in na_estante if card.situacao is not SituacaoDoCard.SUSPENSO),
            key=lambda card: (card.criado_em, card.id),
        )
        return CardsDoConceito(
            cards=tuple(
                CardDoConceito(
                    card_id=card.id,
                    frente=card.conteudo.frente,
                    verso=card.conteudo.verso,
                    situacao=card.situacao,
                    tipo=card.tipo.value,
                    detalhes=card.conteudo.detalhes,
                )
                for card in a_vista
            ),
            suspensos=len(na_estante) - len(a_vista),
            arquivados=len(encontrados) - len(na_estante),
        )
