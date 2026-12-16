"""O diário de dúvidas no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.saida.modelos import DuvidaRegistro
from estudos.pratica.dominio.duvida import DeOnde, Duvida, DuvidaId, OrigemDaDuvida

# Número do cadeado do Postgres que protege o registro no diário (os outros são 001 a 003).
_CADEADO_DO_DIARIO = 7_242_004


class RepositorioDeDuvidasPostgres:
    """Cumpre a porta `RepositorioDeDuvidas`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def travar(self) -> None:
        self._sessao.execute(select(func.pg_advisory_xact_lock(_CADEADO_DO_DIARIO)))

    def obter(self, duvida_id: DuvidaId) -> Duvida | None:
        registro = self._sessao.get(DuvidaRegistro, duvida_id)
        return None if registro is None else _para_dominio(registro)

    def salvar(self, duvida: Duvida) -> None:
        self._sessao.merge(
            DuvidaRegistro(
                id=duvida.id,
                pergunta=duvida.pergunta,
                origem=duvida.origem.tipo.value,
                origem_detalhe=duvida.origem.detalhe,
                conceito_id=duvida.conceito_id,
                registrada_em=duvida.registrada_em,
                resolvida_em=duvida.resolvida_em,
                entendimento=duvida.entendimento,
                descartada_em=duvida.descartada_em,
            )
        )
        self._sessao.flush()

    def listar(self) -> Sequence[Duvida]:
        consulta = select(DuvidaRegistro).order_by(DuvidaRegistro.registrada_em, DuvidaRegistro.id)
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]


def _para_dominio(registro: DuvidaRegistro) -> Duvida:
    return Duvida(
        id=DuvidaId(registro.id),
        pergunta=registro.pergunta,
        origem=DeOnde(OrigemDaDuvida(registro.origem), registro.origem_detalhe),
        registrada_em=registro.registrada_em,
        conceito_id=None if registro.conceito_id is None else ConceitoId(registro.conceito_id),
        resolvida_em=registro.resolvida_em,
        entendimento=registro.entendimento,
        descartada_em=registro.descartada_em,
    )
