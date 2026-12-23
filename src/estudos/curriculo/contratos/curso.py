"""Identificadores publicados pelo Currículo (ADR 0005)."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import NewType, Protocol
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId

CursoId = NewType("CursoId", UUID)
ModuloId = NewType("ModuloId", UUID)
MaterialId = NewType("MaterialId", UUID)


@dataclass(frozen=True)
class CursoNoFoco:
    """Um curso que pode estar em foco, com os conceitos ligados aos módulos dele."""

    curso_id: CursoId
    nome: str
    conceito_ids: frozenset[ConceitoId]


class ConsultaDeCursos(Protocol):
    """Consulta que o Currículo oferece aos outros contextos (ADR 0061)."""

    def para_o_foco(self, curso_ids: Collection[CursoId]) -> Mapping[CursoId, CursoNoFoco]:
        """Dos pedidos, os que podem ter foco. Removido ou "só acompanhar" fica de fora."""
        ...
