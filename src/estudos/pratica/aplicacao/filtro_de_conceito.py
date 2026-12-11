"""O filtro por área e por conceito das consultas de leitura (ADR 0043)."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from estudos.conhecimento.contratos.conceito import ConceitoId, ResumoDeConceito


@dataclass(frozen=True)
class FiltroDeConceito:
    area: str | None = None
    """Parte do nome da área, sem diferenciar acento nem maiúscula."""
    conceito_id: ConceitoId | None = None

    def aceita(self, conceito_id: ConceitoId, resumo: ResumoDeConceito | None) -> bool:
        if self.conceito_id is not None and conceito_id != self.conceito_id:
            return False
        if not self.area:
            return True
        if resumo is None or resumo.area is None:
            return False
        return normalizar(self.area) in normalizar(resumo.area)


def normalizar(texto: str) -> str:
    """Sem acento, sem maiúscula e com um espaço só: para comparar e ordenar nomes."""
    sem_acento = "".join(
        letra for letra in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(letra)
    )
    return " ".join(sem_acento.casefold().split())
