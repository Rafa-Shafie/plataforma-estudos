"""Parâmetros da revisão: configuração do Rafael, não constantes do código (ADR 0018)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, tzinfo

from estudos.pratica.dominio.dia_de_estudo import dia_de_estudo, fim_do_dia_de_estudo
from estudos.pratica.dominio.erros import ParametrosDeRevisaoInvalidos


@dataclass(frozen=True)
class ParametrosDeRevisao:
    limite_de_novos_por_dia: int
    fuso: tzinfo
    virada_do_dia: time

    def __post_init__(self) -> None:
        if self.limite_de_novos_por_dia < 0:
            raise ParametrosDeRevisaoInvalidos("O limite de cards novos não pode ser negativo.")
        if self.virada_do_dia.tzinfo is not None:
            raise ParametrosDeRevisaoInvalidos("A hora de virada do dia não leva fuso próprio.")

    def dia_de_estudo(self, instante: datetime) -> date:
        return dia_de_estudo(instante, fuso=self.fuso, virada=self.virada_do_dia)

    def fim_do_dia_de_estudo(self, instante: datetime) -> datetime:
        return fim_do_dia_de_estudo(instante, fuso=self.fuso, virada=self.virada_do_dia)
