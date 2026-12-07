"""Caso de uso: listar os conceitos numa situação (ex.: os propostos, para a tela de aprovação)."""

from __future__ import annotations

from dataclasses import dataclass

from estudos.conhecimento.aplicacao.portas import RepositorioDeConceitos
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)


@dataclass(frozen=True)
class ConceitoListado:
    conceito_id: ConceitoId
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao
    nivel: NivelDoConceito | None = None


class ListarConceitos:
    def __init__(self, *, conceitos: RepositorioDeConceitos) -> None:
        self._conceitos = conceitos

    def executar(self, *, situacao: SituacaoDeAprovacao) -> tuple[ConceitoListado, ...]:
        return tuple(
            ConceitoListado(
                conceito_id=conceito.id,
                nome=conceito.nome,
                area=conceito.area,
                situacao=conceito.situacao,
                nivel=conceito.nivel,
            )
            for conceito in self._conceitos.listar(situacao=situacao)
        )
