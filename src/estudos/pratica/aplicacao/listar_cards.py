"""Caso de uso: listar os cards numa situação (ex.: os propostos, para a tela de aprovação)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId, OrigemDoCard
from estudos.pratica.dominio.card import SituacaoDoCard


@dataclass(frozen=True)
class CardListado:
    card_id: CardId
    conceito_id: ConceitoId
    frente: str
    verso: str
    origem: OrigemDoCard
    situacao: SituacaoDoCard
    criado_em: datetime
    tipo: str = "pergunta_resposta"
    detalhes: Mapping[str, Any] = field(default_factory=dict)


class ListarCards:
    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(self, *, situacao: SituacaoDoCard) -> tuple[CardListado, ...]:
        return tuple(
            CardListado(
                card_id=card.id,
                conceito_id=card.conceito_id,
                frente=card.conteudo.frente,
                verso=card.conteudo.verso,
                origem=card.origem,
                situacao=card.situacao,
                criado_em=card.criado_em,
                tipo=card.tipo.value,
                detalhes=card.conteudo.detalhes,
            )
            for card in self._cards.listar_por_situacao(situacao=situacao)
        )
