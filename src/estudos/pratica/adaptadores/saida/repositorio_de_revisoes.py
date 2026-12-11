"""Repositório de revisões no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.saida.modelos import RevisaoRegistro
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.revisao import Revisao


class RepositorioDeRevisoesPostgres:
    """Cumpre a porta `RepositorioDeRevisoes`. Só acrescenta: a revisão nunca é alterada."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def registrar(self, revisao: Revisao) -> None:
        self._sessao.add(
            RevisaoRegistro(
                id=revisao.id,
                card_id=revisao.card_id,
                conceito_id=revisao.conceito_id,
                nota=revisao.nota.value,
                revisada_em=revisao.revisada_em,
                dia_de_estudo=revisao.dia_de_estudo,
                era_nova=revisao.era_nova,
                confianca=None if revisao.confianca is None else revisao.confianca.value,
            )
        )
        self._sessao.flush()

    def contar_novas_no_dia(self, dia_de_estudo: date) -> int:
        consulta = (
            select(func.count())
            .select_from(RevisaoRegistro)
            .where(
                RevisaoRegistro.era_nova.is_(True),
                RevisaoRegistro.dia_de_estudo == dia_de_estudo,
            )
        )
        return self._sessao.execute(consulta).scalar_one()

    def listar_no_periodo(self, *, de: date, ate: date) -> Sequence[Revisao]:
        consulta = (
            select(RevisaoRegistro)
            .where(RevisaoRegistro.dia_de_estudo.between(de, ate))
            .order_by(RevisaoRegistro.revisada_em, RevisaoRegistro.id)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def primeiro_dia_de_estudo(self) -> date | None:
        return self._sessao.execute(select(func.min(RevisaoRegistro.dia_de_estudo))).scalar_one()


def _para_dominio(registro: RevisaoRegistro) -> Revisao:
    return Revisao(
        id=RevisaoId(registro.id),
        card_id=CardId(registro.card_id),
        conceito_id=ConceitoId(registro.conceito_id),
        nota=Nota(registro.nota),
        revisada_em=registro.revisada_em,
        dia_de_estudo=registro.dia_de_estudo,
        era_nova=registro.era_nova,
        confianca=None if registro.confianca is None else Confianca(registro.confianca),
    )
