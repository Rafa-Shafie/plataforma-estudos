"""Base dos eventos e porta de publicação (ADR 0005)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, kw_only=True)
class EventoDeDominio:
    """Algo que aconteceu e que outros contextos podem querer saber."""

    ocorreu_em: datetime


class PublicadorDeEventos(Protocol):
    """Entrega eventos aos interessados. Na F1 é em processo; depois, via outbox (ADR 0006)."""

    def publicar(self, eventos: Sequence[EventoDeDominio]) -> None: ...
