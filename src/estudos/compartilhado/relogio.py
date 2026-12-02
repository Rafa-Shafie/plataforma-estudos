"""Porta Relogio: único jeito de o núcleo saber que horas são (ADR 0004)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


class Relogio(Protocol):
    """Fornece o instante atual, com fuso. Os testes injetam um relógio fixo."""

    def agora(self) -> datetime: ...
