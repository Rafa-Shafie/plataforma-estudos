"""Repositório de revisões no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from estudos.pratica.adaptadores.saida.modelos import RevisaoRegistro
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
