"""O foco: de onde saem os cards novos do momento (ADR 0059 e ADR 0061)."""

from __future__ import annotations

from dataclasses import dataclass

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.curriculo.contratos.curso import CursoId


@dataclass(frozen=True)
class Foco:
    """O que o Rafael marcou. A área é comparada como está escrita."""

    areas: frozenset[str] = frozenset()
    cursos: frozenset[CursoId] = frozenset()


@dataclass(frozen=True)
class FocoDoMomento:
    """O foco já com os conceitos dos cursos. Desligado, não muda nada: tudo vale."""

    areas: frozenset[str] = frozenset()
    conceitos: frozenset[ConceitoId] = frozenset()
    ligado: bool = False
    curso_vazio: bool = False
    """Há curso em foco ainda sem conceito ligado: ele não traz card novo nenhum."""

    def inclui(self, conceito_id: ConceitoId, area: str | None) -> bool:
        return not self.ligado or area in self.areas or conceito_id in self.conceitos
