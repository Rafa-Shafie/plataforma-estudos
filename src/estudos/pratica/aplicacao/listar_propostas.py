"""Caso de uso: o que espera a decisão do Rafael, agrupado por conceito (ADR 0025).

Entra cada conceito proposto (mesmo sem cards) e cada conceito com cards propostos (ex.: cards
novos para um conceito já aprovado). Serve à tela de aprovação e, na fatia 6, ao MCP.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId, OrigemDoCard
from estudos.pratica.dominio.card import Card, SituacaoDoCard


@dataclass(frozen=True)
class CardDaProposta:
    card_id: CardId
    frente: str
    verso: str
    origem: OrigemDoCard
    criado_em: datetime
    retido_por: str | None = None
    """Por que a aprovação automática não o deixou entrar sozinho (ADR 0042)."""
    aguarda_conferencia: bool = False
    tipo: str = "pergunta_resposta"
    detalhes: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PropostasDoConceito:
    conceito_id: ConceitoId
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao
    cards: tuple[CardDaProposta, ...]
    nivel: NivelDoConceito | None = None


class ListarPropostas:
    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self) -> tuple[PropostasDoConceito, ...]:
        """Por nome do conceito (sem diferenciar maiúsculas); os cards, do mais antigo."""
        cards_por_conceito: dict[ConceitoId, list[CardDaProposta]] = {}
        for card in self._cards.listar_por_situacao(situacao=SituacaoDoCard.PROPOSTO):
            cards_por_conceito.setdefault(card.conceito_id, []).append(_da_proposta(card))

        # Conceito proposto cujos cards estão todos no Arquivo não espera ninguém (ADR 0045).
        guardados = {card.conceito_id for card in self._cards.listar_arquivados()}
        resumos = {
            resumo.conceito_id: resumo
            for resumo in self._conceitos.propostos()
            if resumo.conceito_id in cards_por_conceito or resumo.conceito_id not in guardados
        }
        resumos.update(self._conceitos.resumos(cards_por_conceito.keys() - resumos.keys()))
        # Um card sem conceito não acontece: ProporCards exige que o conceito exista.

        ordenados = sorted(resumos.values(), key=lambda r: (r.nome.casefold(), r.conceito_id))
        return tuple(
            PropostasDoConceito(
                conceito_id=resumo.conceito_id,
                nome=resumo.nome,
                area=resumo.area,
                situacao=resumo.situacao,
                cards=tuple(cards_por_conceito.get(resumo.conceito_id, ())),
                nivel=resumo.nivel,
            )
            for resumo in ordenados
        )


def _da_proposta(card: Card) -> CardDaProposta:
    return CardDaProposta(
        card_id=card.id,
        frente=card.conteudo.frente,
        verso=card.conteudo.verso,
        origem=card.origem,
        criado_em=card.criado_em,
        retido_por=card.retido_por,
        aguarda_conferencia=card.aguarda_conferencia,
        tipo=card.tipo.value,
        detalhes=card.conteudo.detalhes,
    )
