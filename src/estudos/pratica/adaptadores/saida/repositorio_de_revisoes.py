"""Repositório de revisões no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.saida.modelos import RevisaoRegistro
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.revisao import AgendaAnterior, Revisao


class RepositorioDeRevisoesPostgres:
    """Cumpre a porta `RepositorioDeRevisoes`. Só acrescenta; anular só preenche `anulada_em`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def registrar(self, revisao: Revisao) -> None:
        anterior = revisao.agenda_anterior
        agenda = None if anterior is None else anterior.agenda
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
                agenda_anterior_guardada=anterior is not None,
                agenda_anterior_vence_em=None if agenda is None else agenda.vence_em,
                agenda_anterior_por_dia=None if agenda is None else agenda.por_dia,
                agenda_anterior_dados=None if agenda is None else agenda.dados_do_algoritmo,
                anulada_em=revisao.anulada_em,
                aquecimento=revisao.aquecimento,
            )
        )
        self._sessao.flush()

    def obter(self, revisao_id: RevisaoId) -> Revisao | None:
        registro = self._sessao.get(RevisaoRegistro, revisao_id)
        return None if registro is None else _para_dominio(registro)

    def ultima_valida(self) -> Revisao | None:
        consulta = (
            select(RevisaoRegistro)
            .where(RevisaoRegistro.anulada_em.is_(None))
            .order_by(RevisaoRegistro.revisada_em.desc(), RevisaoRegistro.id.desc())
            .limit(1)
        )
        registro = self._sessao.scalars(consulta).first()
        return None if registro is None else _para_dominio(registro)

    def anular(self, revisao: Revisao) -> None:
        self._sessao.execute(
            update(RevisaoRegistro)
            .where(RevisaoRegistro.id == revisao.id)
            .values(anulada_em=revisao.anulada_em)
        )
        self._sessao.flush()

    def contar_aquecimentos_no_dia(self, dia_de_estudo: date) -> int:
        consulta = (
            select(func.count())
            .select_from(RevisaoRegistro)
            .where(
                RevisaoRegistro.aquecimento.is_(True),
                RevisaoRegistro.dia_de_estudo == dia_de_estudo,
                RevisaoRegistro.anulada_em.is_(None),
            )
        )
        return self._sessao.execute(consulta).scalar_one()

    def ultimas_dos_conceitos(self, conceito_ids: Collection[ConceitoId]) -> Sequence[Revisao]:
        consulta = (
            select(RevisaoRegistro)
            .where(
                RevisaoRegistro.conceito_id.in_(list(conceito_ids)),
                RevisaoRegistro.anulada_em.is_(None),
            )
            .distinct(RevisaoRegistro.card_id)
            .order_by(
                RevisaoRegistro.card_id,
                RevisaoRegistro.revisada_em.desc(),
                RevisaoRegistro.id.desc(),
            )
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def contar_novas_no_dia(self, dia_de_estudo: date) -> int:
        consulta = (
            select(func.count())
            .select_from(RevisaoRegistro)
            .where(
                RevisaoRegistro.era_nova.is_(True),
                RevisaoRegistro.dia_de_estudo == dia_de_estudo,
                RevisaoRegistro.anulada_em.is_(None),
            )
        )
        return self._sessao.execute(consulta).scalar_one()

    def listar_no_periodo(self, *, de: date, ate: date) -> Sequence[Revisao]:
        consulta = (
            select(RevisaoRegistro)
            .where(
                RevisaoRegistro.dia_de_estudo.between(de, ate),
                RevisaoRegistro.anulada_em.is_(None),
            )
            .order_by(RevisaoRegistro.revisada_em, RevisaoRegistro.id)
        )
        return [_para_dominio(registro) for registro in self._sessao.scalars(consulta)]

    def primeiro_dia_de_estudo(self) -> date | None:
        consulta = select(func.min(RevisaoRegistro.dia_de_estudo)).where(
            RevisaoRegistro.anulada_em.is_(None)
        )
        return self._sessao.execute(consulta).scalar_one()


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
        agenda_anterior=_agenda_anterior(registro),
        anulada_em=registro.anulada_em,
        aquecimento=registro.aquecimento,
    )


def _agenda_anterior(registro: RevisaoRegistro) -> AgendaAnterior | None:
    if not registro.agenda_anterior_guardada:
        return None
    if registro.agenda_anterior_vence_em is None:
        return AgendaAnterior(None)
    assert registro.agenda_anterior_por_dia is not None
    assert registro.agenda_anterior_dados is not None
    return AgendaAnterior(
        EstadoDeAgenda(
            vence_em=registro.agenda_anterior_vence_em,
            por_dia=registro.agenda_anterior_por_dia,
            dados_do_algoritmo=registro.agenda_anterior_dados,
        )
    )
