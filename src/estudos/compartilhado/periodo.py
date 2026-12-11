"""Um intervalo de dias de estudo, como as consultas de leitura pedem (ADR 0043)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Self

from estudos.compartilhado.erros import ErroDeDominio

DIAS_PADRAO = 7
MAXIMO_DE_DIAS = 366


class PeriodoInvalido(ErroDeDominio):
    """O período pedido está invertido ou é longo demais."""


@dataclass(frozen=True)
class Periodo:
    """Do primeiro ao último dia, os dois incluídos."""

    de: date
    ate: date

    def __post_init__(self) -> None:
        if self.de > self.ate:
            raise PeriodoInvalido("O período começa depois de terminar.")
        if (self.ate - self.de).days >= MAXIMO_DE_DIAS:
            raise PeriodoInvalido(f"O período tem no máximo {MAXIMO_DE_DIAS} dias.")

    @classmethod
    def pedido(cls, de: date | None, ate: date | None, *, hoje: date) -> Self:
        """Sem `ate`, termina hoje; sem `de`, são os últimos 7 dias."""
        fim = ate or hoje
        return cls(de or fim - timedelta(days=DIAS_PADRAO - 1), fim)

    def dias(self) -> Iterator[date]:
        for passo in range((self.ate - self.de).days + 1):
            yield self.de + timedelta(days=passo)
