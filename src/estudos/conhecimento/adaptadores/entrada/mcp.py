"""Ferramentas MCP de Conhecimento: a fila de aprendizado (ADR 0047).

Só traduzem a chamada para o caso de uso e de volta: nenhuma regra de negócio mora aqui. Há
ferramenta para registrar e para consultar; mudar prioridade e andamento é só na PWA. O texto das
`DESCRICAO_*` e de cada `description` é o que o assistente lê. Não use docstring para isso: o
recuo do código iria junto.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Annotated, Any, Protocol

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.conhecimento.adaptadores.entrada.item_da_fila import ItemDaFilaOut, item_da_fila_out
from estudos.conhecimento.aplicacao.fila_de_aprendizado import (
    MAXIMO_DE_ITENS_POR_PEDIDO,
    MAXIMO_NA_CONSULTA,
    ConsultarFila,
    Desfecho,
    PedidoDeAprendizado,
    RegistrarNaFila,
)
from estudos.conhecimento.dominio.fila_de_aprendizado import Andamento, Prioridade, TipoDeOrigem

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
# Repetir a mesma chamada não duplica nada: o item repetido fica como está.
SO_ANOTA = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DE_REGISTRAR = (
    "Anota na fila de aprendizado do Rafael o que ele precisa estudar e ainda não estudou, "
    "visto num projeto, curso, livro ou conversa. Não cria card nem conceito: card só depois "
    "que ele estudar. "
    "Antes, use consultar_fila_de_aprendizado: se o assunto já está lá com outro nome, use o "
    "nome que está. "
    "Cada registro volta com um desfecho: criado; ja_na_fila (nada mudou); reaberto ou "
    "aprofundado (com aprofundar); parecido (não foi criado: se o item devolvido é o mesmo "
    "assunto, deixe assim; se é outro, repita com confirmo_que_e_diferente); descartado "
    "(o Rafael recusou este assunto: nada foi criado, não insista nem registre de novo com "
    "outras palavras). "
    "A prioridade que vale é a dele: depois de criado o item, só ele muda, na PWA. "
    "Nunca escreva nome de empresa ou cliente, dado interno do trabalho, dado pessoal nem "
    "enunciado de prova. "
    f"No máximo {MAXIMO_DE_ITENS_POR_PEDIDO} itens por vez."
)
DESCRICAO_DE_CONSULTAR_A_FILA = (
    "A fila de aprendizado do Rafael: o que ele quer estudar, na ordem (em estudo, pendentes "
    "por prioridade, adiados e estudados) e, à parte, os assuntos que ele descartou. Use "
    "antes de registrar, para não repetir nem voltar ao que foi descartado. Só lê."
)


class CasosDeUsoDeAprendizadoNoMcp(Protocol):
    def registrar_na_fila(self) -> RegistrarNaFila: ...

    def consultar_fila(self) -> ConsultarFila: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeAprendizadoNoMcp]]


class ItemParaAFilaIn(BaseModel):
    nome: str = Field(description='Uma ideia só, curta: "Idempotência", não "Backend".')
    area: str = Field(description="O assunto que agrupa. Reuse as áreas que já existem.")
    prioridade: Prioridade = Field(description="A sua sugestão; ele ajusta na PWA.")
    origem: TipoDeOrigem = Field(description="De onde veio a necessidade.")
    origem_detalhe: str | None = Field(
        default=None,
        description=(
            "Nome curto do projeto, curso ou livro dele. Nunca nome de empresa ou de cliente."
        ),
    )
    contexto: str = Field(
        description="Por que ele precisa aprender, em uma ou duas frases (até 500 caracteres)."
    )
    aprofundar: bool = Field(
        default=False,
        description=(
            "O assunto já está na fila e ele precisa ir mais fundo: o contexto vira o novo motivo "
            "e o item estudado ou adiado volta a pendente."
        ),
    )
    confirmo_que_e_diferente: bool = Field(
        default=False,
        description=(
            "Só depois de um desfecho parecido: você conferiu que é outro assunto. "
            "Nunca na primeira tentativa."
        ),
    )


class RegistroOut(BaseModel):
    nome: str = Field(description="O nome como você mandou.")
    desfecho: Desfecho
    item: ItemDaFilaOut = Field(
        description="O item criado ou achado; em `parecido` e `descartado`, o que já existia."
    )


class RegistrosOut(BaseModel):
    registros: list[RegistroOut]


class AssuntoDescartadoOut(BaseModel):
    nome: str
    area: str


class FilaOut(BaseModel):
    itens: list[ItemDaFilaOut]
    ficaram_de_fora: int = Field(description="Se não for zero, filtre.")
    descartados: list[AssuntoDescartadoOut] = Field(
        description="Assuntos que o Rafael recusou: não registre nenhum deles de novo."
    )


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_CONSULTAR_A_FILA, annotations=SO_LEITURA)
    def consultar_fila_de_aprendizado(
        andamento: Andamento | None = None,
        prioridade: Prioridade | None = None,
        termo: Annotated[
            str | None, Field(description="Palavras do nome ou da área. Vazio: tudo.")
        ] = None,
    ) -> FilaOut:
        with transacao() as casos:
            fila = casos.consultar_fila().executar(
                andamentos=None if andamento is None else (andamento,),
                prioridade=prioridade,
                termo=termo,
                limite=MAXIMO_NA_CONSULTA,
            )
        return FilaOut(
            itens=[item_da_fila_out(item) for item in fila.itens],
            ficaram_de_fora=fila.ficaram_de_fora,
            descartados=[
                AssuntoDescartadoOut(nome=item.nome, area=item.area) for item in fila.descartados
            ],
        )

    @servidor.tool(description=DESCRICAO_DE_REGISTRAR, annotations=SO_ANOTA)
    def registrar_na_fila_de_aprendizado(
        itens: Annotated[tuple[ItemParaAFilaIn, ...], Field(min_length=1)],
    ) -> RegistrosOut:
        with transacao() as casos:
            registros = casos.registrar_na_fila().executar(
                [
                    PedidoDeAprendizado(
                        nome=item.nome,
                        area=item.area,
                        prioridade=item.prioridade,
                        origem_tipo=item.origem,
                        origem_detalhe=item.origem_detalhe,
                        contexto=item.contexto,
                        aprofundar=item.aprofundar,
                        confirmo_que_e_diferente=item.confirmo_que_e_diferente,
                    )
                    for item in itens
                ]
            )
        return RegistrosOut(
            registros=[
                RegistroOut(
                    nome=registro.nome,
                    desfecho=registro.desfecho,
                    item=item_da_fila_out(registro.item),
                )
                for registro in registros
            ]
        )
