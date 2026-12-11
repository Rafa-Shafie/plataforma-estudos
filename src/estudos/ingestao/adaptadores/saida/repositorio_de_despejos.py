"""Repositório de despejos no Postgres. Não faz commit: a transação é de quem chama."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.ingestao.adaptadores.saida.modelos import (
    DespejoRegistro,
    PropostaDoDespejoRegistro,
)
from estudos.ingestao.contratos.despejo import DespejoId
from estudos.ingestao.dominio.despejo import Despejo
from estudos.pratica.contratos.card import CardId

_CONCEITO = "conceito"
_CARD = "card"


class RepositorioDeDespejosPostgres:
    """Cumpre a porta `RepositorioDeDespejos`."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def salvar(self, despejo: Despejo) -> None:
        self._sessao.add(
            DespejoRegistro(
                id=despejo.id,
                texto=despejo.texto,
                impressao=despejo.impressao,
                dia_de_estudo=despejo.dia_de_estudo,
                registrado_em=despejo.registrado_em,
            )
        )
        # O despejo entra antes das ligações: elas apontam para ele.
        self._sessao.flush()
        for tipo, ids in ((_CONCEITO, despejo.conceito_ids), (_CARD, despejo.card_ids)):
            self._sessao.add_all(
                PropostaDoDespejoRegistro(
                    despejo_id=despejo.id, tipo=tipo, proposta_id=proposta_id, ordem=ordem
                )
                for ordem, proposta_id in enumerate(ids)
            )
        self._sessao.flush()

    def obter_do_dia(self, *, dia_de_estudo: date, impressao: str) -> Despejo | None:
        registro = self._sessao.scalars(
            select(DespejoRegistro).where(
                DespejoRegistro.dia_de_estudo == dia_de_estudo,
                DespejoRegistro.impressao == impressao,
            )
        ).first()
        if registro is None:
            return None
        return self._montar(registro)

    def listar_no_periodo(self, *, de: date, ate: date) -> Sequence[Despejo]:
        registros = self._sessao.scalars(
            select(DespejoRegistro)
            .where(DespejoRegistro.dia_de_estudo.between(de, ate))
            .order_by(DespejoRegistro.registrado_em, DespejoRegistro.id)
        ).all()
        return [self._montar(registro) for registro in registros]

    def listar_dos_cards(self, card_ids: Collection[CardId]) -> Sequence[Despejo]:
        com_algum = select(PropostaDoDespejoRegistro.despejo_id).where(
            PropostaDoDespejoRegistro.tipo == _CARD,
            PropostaDoDespejoRegistro.proposta_id.in_(list(card_ids)),
        )
        registros = self._sessao.scalars(
            select(DespejoRegistro)
            .where(DespejoRegistro.id.in_(com_algum))
            .order_by(DespejoRegistro.registrado_em, DespejoRegistro.id)
        ).all()
        return [self._montar(registro) for registro in registros]

    def _montar(self, registro: DespejoRegistro) -> Despejo:
        propostas = self._sessao.scalars(
            select(PropostaDoDespejoRegistro)
            .where(PropostaDoDespejoRegistro.despejo_id == registro.id)
            .order_by(PropostaDoDespejoRegistro.ordem)
        ).all()
        return Despejo(
            id=DespejoId(registro.id),
            texto=registro.texto,
            dia_de_estudo=registro.dia_de_estudo,
            registrado_em=registro.registrado_em,
            conceito_ids=tuple(ConceitoId(p.proposta_id) for p in propostas if p.tipo == _CONCEITO),
            card_ids=tuple(CardId(p.proposta_id) for p in propostas if p.tipo == _CARD),
        )
