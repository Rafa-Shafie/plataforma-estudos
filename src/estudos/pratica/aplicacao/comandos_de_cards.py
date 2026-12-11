"""Implementação, em Prática, dos comandos que os outros contextos usam (ADR 0029)."""

from __future__ import annotations

from collections.abc import Sequence

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.propor_cards_sem_repetir import ProporCardsSemRepetir
from estudos.pratica.contratos.card import CardProposto, CardsPropostos, OrigemDoCard


class ComandosDeCardsPelosCasosDeUso:
    """Cumpre `ComandosDeCards` (contratos) com os casos de uso do próprio contexto."""

    def __init__(self, *, propor: ProporCardsSemRepetir) -> None:
        self._propor = propor

    def propor_sem_repetir(
        self,
        *,
        conceito_id: ConceitoId,
        cards: Sequence[CardProposto],
        origem: OrigemDoCard,
    ) -> CardsPropostos:
        return self._propor.executar(conceito_id=conceito_id, cards=cards, origem=origem)
