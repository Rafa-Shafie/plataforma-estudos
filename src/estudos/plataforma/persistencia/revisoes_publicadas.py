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
from estudos.plataforma.persistencia.outbox import NOMES_DAS_REVISOES, OutboxRegistro
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota


class RevisoesPublicadasNoOutbox:
    """Cumpre a porta `RevisoesPublicadas` de Avaliação."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def a_partir_de(self, posicao: int) -> Sequence[RevisaoPublicada]:
        consulta = (
            select(OutboxRegistro)
            .where(OutboxRegistro.id > posicao, OutboxRegistro.tipo.in_(NOMES_DAS_REVISOES))
            .order_by(OutboxRegistro.id)
        )
        return [
            RevisaoPublicada(posicao=registro.id, evento=_evento(registro.dados))
            for registro in self._sessao.scalars(consulta)
        ]


def _evento(dados: Mapping[str, Any]) -> RevisaoRegistrada:
    # A `v1` não tinha a confiança.
    confianca = dados.get("confianca")
    return RevisaoRegistrada(
        ocorreu_em=datetime.fromisoformat(dados["ocorreu_em"]),
        card_id=CardId(UUID(dados["card_id"])),
        conceito_id=ConceitoId(UUID(dados["conceito_id"])),
        nota=Nota(dados["nota"]),
        dia_de_estudo=date.fromisoformat(dados["dia_de_estudo"]),
        era_nova=dados["era_nova"],
        confianca=None if confianca is None else Confianca(confianca),
    )
