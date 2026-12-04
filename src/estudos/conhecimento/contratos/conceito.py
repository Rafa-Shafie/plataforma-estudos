"""O que outros contextos podem saber sobre um conceito (ADR 0005)."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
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


@dataclass(frozen=True)
class ResumoDeConceito:
    """O que outro contexto pode mostrar de um conceito (ex.: na tela de aprovação)."""

    conceito_id: ConceitoId
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao


class ConsultaDeConceitos(Protocol):
    """Consulta que Conhecimento oferece aos outros contextos.

    Quem implementa é a aplicação de Conhecimento; a ligação acontece em plataforma.
    """

    def situacao_do(self, conceito_id: ConceitoId) -> SituacaoDeAprovacao | None:
        """Situação do conceito, ou None se ele não existe."""
        ...

    def resumos(
        self, conceito_ids: Collection[ConceitoId]
    ) -> Mapping[ConceitoId, ResumoDeConceito]:
        """Os conceitos pedidos, pelo id. Um id que não existe fica de fora."""
        ...

    def propostos(self) -> Sequence[ResumoDeConceito]:
        """Os conceitos esperando o Rafael, por nome (sem diferenciar maiúsculas)."""
        ...


class ComandosDeConceitos(Protocol):
    """Comandos que Conhecimento oferece aos outros contextos (ADR 0025).

    Servem aos casos de uso que mexem num conceito e nos cards dele de uma vez, na mesma
    transação. As regras continuam em Conhecimento: os erros dele sobem como estão.
    """

    def propor(self, *, nome: str, area: str | None) -> ConceitoId: ...

    def aprovar(self, conceito_id: ConceitoId) -> None: ...

    def descartar(self, conceito_id: ConceitoId) -> None: ...
