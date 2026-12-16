"""Rotas do caderno de erros, para a PWA (ADR 0054). Só traduzem a chamada e a resposta."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.entrada.tentativa import TentativaOut, tentativa_out
from estudos.pratica.aplicacao.tentativas import (
    ConfirmarTentativas,
    ConsultarTentativas,
    CorrigirTentativa,
    DescartarTentativa,
    RestaurarTentativa,
)
from estudos.pratica.contratos.tentativa import TentativaId, TipoDeErro


class CasosDeUsoDeTentativas(Protocol):
    def consultar_tentativas(self) -> ConsultarTentativas: ...

    def corrigir_tentativa(self) -> CorrigirTentativa: ...

    def confirmar_tentativas(self) -> ConfirmarTentativas: ...

    def descartar_tentativa(self) -> DescartarTentativa: ...

    def restaurar_tentativa(self) -> RestaurarTentativa: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeTentativas]]


class CorrecaoDeTentativaIn(BaseModel):
    conceito_id: UUID
    acertou: bool
    tipo_de_erro: TipoDeErro | None = None


class ConfirmacaoIn(BaseModel):
    tentativa_ids: list[UUID] = Field(min_length=1)
    """As que ele viu na tela: o que chegar depois não é confirmado junto."""


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Prática"])

    @router.get("/tentativas")
    def consultar_tentativas() -> list[TentativaOut]:
        """As que esperam confirmação, depois as confirmadas e, no fim, as descartadas."""
        with transacao() as casos:
            caderno = casos.consultar_tentativas().executar()
        return [
            tentativa_out(t)
            for t in (*caderno.propostas, *caderno.confirmadas, *caderno.descartadas)
        ]

    @router.post("/tentativas/confirmar", status_code=204)
    def confirmar_tentativas(pedido: ConfirmacaoIn) -> None:
        with transacao() as casos:
            casos.confirmar_tentativas().executar([TentativaId(i) for i in pedido.tentativa_ids])

    @router.put("/tentativas/{tentativa_id}", status_code=204)
    def corrigir_tentativa(tentativa_id: UUID, correcao: CorrecaoDeTentativaIn) -> None:
        with transacao() as casos:
            casos.corrigir_tentativa().executar(
                tentativa_id=TentativaId(tentativa_id),
                conceito_id=ConceitoId(correcao.conceito_id),
                acertou=correcao.acertou,
                tipo_de_erro=correcao.tipo_de_erro,
            )

    @router.post("/tentativas/{tentativa_id}/descartar", status_code=204)
    def descartar_tentativa(tentativa_id: UUID) -> None:
        """Tira do caderno e guarda; a que já contava deixa de contar."""
        with transacao() as casos:
            casos.descartar_tentativa().executar(tentativa_id=TentativaId(tentativa_id))

    @router.post("/tentativas/{tentativa_id}/restaurar", status_code=204)
    def restaurar_tentativa(tentativa_id: UUID) -> None:
        with transacao() as casos:
            casos.restaurar_tentativa().executar(tentativa_id=TentativaId(tentativa_id))

    return router
