"""Ferramentas MCP do diário de dúvidas (ADR 0053).

Há ferramenta para anotar e para consultar; resolver, reabrir e descartar são só na PWA. O texto
das `DESCRICAO_*` e de cada `description` é o que o assistente lê.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Annotated, Any, Protocol
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.adaptadores.entrada.duvida import DuvidaOut, duvida_out
from estudos.pratica.aplicacao.duvidas import (
    MAXIMO_DE_DUVIDAS_POR_PEDIDO,
    MAXIMO_NA_CONSULTA,
    ConsultarDuvidas,
    DesfechoDaDuvida,
    PedidoDeDuvida,
    RegistrarDuvidas,
)
from estudos.pratica.dominio.duvida import OrigemDaDuvida

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
# Repetir a mesma chamada não duplica nada: a mesma pergunta fica como está.
SO_ANOTA = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DE_REGISTRAR = (
    "Anota no diário de dúvidas uma pergunta de entendimento que surgiu enquanto o Rafael "
    "estudava e que ainda não tem resposta. Não cria card nem conceito. Use só quando ele "
    "disser que ficou com a dúvida ou pedir para anotar: não invente dúvidas por ele. "
    "Cada registro volta com um desfecho: criada; ja_registrada (a mesma pergunta já está "
    "aberta ou resolvida: nada mudou); descartada (ele recusou: não insista nem reescreva). "
    "Só ele resolve, na PWA. Nunca escreva nome de empresa ou cliente, dado interno do "
    "trabalho, dado pessoal nem enunciado de prova. "
    f"No máximo {MAXIMO_DE_DUVIDAS_POR_PEDIDO} por vez."
)
DESCRICAO_DE_CONSULTAR = (
    "O diário de dúvidas do Rafael: as abertas, as resolvidas (com o que ele entendeu) e, à "
    "parte, as perguntas que ele descartou. Use antes de registrar e quando ele quiser rever "
    "o que ficou em aberto. Só lê."
)


class CasosDeUsoDeDuvidasNoMcp(Protocol):
    def registrar_duvidas(self) -> RegistrarDuvidas: ...

    def consultar_duvidas(self) -> ConsultarDuvidas: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeDuvidasNoMcp]]


class DuvidaParaAnotarIn(BaseModel):
    pergunta: str = Field(description="A pergunta, curta e nas palavras dele (até 500 caracteres).")
    origem: OrigemDaDuvida = Field(description="De onde a dúvida veio.")
    origem_detalhe: str | None = Field(
        default=None,
        description="Nome curto do projeto, curso ou livro dele. Nunca empresa ou cliente.",
    )
    conceito_id: UUID | None = Field(
        default=None,
        description=(
            "Só se a dúvida é claramente sobre um conceito que já existe: o id que "
            "consultar_conceitos devolveu."
        ),
    )


class AnotacaoOut(BaseModel):
    desfecho: DesfechoDaDuvida
    duvida: DuvidaOut


class AnotacoesOut(BaseModel):
    anotacoes: list[AnotacaoOut]


class DiarioOut(BaseModel):
    abertas: list[DuvidaOut]
    resolvidas: list[DuvidaOut]
    descartadas: list[str] = Field(
        description="Perguntas que o Rafael recusou: não registre nenhuma de novo."
    )
    ficaram_de_fora: int = Field(description="Quantas não couberam na resposta.")


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_CONSULTAR, annotations=SO_LEITURA)
    def consultar_duvidas() -> DiarioOut:
        with transacao() as casos:
            diario = casos.consultar_duvidas().executar(limite=MAXIMO_NA_CONSULTA)
        return DiarioOut(
            abertas=[duvida_out(d) for d in diario.abertas],
            resolvidas=[duvida_out(d) for d in diario.resolvidas],
            descartadas=[d.pergunta for d in diario.descartadas],
            ficaram_de_fora=diario.ficaram_de_fora,
        )

    @servidor.tool(description=DESCRICAO_DE_REGISTRAR, annotations=SO_ANOTA)
    def registrar_duvida(
        duvidas: Annotated[tuple[DuvidaParaAnotarIn, ...], Field(min_length=1)],
    ) -> AnotacoesOut:
        with transacao() as casos:
            registros = casos.registrar_duvidas().executar(
                [
                    PedidoDeDuvida(
                        pergunta=d.pergunta,
                        origem_tipo=d.origem,
                        origem_detalhe=d.origem_detalhe,
                        conceito_id=None if d.conceito_id is None else ConceitoId(d.conceito_id),
                    )
                    for d in duvidas
                ]
            )
        return AnotacoesOut(
            anotacoes=[
                AnotacaoOut(desfecho=r.desfecho, duvida=duvida_out(r.duvida)) for r in registros
            ]
        )
