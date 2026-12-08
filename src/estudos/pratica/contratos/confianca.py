"""A confiança que o Rafael marca antes de revelar a resposta (ADR 0037)."""

from __future__ import annotations

from enum import StrEnum


class Confianca(StrEnum):
    """Quatro graus, do menos ao mais seguro. É opcional: pular deixa a revisão sem ela."""

    CHUTANDO = "chutando"
    TALVEZ = "talvez"
    SEGURO = "seguro"
    CERTEZA = "certeza"
