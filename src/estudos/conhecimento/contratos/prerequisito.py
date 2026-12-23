"""O que outros contextos podem saber sobre as ligações entre conceitos (ADR 0062)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from estudos.conhecimento.contratos.conceito import ConceitoId


@dataclass(frozen=True)
class LigacaoDePrerequisito:
    """`conceito_id` precisa de `prerequisito_id`."""

    conceito_id: ConceitoId
    prerequisito_id: ConceitoId


class ConsultaDePrerequisitos(Protocol):
    def ativas(self) -> Sequence[LigacaoDePrerequisito]:
        """As ligações que valem: sem as tiradas e sem as de conceito descartado."""
        ...
