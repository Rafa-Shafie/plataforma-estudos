"""A conferência: o que um segundo modelo disse de um card antes de ele entrar (ADR 0046)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from estudos.compartilhado.instante import exigir_fuso
from estudos.pratica.dominio.erros import ParecerInvalido


class Veredito(StrEnum):
    APROVAR = "aprovar"
    CORRIGIR = "corrigir"
    RETER = "reter"


@dataclass(frozen=True)
class Parecer:
    veredito: Veredito
    motivo: str
    modelo: str
    """O modelo que de fato respondeu, informado por quem o chamou."""
    em: datetime

    def __post_init__(self) -> None:
        exigir_fuso(self.em)
        if not self.modelo.strip():
            raise ParecerInvalido("O parecer precisa dizer qual modelo conferiu.")
        if self.veredito is not Veredito.APROVAR and not self.motivo.strip():
            raise ParecerInvalido("Corrigir ou reter pede o motivo.")
