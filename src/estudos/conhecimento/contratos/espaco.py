"""O que outros contextos podem saber sobre os espaços (ADR 0064)."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import NewType, Protocol
from uuid import UUID

EspacoId = NewType("EspacoId", UUID)


@dataclass(frozen=True)
class ResumoDeEspaco:
    espaco_id: EspacoId
    nome: str
    padrao: bool


class ConsultaDeEspacos(Protocol):
    """Quem implementa é a aplicação de Conhecimento; a ligação acontece em plataforma."""

    def listar(self) -> Sequence[ResumoDeEspaco]:
        """Todos, na ordem do Rafael. Sempre há um padrão."""
        ...

    def das_areas(self, areas: Collection[str | None]) -> Mapping[str | None, EspacoId]:
        """O espaço de cada área pedida. Sem área, ou com área ainda sem espaço: o padrão."""
        ...
