"""Ferramentas MCP do Currículo (ADR 0061).

O assistente consulta e acrescenta; mudar, remover e restaurar são só na PWA. O texto das
`DESCRICAO_*` e de cada `description` é o que o assistente lê.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Annotated, Any, Protocol

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import NivelDoConceito
from estudos.curriculo.adaptadores.entrada.curso import CursoOut, curso_out
from estudos.curriculo.aplicacao.cursos import ListarCursos
from estudos.curriculo.aplicacao.registrar_curso import (
    MAXIMO_DE_MATERIAIS_POR_MODULO,
    MAXIMO_DE_MODULOS_POR_PEDIDO,
    DesfechoDoCurso,
    PedidoDeModulo,
    RegistrarCurso,
)
from estudos.curriculo.dominio.curso import (
    DadosDoCurso,
    DadosDoMaterial,
    OrigemDoCurso,
    TipoDeMaterial,
)

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
# Repetir a mesma chamada não duplica nada.
SO_ACRESCENTA = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DE_CONSULTAR = (
    "Os cursos e disciplinas do Rafael, com módulos (em ordem) e materiais, e, à parte, o que "
    "ele removeu. Use antes de registrar, para aproveitar os nomes que já existem. Só lê."
)
DESCRICAO_DE_REGISTRAR = (
    "Monta a estrutura de um curso ou disciplina: o curso, os módulos na ordem de estudo e os "
    "materiais de cada um. Entra direto, sem aprovação, e não cria conceito nem card. Use só "
    "quando o Rafael pedir. Se já existe um curso com o mesmo nome, apenas acrescenta módulos e "
    "materiais novos: nada é mudado nem apagado (isso é só dele, na PWA). O que ele removeu não "
    "volta. Material é só a referência (título, tipo e endereço), nunca o texto. Informe "
    "endereço apenas quando tiver certeza de que ele existe: não invente link nem título. "
    "Nunca escreva nome de empresa ou cliente, dado interno do trabalho nem dado pessoal. "
    f"Por vez, até {MAXIMO_DE_MODULOS_POR_PEDIDO} módulos com até "
    f"{MAXIMO_DE_MATERIAIS_POR_MODULO} materiais cada."
)


class CasosDeUsoDeCurriculoNoMcp(Protocol):
    def listar_cursos(self) -> ListarCursos: ...

    def registrar_curso(self) -> RegistrarCurso: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeCurriculoNoMcp]]


class MaterialNovoIn(BaseModel):
    titulo: str = Field(description="Título da obra, do artigo, do vídeo ou do curso.")
    tipo: TipoDeMaterial
    endereco: str | None = Field(
        default=None, description="Endereço http ou https. Deixe vazio se não tiver certeza."
    )


class ModuloNovoIn(BaseModel):
    nome: str = Field(description="Nome curto do módulo (até 160 caracteres).")
    materiais: tuple[MaterialNovoIn, ...] = ()


class CursosOut(BaseModel):
    cursos: list[CursoOut]
    removidos: list[str] = Field(
        description="Cursos que o Rafael removeu: não registre nenhum de novo."
    )


class RegistroDeCursoOut(BaseModel):
    desfecho: DesfechoDoCurso = Field(
        description="removido: ele tirou este curso, nada foi registrado; não insista."
    )
    curso: CursoOut
    modulos_criados: list[str]
    materiais_criados: list[str]
    ficaram_removidos: list[str] = Field(
        description="Pedidos que ele já tinha removido e não voltaram."
    )


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_CONSULTAR, annotations=SO_LEITURA)
    def consultar_cursos() -> CursosOut:
        with transacao() as casos:
            cursos = casos.listar_cursos().executar()
        return CursosOut(
            cursos=[curso_out(c) for c in cursos if not c.removido],
            removidos=[c.dados.nome for c in cursos if c.removido],
        )

    @servidor.tool(description=DESCRICAO_DE_REGISTRAR, annotations=SO_ACRESCENTA)
    def registrar_curso(
        nome: Annotated[str, Field(description="Nome do curso ou da disciplina.")],
        origem: Annotated[
            OrigemDoCurso,
            Field(description="faculdade; autoral (ele estuda por conta própria); externo."),
        ],
        codigo: Annotated[
            str | None, Field(description="Código da disciplina, se ele informar.")
        ] = None,
        nivel_alvo: Annotated[
            NivelDoConceito | None, Field(description="Só se ele disser aonde quer chegar.")
        ] = None,
        so_acompanhar: Annotated[
            bool, Field(description="Curso que ele só acompanha, sem conceitos nem cards.")
        ] = False,
        modulos: tuple[ModuloNovoIn, ...] = (),
    ) -> RegistroDeCursoOut:
        with transacao() as casos:
            registro = casos.registrar_curso().executar(
                DadosDoCurso(
                    nome=nome,
                    origem=origem,
                    codigo=codigo,
                    nivel_alvo=nivel_alvo,
                    so_acompanhar=so_acompanhar,
                ),
                [
                    PedidoDeModulo(
                        nome=m.nome,
                        materiais=[
                            DadosDoMaterial(titulo=x.titulo, tipo=x.tipo, endereco=x.endereco)
                            for x in m.materiais
                        ],
                    )
                    for m in modulos
                ],
            )
        return RegistroDeCursoOut(
            desfecho=registro.desfecho,
            curso=curso_out(registro.curso),
            modulos_criados=list(registro.modulos_criados),
            materiais_criados=list(registro.materiais_criados),
            ficaram_removidos=list(registro.ficaram_removidos),
        )
