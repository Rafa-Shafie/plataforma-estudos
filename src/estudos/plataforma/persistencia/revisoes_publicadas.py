"""Lê do outbox os eventos de revisão, para quem mantém modelo de leitura (ADR 0049).

Não mexe em `publicado_em`, que é do consumidor do grafo (F3): cada leitor guarda até onde foi.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from estudos.avaliacao.aplicacao.portas import RevisaoPublicada
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.plataforma.persistencia.outbox import (
    NOMES_DAS_REVISOES,
    NOMES_DAS_REVISOES_DESFEITAS,
    OutboxRegistro,
)
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoDesfeita, RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota


class RevisoesPublicadasNoOutbox:
    """Cumpre a porta `RevisoesPublicadas` de Avaliação."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def a_partir_de(self, posicao: int) -> Sequence[RevisaoPublicada]:
        consulta = (
            select(OutboxRegistro)
            .where(
                OutboxRegistro.id > posicao,
                OutboxRegistro.tipo.in_(NOMES_DAS_REVISOES + NOMES_DAS_REVISOES_DESFEITAS),
            )
            .order_by(OutboxRegistro.id)
        )
        return [
            RevisaoPublicada(posicao=registro.id, evento=_evento(registro.tipo, registro.dados))
            for registro in self._sessao.scalars(consulta)
        ]


def _evento(tipo: str, dados: Mapping[str, Any]) -> RevisaoRegistrada | RevisaoDesfeita:
    if tipo in NOMES_DAS_REVISOES_DESFEITAS:
        return RevisaoDesfeita(
            ocorreu_em=datetime.fromisoformat(dados["ocorreu_em"]),
            revisao_id=RevisaoId(UUID(dados["revisao_id"])),
            card_id=CardId(UUID(dados["card_id"])),
            conceito_id=ConceitoId(UUID(dados["conceito_id"])),
        )
    # A `v1` não tinha a confiança e as anteriores à `v3`, o id da revisão.
    confianca = dados.get("confianca")
    revisao_id = dados.get("revisao_id")
    return RevisaoRegistrada(
        ocorreu_em=datetime.fromisoformat(dados["ocorreu_em"]),
        card_id=CardId(UUID(dados["card_id"])),
        conceito_id=ConceitoId(UUID(dados["conceito_id"])),
        nota=Nota(dados["nota"]),
        dia_de_estudo=date.fromisoformat(dados["dia_de_estudo"]),
        era_nova=dados["era_nova"],
        confianca=None if confianca is None else Confianca(confianca),
        revisao_id=None if revisao_id is None else RevisaoId(UUID(revisao_id)),
    )
