"""Repositório de conceitos no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.modelos import ConceitoRegistro
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.conceito import Conceito

# Número do cadeado do Postgres que protege a criação de conceitos (ADR 0042).
_CADEADO_DE_CONCEITOS = 7_242_001


class RepositorioDeConceitosPostgres:
    """Cumpre a porta `RepositorioDeConceitos`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def obter(self, conceito_id: ConceitoId) -> Conceito | None:
        registro = self._sessao.get(ConceitoRegistro, conceito_id)
        return None if registro is None else _para_dominio(registro)

    def obter_varios(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Conceito]:
        if not conceito_ids:
            return []
        consulta = select(ConceitoRegistro).where(ConceitoRegistro.id.in_(list(conceito_ids)))
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def listar(self, *, situacao: SituacaoDeAprovacao) -> Sequence[Conceito]:
        consulta = select(ConceitoRegistro).where(ConceitoRegistro.situacao == situacao.value)
        conceitos = [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]
        # A ordem é feita aqui, e não no banco, para não depender da collation do Postgres:
        # o fake e o banco precisam ordenar igual (contrato dos repositórios).
        return sorted(conceitos, key=lambda conceito: (conceito.nome.casefold(), conceito.id))

    def travar_propostas(self) -> None:
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DE_CONCEITOS)))

    def salvar(self, conceito: Conceito) -> None:
        self._sessao.merge(
            ConceitoRegistro(
                id=conceito.id,
                nome=conceito.nome,
                area=conceito.area,
                situacao=conceito.situacao.value,
                nivel=None if conceito.nivel is None else conceito.nivel.value,
            )
        )
        self._sessao.flush()


def _para_dominio(registro: ConceitoRegistro) -> Conceito:
    return Conceito(
        id=ConceitoId(registro.id),
        nome=registro.nome,
        area=registro.area,
        situacao=SituacaoDeAprovacao(registro.situacao),
        nivel=None if registro.nivel is None else NivelDoConceito(registro.nivel),
    )
