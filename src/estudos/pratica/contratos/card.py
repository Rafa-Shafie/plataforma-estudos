"""O que Prática publica sobre cards: identificadores e os comandos para os outros contextos."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, NewType, Protocol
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
    """Pedido de um card. `frente` e `verso` valem para todo tipo (ADR 0056)."""

    frente: str
    verso: str
    tipo: str = "pergunta_resposta"
    detalhes: Mapping[str, Any] | None = None
    """Os campos do tipo: `alternativas` e `correta` (múltipla escolha); `como_funciona` e
    `onde_aparece` (termo)."""
    duvidoso: bool = False
    """O assistente não tem certeza do verso. Só serve para segurar o card na fila (ADR 0042)."""
    modelo: str | None = None
    """Como o assistente se apresentou ao escrever o card (ADR 0046). Não há como comprovar."""


@dataclass(frozen=True)
class CardRetido:
    """Um card que a aprovação automática deixou esperando o Rafael."""

    card_id: CardId
    motivo: str


@dataclass(frozen=True)
class CardsPropostos:
    """O que um pedido de cards criou e o que ficou de fora por já existir."""

    card_ids: tuple[CardId, ...]
    frentes_repetidas: tuple[str, ...]
    aprovados: tuple[CardId, ...] = ()
    """Os que a aprovação automática já pôs na revisão. Vazio com ela desligada."""
    retidos: tuple[CardRetido, ...] = ()
    aguardando: tuple[CardId, ...] = ()
    """Os que esperam um segundo modelo conferir antes de entrar (ADR 0046)."""


class ConsultaDeCards(Protocol):
    """Consulta que Prática oferece aos outros contextos (ADR 0049)."""

    def frentes(self, card_ids: Collection[CardId]) -> Mapping[CardId, str]:
        """Só a pergunta de cada card, nunca a resposta. Um id que não existe fica de fora."""
        ...


class ComandosDeCards(Protocol):
    """Comandos que Prática oferece aos outros contextos (ADR 0029).

    Os cards nascem propostos, e a aprovação automática, se ligada, decide na mesma transação.
    As regras continuam em Prática: os erros dela sobem como estão.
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
