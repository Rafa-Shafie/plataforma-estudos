"""Como um curso aparece nas respostas, na PWA e no MCP."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel

from estudos.conhecimento.contratos.conceito import NivelDoConceito
from estudos.curriculo.dominio.curso import Curso, Material, OrigemDoCurso, TipoDeMaterial


class MaterialOut(BaseModel):
    id: UUID
    titulo: str
    tipo: TipoDeMaterial
    endereco: str | None
    removido: bool


class ModuloOut(BaseModel):
    id: UUID
    nome: str
    removido: bool
    materiais: list[MaterialOut]
    conceito_ids: list[UUID]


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


def _material_out(material: Material) -> MaterialOut:
    return MaterialOut(
        id=material.id,
        titulo=material.dados.titulo,
        tipo=material.dados.tipo,
        endereco=material.dados.endereco,
        removido=material.removido,
    )


def curso_out(curso: Curso) -> CursoOut:
    dados = curso.dados
    return CursoOut(
        id=curso.id,
        nome=dados.nome,
        origem=dados.origem,
        codigo=dados.codigo,
        nivel_alvo=dados.nivel_alvo,
        so_acompanhar=dados.so_acompanhar,
        removido=curso.removido,
        modulos=[
            ModuloOut(
                id=m.id,
                nome=m.nome,
                removido=m.removido,
                materiais=[_material_out(x) for x in m.materiais],
                conceito_ids=sorted(m.conceitos),
            )
            for m in curso.modulos
        ],
    )
