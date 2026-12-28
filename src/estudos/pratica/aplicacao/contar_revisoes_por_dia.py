"""Caso de uso: quantas revisões houve em cada dia de estudo, para o Painel (ADR 0066).

Só a contagem. Revisão desfeita não conta, porque o repositório não a devolve (ADR 0032).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime

from estudos.compartilhado.periodo import Periodo, PeriodoInvalido
from estudos.compartilhado.relogio import Relogio
from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from estudos.pratica.dominio.parametros import ParametrosDeRevisao

MAXIMO_DE_DIAS_POR_PEDIDO = 62


@dataclass(frozen=True)
class RevisoesDoDia:
    dia: date
    revisoes: int


@dataclass(frozen=True)
class ContagemPorDia:
    gerado_em: datetime
    fuso: str
    historico_desde: date | None
    """O primeiro dia com alguma revisão. Antes dele não há dado, o que não é o mesmo que zero."""
    dias: tuple[RevisoesDoDia, ...]


class ContarRevisoesPorDia:
    def __init__(
        self,
        *,
        revisoes: RepositorioDeRevisoes,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._revisoes = revisoes
        self._relogio = relogio
        self._parametros = parametros

    def executar(self, *, de: date, ate: date) -> ContagemPorDia:
        pedido = Periodo(de, ate)
        if (pedido.ate - pedido.de).days >= MAXIMO_DE_DIAS_POR_PEDIDO:
            raise PeriodoInvalido(f"O período tem no máximo {MAXIMO_DE_DIAS_POR_PEDIDO} dias.")

        agora = self._relogio.agora()
        desde = self._revisoes.primeiro_dia_de_estudo()
        return ContagemPorDia(
            gerado_em=agora.astimezone(self._parametros.fuso),
            fuso=str(self._parametros.fuso),
            historico_desde=desde,
            dias=() if desde is None else self._contar(pedido, desde, agora),
        )

    def _contar(self, pedido: Periodo, desde: date, agora: datetime) -> tuple[RevisoesDoDia, ...]:
        inicio = max(pedido.de, desde)
        fim = min(pedido.ate, self._parametros.dia_de_estudo(agora))
        if inicio > fim:
            return ()
        periodo = Periodo(inicio, fim)
        contagem = Counter(
            revisao.dia_de_estudo
            for revisao in self._revisoes.listar_no_periodo(de=inicio, ate=fim)
        )
        return tuple(RevisoesDoDia(dia, contagem[dia]) for dia in periodo.dias())
