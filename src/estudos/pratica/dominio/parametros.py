"""Parâmetros da revisão: configuração do Rafael, não constantes do código (ADR 0018)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, tzinfo

from estudos.pratica.dominio.dia_de_estudo import dia_de_estudo, fim_do_dia_de_estudo
from estudos.pratica.dominio.erros import ParametrosDeRevisaoInvalidos


@dataclass(frozen=True)
class ParametrosDeRevisao:
    meta_de_novos_por_dia: int
    fuso: tzinfo
    virada_do_dia: time

    def __post_init__(self) -> None:
        if self.meta_de_novos_por_dia < 0:
            raise ParametrosDeRevisaoInvalidos("A meta de cards novos não pode ser negativa.")
        if self.virada_do_dia.tzinfo is not None:
            raise ParametrosDeRevisaoInvalidos("A hora de virada do dia não leva fuso próprio.")

    def novos_da_sessao(self, *, iniciados_hoje: int, continuar: bool = False) -> int:
        """Quantos cards novos a sessão traz (ADR 0048).

        Até a meta, os que faltam. Cumprida a meta, um por vez se o Rafael quiser continuar.
        """
        faltam = max(0, self.meta_de_novos_por_dia - iniciados_hoje)
        if faltam == 0 and continuar:
            return 1
        return faltam

    def dia_de_estudo(self, instante: datetime) -> date:
        return dia_de_estudo(instante, fuso=self.fuso, virada=self.virada_do_dia)

    def fim_do_dia_de_estudo(self, instante: datetime) -> datetime:
        return fim_do_dia_de_estudo(instante, fuso=self.fuso, virada=self.virada_do_dia)
