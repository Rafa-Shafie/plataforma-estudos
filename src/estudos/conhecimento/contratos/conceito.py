"""O que outros contextos podem saber sobre um conceito (ADR 0005)."""

from __future__ import annotations

from enum import StrEnum
from typing import NewType, Protocol
from uuid import UUID

ConceitoId = NewType("ConceitoId", UUID)


class SituacaoDeAprovacao(StrEnum):
    """Um conceito nasce proposto e só vale depois de aprovado pelo Rafael (ADR 0011).

    Não confundir com o estado do conceito (ativo, manutenção, dormente), que só chega na F3.
    """

    PROPOSTO = "proposto"
    APROVADO = "aprovado"
    DESCARTADO = "descartado"


class ConsultaDeConceitos(Protocol):
    """Consulta que Conhecimento oferece aos outros contextos.

    Quem implementa é a aplicação de Conhecimento; a ligação acontece em plataforma.
    """

    def situacao_do(self, conceito_id: ConceitoId) -> SituacaoDeAprovacao | None:
        """Situação do conceito, ou None se ele não existe."""
        ...
