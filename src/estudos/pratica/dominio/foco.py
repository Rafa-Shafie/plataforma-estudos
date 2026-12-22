"""O foco: as áreas de onde saem os cards novos do momento (ADR 0059)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Foco:
    """Vazio, não muda nada: todas as áreas valem. A área é comparada como está escrita."""

    areas: frozenset[str] = frozenset()

    @property
    def ligado(self) -> bool:
        return bool(self.areas)

    def inclui(self, area: str | None) -> bool:
        return not self.areas or area in self.areas
