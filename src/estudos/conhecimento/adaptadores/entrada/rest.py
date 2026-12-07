"""Rotas REST de Conhecimento (ADR 0010 e ADR 0023).

Só traduzem HTTP para os casos de uso e de volta: nenhuma regra de negócio mora aqui.
A transação de cada requisição é aberta na própria rota (`with transacao() as casos:`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import AprovarConceito
from estudos.conhecimento.aplicacao.editar_conceito import EditarConceito
from estudos.conhecimento.aplicacao.erros import ConceitoNaoEncontrado
from estudos.conhecimento.aplicacao.listar_conceitos import ListarConceitos
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.erros import NomeDeConceitoInvalido, TransicaoDeConceitoInvalida

# Erro de regra → status HTTP. A plataforma monta a resposta (ADR 0023). Erro novo entra aqui.
ERROS_HTTP: Mapping[type[Exception], int] = {
    ConceitoNaoEncontrado: 404,
    TransicaoDeConceitoInvalida: 409,
    NomeDeConceitoInvalido: 422,
}


class CasosDeUsoDeConhecimento(Protocol):
    """Os casos de uso que as rotas chamam. Quem os entrega é a raiz de composição."""

    def propor_conceito(self) -> ProporConceito: ...

    def aprovar_conceito(self) -> AprovarConceito: ...

    def editar_conceito(self) -> EditarConceito: ...

    def listar_conceitos(self) -> ListarConceitos: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeConhecimento]]


class ConceitoNovoIn(BaseModel):
    nome: str
    area: str | None = None
    nivel: NivelDoConceito | None = None


class ConceitoEditadoIn(BaseModel):
    nome: str
    area: str | None = None
    nivel: NivelDoConceito | None = None


class ConceitoCriadoOut(BaseModel):
    id: UUID


class ConceitoOut(BaseModel):
    id: UUID
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao
    nivel: NivelDoConceito | None


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Conhecimento"])

    @router.post("/conceitos", status_code=201)
    def propor_conceito(pedido: ConceitoNovoIn) -> ConceitoCriadoOut:
        """Propõe um conceito. Ele nasce *proposto* e só vale depois de aprovado (ADR 0019)."""
        with transacao() as casos:
            conceito_id = casos.propor_conceito().executar(
                nome=pedido.nome, area=pedido.area, nivel=pedido.nivel
            )
        return ConceitoCriadoOut(id=conceito_id)

    @router.get("/conceitos")
    def listar_conceitos(situacao: SituacaoDeAprovacao) -> list[ConceitoOut]:
        """Os conceitos numa situação, por nome (ex.: os propostos, para aprovar)."""
        with transacao() as casos:
            conceitos = casos.listar_conceitos().executar(situacao=situacao)
        return [
            ConceitoOut(
                id=c.conceito_id, nome=c.nome, area=c.area, situacao=c.situacao, nivel=c.nivel
            )
            for c in conceitos
        ]

    @router.post("/conceitos/{conceito_id}/aprovar", status_code=204)
    def aprovar_conceito(conceito_id: UUID) -> None:
        """Aprova só o conceito. Os cards dele continuam esperando (veja `aprovar-com-cards`)."""
        with transacao() as casos:
            casos.aprovar_conceito().executar(conceito_id=ConceitoId(conceito_id))

    @router.put("/conceitos/{conceito_id}", status_code=204)
    def editar_conceito(conceito_id: UUID, pedido: ConceitoEditadoIn) -> None:
        """Corrige nome, área e nível. Só enquanto o conceito está proposto (ADR 0024)."""
        with transacao() as casos:
            casos.editar_conceito().executar(
                conceito_id=ConceitoId(conceito_id),
                nome=pedido.nome,
                area=pedido.area,
                nivel=pedido.nivel,
            )

    # Descartar o conceito leva junto os cards propostos dele: a rota mora em Prática (ADR 0025).

    return router
