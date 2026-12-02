"""Porta GeradorDeIds: único jeito de o núcleo obter um identificador novo (ADR 0004)."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID


class GeradorDeIds(Protocol):
    """Devolve um UUID novo a cada chamada. Os testes usam uma sequência previsível."""

    def novo(self) -> UUID: ...
