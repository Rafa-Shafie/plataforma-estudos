"""Ferramentas MCP dos pré-requisitos entre conceitos (ADR 0062).

Só traduzem a chamada para o caso de uso e de volta: nenhuma regra de negócio mora aqui. O
assistente liga e consulta; tirar uma ligação é só na PWA.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Annotated, Any, Protocol
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.conhecimento.aplicacao.prerequisitos import (
    MAXIMO_DE_LIGACOES_POR_PEDIDO,
    ConsultarPrerequisitos,
    DesfechoDaLigacao,
    Ligacao,
    LigarPrerequisitosDoAssistente,
    PedidoDeLigacao,
)
from estudos.conhecimento.contratos.conceito import ConceitoId

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
# Repetir a mesma chamada não duplica nada: a ligação repetida fica como está.
SO_LIGA = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DE_LIGAR = (
    'Liga pré-requisitos entre conceitos que já existem: "para entender o conceito, preciso '
    'antes do pré-requisito". Entra direto, sem aprovação. Ligue só o que é necessário de '
    "verdade, e só o pré-requisito imediato: se A precisa de B e B precisa de C, não ligue A a "
    "C. Assunto parecido ou relacionado não é pré-requisito. Os identificadores vêm de "
    "consultar_conceitos; não cria conceito nem card. "
    "Cada ligação volta com um desfecho: ligado; ja_ligado; removido_por_ele (o Rafael tirou "
    "essa ligação: não insista); fecharia_ciclo (já existe o caminho inverso: confira a "
    "direção); conceito_nao_encontrado. "
    f"No máximo {MAXIMO_DE_LIGACOES_POR_PEDIDO} por vez."
)
DESCRICAO_DE_CONSULTAR = (
    "Os pré-requisitos já ligados e, à parte, os que o Rafael tirou. Use antes de ligar. Só lê."
)


class CasosDeUsoDePrerequisitosNoMcp(Protocol):
    def ligar_prerequisitos_do_assistente(self) -> LigarPrerequisitosDoAssistente: ...

    def consultar_prerequisitos(self) -> ConsultarPrerequisitos: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDePrerequisitosNoMcp]]


class LigacaoIn(BaseModel):
    conceito_id: UUID = Field(description="O conceito que precisa do outro.")
    prerequisito_id: UUID = Field(description="O que é preciso saber antes.")


class LigacaoFeitaOut(BaseModel):
    conceito_id: UUID
    prerequisito_id: UUID
    desfecho: DesfechoDaLigacao


class LigacoesFeitasOut(BaseModel):
    ligacoes: list[LigacaoFeitaOut]


class PontaOut(BaseModel):
    conceito_id: UUID
    nome: str


class PrerequisitoOut(BaseModel):
    conceito: PontaOut
    precisa_de: PontaOut


class PrerequisitosOut(BaseModel):
    ligados: list[PrerequisitoOut]
    tirados_por_ele: list[PrerequisitoOut] = Field(
        description="Ligações que o Rafael recusou: não ligue de novo."
    )


def _saida(ligacao: Ligacao) -> PrerequisitoOut:
    return PrerequisitoOut(
        conceito=PontaOut(conceito_id=ligacao.conceito.conceito_id, nome=ligacao.conceito.nome),
        precisa_de=PontaOut(
            conceito_id=ligacao.prerequisito.conceito_id, nome=ligacao.prerequisito.nome
        ),
    )


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_CONSULTAR, annotations=SO_LEITURA)
    def consultar_prerequisitos(
        conceito_id: Annotated[
            UUID | None,
            Field(description="Só as ligações em que ele aparece. Vazio: todas."),
        ] = None,
    ) -> PrerequisitosOut:
        with transacao() as casos:
            todas = casos.consultar_prerequisitos().todas(
                None if conceito_id is None else ConceitoId(conceito_id)
            )
        return PrerequisitosOut(
            ligados=[_saida(ligacao) for ligacao in todas.ligadas],
            tirados_por_ele=[_saida(ligacao) for ligacao in todas.tiradas],
        )

    @servidor.tool(description=DESCRICAO_DE_LIGAR, annotations=SO_LIGA)
    def registrar_prerequisitos(
        ligacoes: Annotated[tuple[LigacaoIn, ...], Field(min_length=1)],
    ) -> LigacoesFeitasOut:
        with transacao() as casos:
            feitas = casos.ligar_prerequisitos_do_assistente().executar(
                [
                    PedidoDeLigacao(
                        conceito_id=ConceitoId(ligacao.conceito_id),
                        prerequisito_id=ConceitoId(ligacao.prerequisito_id),
                    )
                    for ligacao in ligacoes
                ]
            )
        return LigacoesFeitasOut(
            ligacoes=[
                LigacaoFeitaOut(
                    conceito_id=feita.conceito_id,
                    prerequisito_id=feita.prerequisito_id,
                    desfecho=feita.desfecho,
                )
                for feita in feitas
            ]
        )
