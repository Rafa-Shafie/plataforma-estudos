"""Rotas REST do Currículo (ADR 0061). Só traduzem HTTP para os casos de uso e de volta."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from estudos.conhecimento.contratos.conceito import NivelDoConceito
from estudos.curriculo.aplicacao.cursos import (
    AdicionarModulo,
    CriarCurso,
    EditarCurso,
    ListarCursos,
    RemoverCurso,
    RemoverModulo,
    RenomearModulo,
    RestaurarCurso,
    RestaurarModulo,
)
from estudos.curriculo.aplicacao.erros import (
    CursoNaoEncontrado,
    CursoRepetido,
    ModuloNaoEncontrado,
)
from estudos.curriculo.contratos.curso import CursoId, ModuloId
from estudos.curriculo.dominio.curso import Curso, DadosDoCurso, OrigemDoCurso
from estudos.curriculo.dominio.erros import (
    CursoInvalido,
    CursoRemovido,
    DadoPessoalNoCurso,
    ModuloRepetido,
)

# Erro de regra → status HTTP. A plataforma monta a resposta (ADR 0023). Erro novo entra aqui.
ERROS_HTTP: Mapping[type[Exception], int] = {
    CursoNaoEncontrado: 404,
    ModuloNaoEncontrado: 404,
    CursoRepetido: 409,
    ModuloRepetido: 409,
    CursoRemovido: 409,
    CursoInvalido: 422,
    DadoPessoalNoCurso: 422,
}


class CasosDeUsoDeCurriculo(Protocol):
    def listar_cursos(self) -> ListarCursos: ...

    def criar_curso(self) -> CriarCurso: ...

    def editar_curso(self) -> EditarCurso: ...

    def remover_curso(self) -> RemoverCurso: ...

    def restaurar_curso(self) -> RestaurarCurso: ...

    def adicionar_modulo(self) -> AdicionarModulo: ...

    def renomear_modulo(self) -> RenomearModulo: ...

    def remover_modulo(self) -> RemoverModulo: ...

    def restaurar_modulo(self) -> RestaurarModulo: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeCurriculo]]


class CursoIn(BaseModel):
    nome: str
    origem: OrigemDoCurso
    codigo: str | None = None
    nivel_alvo: NivelDoConceito | None = None
    so_acompanhar: bool = False


class ModuloIn(BaseModel):
    nome: str


class ModuloOut(BaseModel):
    id: UUID
    nome: str
    removido: bool


class CursoOut(BaseModel):
    id: UUID
    nome: str
    origem: OrigemDoCurso
    codigo: str | None
    nivel_alvo: NivelDoConceito | None
    so_acompanhar: bool
    removido: bool
    modulos: list[ModuloOut]
    """Na ordem do curso, inclusive os removidos."""


class CriadoOut(BaseModel):
    id: UUID


def _dados(pedido: CursoIn) -> DadosDoCurso:
    return DadosDoCurso(
        nome=pedido.nome,
        origem=pedido.origem,
        codigo=pedido.codigo,
        nivel_alvo=pedido.nivel_alvo,
        so_acompanhar=pedido.so_acompanhar,
    )


def _curso(curso: Curso) -> CursoOut:
    dados = curso.dados
    return CursoOut(
        id=curso.id,
        nome=dados.nome,
        origem=dados.origem,
        codigo=dados.codigo,
        nivel_alvo=dados.nivel_alvo,
        so_acompanhar=dados.so_acompanhar,
        removido=curso.removido,
        modulos=[ModuloOut(id=m.id, nome=m.nome, removido=m.removido) for m in curso.modulos],
    )


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Currículo"])

    @router.get("/cursos")
    def listar_cursos() -> list[CursoOut]:
        with transacao() as casos:
            cursos = casos.listar_cursos().executar()
        return [_curso(curso) for curso in cursos]

    @router.post("/cursos", status_code=201)
    def criar_curso(pedido: CursoIn) -> CriadoOut:
        with transacao() as casos:
            curso_id = casos.criar_curso().executar(_dados(pedido))
        return CriadoOut(id=curso_id)

    @router.put("/cursos/{curso_id}", status_code=204)
    def editar_curso(curso_id: UUID, pedido: CursoIn) -> None:
        with transacao() as casos:
            casos.editar_curso().executar(curso_id=CursoId(curso_id), dados=_dados(pedido))

    @router.post("/cursos/{curso_id}/remover", status_code=204)
    def remover_curso(curso_id: UUID) -> None:
        with transacao() as casos:
            casos.remover_curso().executar(curso_id=CursoId(curso_id))

    @router.post("/cursos/{curso_id}/restaurar", status_code=204)
    def restaurar_curso(curso_id: UUID) -> None:
        with transacao() as casos:
            casos.restaurar_curso().executar(curso_id=CursoId(curso_id))

    @router.post("/cursos/{curso_id}/modulos", status_code=201)
    def adicionar_modulo(curso_id: UUID, pedido: ModuloIn) -> CriadoOut:
        with transacao() as casos:
            modulo_id = casos.adicionar_modulo().executar(
                curso_id=CursoId(curso_id), nome=pedido.nome
            )
        return CriadoOut(id=modulo_id)

    @router.put("/cursos/{curso_id}/modulos/{modulo_id}", status_code=204)
    def renomear_modulo(curso_id: UUID, modulo_id: UUID, pedido: ModuloIn) -> None:
        with transacao() as casos:
            casos.renomear_modulo().executar(
                curso_id=CursoId(curso_id), modulo_id=ModuloId(modulo_id), nome=pedido.nome
            )

    @router.post("/cursos/{curso_id}/modulos/{modulo_id}/remover", status_code=204)
    def remover_modulo(curso_id: UUID, modulo_id: UUID) -> None:
        with transacao() as casos:
            casos.remover_modulo().executar(
                curso_id=CursoId(curso_id), modulo_id=ModuloId(modulo_id)
            )

    @router.post("/cursos/{curso_id}/modulos/{modulo_id}/restaurar", status_code=204)
    def restaurar_modulo(curso_id: UUID, modulo_id: UUID) -> None:
        with transacao() as casos:
            casos.restaurar_modulo().executar(
                curso_id=CursoId(curso_id), modulo_id=ModuloId(modulo_id)
            )

    return router
