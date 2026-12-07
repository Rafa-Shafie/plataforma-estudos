"""Implementação, em Conhecimento, da consulta que os outros contextos usam."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ResumoDeConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.busca import combina
from estudos.conhecimento.dominio.conceito import Conceito


class ConsultaDeConceitosPeloRepositorio:
    """Cumpre `ConsultaDeConceitos` (contratos) lendo o repositório do próprio contexto."""

    def __init__(self, *, conceitos: RepositorioDeConceitos) -> None:
        self._conceitos = conceitos

    def situacao_do(self, conceito_id: ConceitoId) -> SituacaoDeAprovacao | None:
        conceito = self._conceitos.obter(conceito_id)
        return None if conceito is None else conceito.situacao

    def resumos(
        self, conceito_ids: Collection[ConceitoId]
    ) -> Mapping[ConceitoId, ResumoDeConceito]:
        if not conceito_ids:
            return {}
        return {
            conceito.id: _resumo(conceito)
            for conceito in self._conceitos.obter_varios(conceito_ids)
        }

    def propostos(self) -> Sequence[ResumoDeConceito]:
        return [
            _resumo(conceito)
            for conceito in self._conceitos.listar(situacao=SituacaoDeAprovacao.PROPOSTO)
        ]

    def buscar(self, termo: str) -> Sequence[ResumoDeConceito]:
        # Filtra em memória: são os conceitos de uma pessoa só, e assim o fake e o banco
        # buscam igual, sem depender de extensão ou collation do Postgres.
        encontrados = [
            conceito
            for situacao in (SituacaoDeAprovacao.PROPOSTO, SituacaoDeAprovacao.APROVADO)
            for conceito in self._conceitos.listar(situacao=situacao)
            if combina(conceito, termo)
        ]
        encontrados.sort(key=lambda conceito: (conceito.nome.casefold(), conceito.id))
        return [_resumo(conceito) for conceito in encontrados]


def _resumo(conceito: Conceito) -> ResumoDeConceito:
    return ResumoDeConceito(
        conceito_id=conceito.id,
        nome=conceito.nome,
        area=conceito.area,
        situacao=conceito.situacao,
        nivel=conceito.nivel,
    )
