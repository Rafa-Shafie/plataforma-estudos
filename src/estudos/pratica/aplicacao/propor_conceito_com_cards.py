"""Caso de uso: propor um conceito novo já com os cards dele, numa transação (ADR 0025).

Serve ao formulário da PWA e, na fatia 6, ao MCP. Tudo nasce *proposto* (ADR 0019).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ComandosDeConceitos,
    ConceitoId,
    ConsultaDeConceitos,
    NivelDoConceito,
)
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.aplicacao.propor_cards import ProporCards
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.dominio.conteudo import montar_conteudo


@dataclass(frozen=True)
class ConceitoComCardsPropostos:
    conceito_id: ConceitoId
    card_ids: tuple[CardId, ...]


class ProporConceitoComCards:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        comandos: ComandosDeConceitos,
        ids: GeradorDeIds,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._comandos = comandos
        self._ids = ids
        self._relogio = relogio

    def executar(
        self,
        *,
        nome: str,
        area: str | None,
        cards: Sequence[CardProposto],
        origem: OrigemDoCard,
        nivel: NivelDoConceito | None = None,
    ) -> ConceitoComCardsPropostos:
        # Confere os cards antes de criar o conceito: um card inválido não deixa nada pela metade.
        for pedido in cards:
            montar_conteudo(
                pedido.tipo, frente=pedido.frente, verso=pedido.verso, detalhes=pedido.detalhes
            )

        conceito_id = self._comandos.propor(nome=nome, area=area, nivel=nivel)
        card_ids = ProporCards(
            cards=self._cards, conceitos=self._conceitos, ids=self._ids, relogio=self._relogio
        ).executar(conceito_id=conceito_id, cards=cards, origem=origem)
        return ConceitoComCardsPropostos(conceito_id=conceito_id, card_ids=tuple(card_ids))
