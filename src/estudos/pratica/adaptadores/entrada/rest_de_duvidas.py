"""Rotas do diário de dúvidas, para a PWA (ADR 0053). Só traduzem a chamada e a resposta."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.entrada.duvida import DuvidaOut, duvida_out
from estudos.pratica.aplicacao.duvidas import (
    ConsultarDuvidas,
    DescartarDuvida,
    DesfechoDaDuvida,
    PedidoDeDuvida,
    ReabrirDuvida,
    RegistrarDuvidas,
    ResolverDuvida,
    RestaurarDuvida,
)
from estudos.pratica.dominio.duvida import DuvidaId, OrigemDaDuvida


class CasosDeUsoDeDuvidas(Protocol):
    def registrar_duvidas(self) -> RegistrarDuvidas: ...

    def consultar_duvidas(self) -> ConsultarDuvidas: ...

    def resolver_duvida(self) -> ResolverDuvida: ...

    def reabrir_duvida(self) -> ReabrirDuvida: ...

    def descartar_duvida(self) -> DescartarDuvida: ...

    def restaurar_duvida(self) -> RestaurarDuvida: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeDuvidas]]


class DuvidaNovaIn(BaseModel):
    pergunta: str
    conceito_id: UUID | None = None


class DuvidaRegistradaOut(BaseModel):
    desfecho: DesfechoDaDuvida
    duvida: DuvidaOut


class ResolucaoIn(BaseModel):
    entendimento: str | None = None
    """O que ele entendeu; opcional."""


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Prática"])

    @router.get("/duvidas")
    def consultar_duvidas() -> list[DuvidaOut]:
        """As abertas (mais novas antes), as resolvidas e, no fim, as descartadas."""
        with transacao() as casos:
            diario = casos.consultar_duvidas().executar()
        return [duvida_out(d) for d in (*diario.abertas, *diario.resolvidas, *diario.descartadas)]

    @router.post("/duvidas", status_code=201)
    def anotar_duvida(pedido: DuvidaNovaIn) -> DuvidaRegistradaOut:
        """Anota uma dúvida escrita por ele na PWA. A mesma pergunta não se repete."""
        with transacao() as casos:
            [registro] = casos.registrar_duvidas().executar(
                [
                    PedidoDeDuvida(
                        pergunta=pedido.pergunta,
                        origem_tipo=OrigemDaDuvida.OUTRO,
                        conceito_id=None
                        if pedido.conceito_id is None
                        else ConceitoId(pedido.conceito_id),
                    )
                ]
            )
        return DuvidaRegistradaOut(desfecho=registro.desfecho, duvida=duvida_out(registro.duvida))

    @router.post("/duvidas/{duvida_id}/resolver", status_code=204)
    def resolver_duvida(duvida_id: UUID, resolucao: ResolucaoIn) -> None:
        with transacao() as casos:
            casos.resolver_duvida().executar(
                duvida_id=DuvidaId(duvida_id), entendimento=resolucao.entendimento
            )

    @router.post("/duvidas/{duvida_id}/reabrir", status_code=204)
    def reabrir_duvida(duvida_id: UUID) -> None:
        with transacao() as casos:
            casos.reabrir_duvida().executar(duvida_id=DuvidaId(duvida_id))

    @router.post("/duvidas/{duvida_id}/descartar", status_code=204)
    def descartar_duvida(duvida_id: UUID) -> None:
        """Tira da lista e guarda; o assistente não a registra de novo."""
        with transacao() as casos:
            casos.descartar_duvida().executar(duvida_id=DuvidaId(duvida_id))

    @router.post("/duvidas/{duvida_id}/restaurar", status_code=204)
    def restaurar_duvida(duvida_id: UUID) -> None:
        with transacao() as casos:
            casos.restaurar_duvida().executar(duvida_id=DuvidaId(duvida_id))

    return router
