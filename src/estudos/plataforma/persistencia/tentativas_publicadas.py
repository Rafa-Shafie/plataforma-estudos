"""Lê do outbox os eventos de tentativa, para o modelo de leitura de Avaliação (ADR 0054)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from estudos.avaliacao.aplicacao.portas import TentativaPublicada
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.plataforma.persistencia.outbox import (
    NOMES_DAS_TENTATIVAS_ANULADAS,
    NOMES_DAS_TENTATIVAS_CONFIRMADAS,
    OutboxRegistro,
)
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import TentativaAnulada, TentativaConfirmada
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro


class TentativasPublicadasNoOutbox:
    """Cumpre a porta `TentativasPublicadas` de Avaliação."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def a_partir_de(self, posicao: int) -> Sequence[TentativaPublicada]:
        nomes = NOMES_DAS_TENTATIVAS_CONFIRMADAS + NOMES_DAS_TENTATIVAS_ANULADAS
        consulta = (
            select(OutboxRegistro)
            .where(OutboxRegistro.id > posicao, OutboxRegistro.tipo.in_(nomes))
            .order_by(OutboxRegistro.id)
        )
        return [
            TentativaPublicada(posicao=registro.id, evento=_evento(registro.tipo, registro.dados))
            for registro in self._sessao.scalars(consulta)
        ]


def _evento(tipo: str, dados: Mapping[str, Any]) -> TentativaConfirmada | TentativaAnulada:
    ocorreu_em = datetime.fromisoformat(dados["ocorreu_em"])
    tentativa_id = TentativaId(UUID(dados["tentativa_id"]))
    conceito_id = ConceitoId(UUID(dados["conceito_id"]))
    if tipo in NOMES_DAS_TENTATIVAS_ANULADAS:
        return TentativaAnulada(
            ocorreu_em=ocorreu_em, tentativa_id=tentativa_id, conceito_id=conceito_id
        )
    erro = dados["tipo_de_erro"]
    confianca = dados["confianca"]
    return TentativaConfirmada(
        ocorreu_em=ocorreu_em,
        tentativa_id=tentativa_id,
        conceito_id=conceito_id,
        fonte=Fonte(dados["fonte"]),
        acertou=dados["acertou"],
        tipo_de_erro=None if erro is None else TipoDeErro(erro),
        confianca=None if confianca is None else Confianca(confianca),
        feita_em=date.fromisoformat(dados["feita_em"]),
    )
