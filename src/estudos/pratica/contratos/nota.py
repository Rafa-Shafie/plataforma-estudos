"""A nota que o Rafael dá a uma revisão (ADR 0018)."""

from __future__ import annotations

from enum import StrEnum


class Nota(StrEnum):
    """Quatro notas, na ordem do pior para o melhor desempenho de recuperação."""

    ERREI = "errei"
    DIFICIL = "dificil"
    BOM = "bom"
    FACIL = "facil"
