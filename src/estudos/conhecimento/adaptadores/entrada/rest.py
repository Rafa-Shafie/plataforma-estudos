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

from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import (
    AprovarConceito,
    DescartarConceito,
)
from estudos.conhecimento.aplicacao.erros import ConceitoNaoEncontrado
from estudos.conhecimento.aplicacao.listar_conceitos import ListarConceitos
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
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

    def descartar_conceito(self) -> DescartarConceito: ...

    def listar_conceitos(self) -> ListarConceitos: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeConhecimento]]


class ConceitoNovoIn(BaseModel):
    nome: str
    area: str | None = None


class ConceitoCriadoOut(BaseModel):
    id: UUID


class ConceitoOut(BaseModel):
    id: UUID
    nome: str
    area: str | None
    situacao: SituacaoDeAprovacao


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Conhecimento"])

    @router.post("/conceitos", status_code=201)
    def propor_conceito(pedido: ConceitoNovoIn) -> ConceitoCriadoOut:
        """Propõe um conceito. Ele nasce *proposto* e só vale depois de aprovado (ADR 0019)."""
        with transacao() as casos:
            conceito_id = casos.propor_conceito().executar(nome=pedido.nome, area=pedido.area)
        return ConceitoCriadoOut(id=conceito_id)

    @router.get("/conceitos")
    def listar_conceitos(situacao: SituacaoDeAprovacao) -> list[ConceitoOut]:
        """Os conceitos numa situação, por nome (ex.: os propostos, para aprovar)."""
        with transacao() as casos:
            conceitos = casos.listar_conceitos().executar(situacao=situacao)
        return [
            ConceitoOut(id=c.conceito_id, nome=c.nome, area=c.area, situacao=c.situacao)
            for c in conceitos
        ]

    @router.post("/conceitos/{conceito_id}/aprovar", status_code=204)
    def aprovar_conceito(conceito_id: UUID) -> None:
        with transacao() as casos:
            casos.aprovar_conceito().executar(conceito_id=ConceitoId(conceito_id))

    @router.post("/conceitos/{conceito_id}/descartar", status_code=204)
    def descartar_conceito(conceito_id: UUID) -> None:
        """Só um conceito proposto pode ser descartado; o aprovado nunca é apagado (ADR 0011)."""
        with transacao() as casos:
            casos.descartar_conceito().executar(conceito_id=ConceitoId(conceito_id))

    return router
