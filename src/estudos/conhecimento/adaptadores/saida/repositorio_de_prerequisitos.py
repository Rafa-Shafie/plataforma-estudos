"""Pré-requisitos no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from estudos.conhecimento.adaptadores.saida.modelos import PrerequisitoRegistro
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.dominio.prerequisito import Prerequisito

# Número do cadeado do Postgres que protege a conferência de ciclo (os outros vão de 001 a 007).
_CADEADO_DOS_PREREQUISITOS = 7_242_008


class RepositorioDePrerequisitosPostgres:
    """Cumpre a porta `RepositorioDePrerequisitos`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def travar(self) -> None:
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DOS_PREREQUISITOS)))

    def obter(self, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> Prerequisito | None:
        registro = self._sessao.get(PrerequisitoRegistro, (conceito_id, prerequisito_id))
        return None if registro is None else _para_dominio(registro)

    def salvar(self, prerequisito: Prerequisito) -> None:
        self._sessao.merge(
            PrerequisitoRegistro(
                conceito_id=prerequisito.conceito_id,
                prerequisito_id=prerequisito.prerequisito_id,
                removido=prerequisito.removido,
            )
        )
        self._sessao.flush()

    def listar(self) -> Sequence[Prerequisito]:
        consulta = select(PrerequisitoRegistro).order_by(
            PrerequisitoRegistro.conceito_id, PrerequisitoRegistro.prerequisito_id
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]


def _para_dominio(registro: PrerequisitoRegistro) -> Prerequisito:
    return Prerequisito(
        conceito_id=ConceitoId(registro.conceito_id),
        prerequisito_id=ConceitoId(registro.prerequisito_id),
        removido=registro.removido,
    )
