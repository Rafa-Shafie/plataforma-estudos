"""O que Prática publica sobre cards: identificadores e os comandos para os outros contextos."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import NewType, Protocol
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId

CardId = NewType("CardId", UUID)
RevisaoId = NewType("RevisaoId", UUID)
VersaoId = NewType("VersaoId", UUID)


class OrigemDoCard(StrEnum):
    """De onde o card veio. Novas origens entram junto com a fase que as cria (ADR 0036)."""

    MANUAL = "manual"
    DESPEJO = "despejo"
    ASSISTENTE = "assistente"
    """A IA propôs fora de um despejo. `manual` quer dizer que o Rafael escreveu."""


@dataclass(frozen=True)
class CardProposto:
    """Pedido de um card de pergunta e resposta."""

    frente: str
    verso: str


@dataclass(frozen=True)
class CardsPropostos:
    """O que um pedido de cards criou e o que ficou de fora por já existir."""

    card_ids: tuple[CardId, ...]
    frentes_repetidas: tuple[str, ...]


class ComandosDeCards(Protocol):
    """Comandos que Prática oferece aos outros contextos (ADR 0029).

    Os cards nascem propostos. As regras continuam em Prática: os erros dela sobem como estão.
    """

    def propor_sem_repetir(
        self,
        *,
        conceito_id: ConceitoId,
        cards: Sequence[CardProposto],
        origem: OrigemDoCard,
    ) -> CardsPropostos:
        """Propõe os cards cujo conceito ainda não tem a mesma frente (ADR 0027)."""
        ...
