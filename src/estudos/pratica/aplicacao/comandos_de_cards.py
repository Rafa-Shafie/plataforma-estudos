"""Implementação, em Prática, dos comandos que os outros contextos usam (ADR 0029)."""

from __future__ import annotations

from collections.abc import Sequence

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.aplicacao.propor_cards_sem_repetir import ProporCardsSemRepetir
from estudos.pratica.contratos.card import CardProposto, CardsPropostos, OrigemDoCard


class ComandosDeCardsPelosCasosDeUso:
    """Cumpre `ComandosDeCards` (contratos) com os casos de uso do próprio contexto."""

    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        ids: GeradorDeIds,
        relogio: Relogio,
    ) -> None:
        self._propor = ProporCardsSemRepetir(
            cards=cards, conceitos=conceitos, ids=ids, relogio=relogio
        )

    def propor_sem_repetir(
        self,
        *,
        conceito_id: ConceitoId,
        cards: Sequence[CardProposto],
        origem: OrigemDoCard,
    ) -> CardsPropostos:
        return self._propor.executar(conceito_id=conceito_id, cards=cards, origem=origem)
