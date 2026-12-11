"""Caso de uso: os despejos de um período, sem o texto (ADR 0043)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from estudos.compartilhado.pagina import ITENS_POR_PAGINA, Pagina, paginar
from estudos.compartilhado.periodo import Periodo
from estudos.compartilhado.relogio import Relogio
from estudos.ingestao.aplicacao.portas import CalendarioDeEstudo, RepositorioDeDespejos
from estudos.ingestao.contratos.despejo import DespejoId


@dataclass(frozen=True)
class DespejoFeito:
    despejo_id: DespejoId
    dia_de_estudo: date
    registrado_em: datetime
    conceitos: int
    """Conceitos novos que saíram dele."""
    cards: int


@dataclass(frozen=True)
class DespejosDoPeriodo:
    gerado_em: datetime
    periodo: Periodo
    despejos: Pagina[DespejoFeito]


class ListarDespejos:
    def __init__(
        self,
        *,
        despejos: RepositorioDeDespejos,
        calendario: CalendarioDeEstudo,
        relogio: Relogio,
    ) -> None:
        self._despejos = despejos
        self._calendario = calendario
        self._relogio = relogio

    def executar(
        self,
        *,
        de: date | None = None,
        ate: date | None = None,
        pagina: int = 1,
        por_pagina: int = ITENS_POR_PAGINA,
    ) -> DespejosDoPeriodo:
        agora = self._relogio.agora()
        periodo = Periodo.pedido(de, ate, hoje=self._calendario.dia_de_estudo(agora))
        feitos = [
            DespejoFeito(
                despejo_id=despejo.id,
                dia_de_estudo=despejo.dia_de_estudo,
                registrado_em=despejo.registrado_em.astimezone(self._calendario.fuso),
                conceitos=len(despejo.conceito_ids),
                cards=len(despejo.card_ids),
            )
            for despejo in self._despejos.listar_no_periodo(de=periodo.de, ate=periodo.ate)
        ]
        return DespejosDoPeriodo(
            gerado_em=agora.astimezone(self._calendario.fuso),
            periodo=periodo,
            despejos=paginar(feitos, numero=pagina, por_pagina=por_pagina),
        )
