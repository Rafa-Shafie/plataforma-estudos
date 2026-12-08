"""Ferramenta MCP da Ingestão: registrar um despejo (ADR 0027 e ADR 0029).

Só traduz a chamada para o caso de uso e de volta: nenhuma regra de negócio mora aqui. O texto
de `DESCRICAO_DO_DESPEJO` e de cada `description` é o que o assistente lê. Não use docstring para
isso: o recuo do código iria junto.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Annotated, Any, Protocol
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import ConceitoId, NivelDoConceito
from estudos.ingestao.aplicacao.registrar_despejo import (
    CardsParaConceito,
    ConceitoNovoDoDespejo,
    RegistrarDespejo,
)
from estudos.pratica.contratos.card import CardProposto

# Repetir a mesma chamada não duplica nada (ADR 0027).
SO_PROPOE = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DO_DESPEJO = (
    "Guarda o que o Rafael lembra de uma aula e propõe o que saiu disso, tudo ou nada. "
    "Antes, use consultar_conceitos: para o que já existe, mande os cards em "
    "cards_para_conceitos; em conceitos_novos vai só o que ainda não existe. "
    "Depois de uma prova, guarde assunto e dúvida, nunca o enunciado nem dado pessoal. "
    "Tudo nasce proposto: quem aprova é o Rafael, na aba Aprovar da PWA. "
    "O mesmo texto no mesmo dia não registra de novo; para acrescentar cards, use propor_cards."
)


class CasosDeUsoDeIngestaoNoMcp(Protocol):
    def registrar_despejo(self) -> RegistrarDespejo: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDeIngestaoNoMcp]]


class CardDoDespejoIn(BaseModel):
    frente: str = Field(description="A pergunta que o Rafael tenta responder de memória.")
    verso: str = Field(description="A resposta.")


class ConceitoNovoIn(BaseModel):
    nome: str = Field(
        description=(
            "Uma ideia só, sobre a qual dá para fazer de 3 a 10 perguntas curtas: "
            '"Rotação em AVL", não "Árvores". "Merge Sort" e "Quick Sort" são dois conceitos, '
            "nunca um."
        )
    )
    area: str | None = Field(
        default=None,
        description=(
            'O assunto que agrupa o conceito, como "Árvores" ou "Ordenação", nunca o nome da '
            "disciplina. Reuse as áreas que já existem."
        ),
    )
    nivel: NivelDoConceito | None = Field(
        default=None,
        description=(
            "Até onde o conceito vai: `basico` (o esperado de um júnior numa entrevista), "
            "`intermediario` (usa com autonomia e explica trade-offs) ou `avancado` (explica o "
            "mecanismo por dentro e os limites)."
        ),
    )
    cards: list[CardDoDespejoIn] = Field(default_factory=list)


class CardsDeConceitoExistenteIn(BaseModel):
    conceito_id: UUID = Field(description="Obtido em consultar_conceitos.")
    cards: list[CardDoDespejoIn] = Field(min_length=1)


class ConceitoReaproveitadoOut(BaseModel):
    conceito_id: UUID
    nome: str


class DespejoOut(BaseModel):
    despejo_id: UUID
    ja_registrado: bool = Field(
        description="O mesmo texto já tinha entrado hoje: nada novo foi criado."
    )
    conceitos_criados: list[UUID]
    conceitos_reaproveitados: list[ConceitoReaproveitadoOut] = Field(
        description=(
            "Enviados como novos, mas já existiam com o mesmo nome e área: os cards foram para "
            "eles. Avise o Rafael."
        )
    )
    card_ids: list[UUID]
    frentes_repetidas: list[str] = Field(
        description="Ficaram de fora: o conceito já tinha um card com a mesma frente."
    )


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DO_DESPEJO, annotations=SO_PROPOE)
    def registrar_despejo(
        texto: Annotated[
            str, Field(description="O que o Rafael lembrou, como ele escreveu, sem completar.")
        ],
        conceitos_novos: tuple[ConceitoNovoIn, ...] = (),
        cards_para_conceitos: tuple[CardsDeConceitoExistenteIn, ...] = (),
    ) -> DespejoOut:
        with transacao() as casos:
            registrado = casos.registrar_despejo().executar(
                texto=texto,
                conceitos_novos=[
                    ConceitoNovoDoDespejo(
                        nome=novo.nome,
                        area=novo.area,
                        nivel=novo.nivel,
                        cards=_pedidos(novo.cards),
                    )
                    for novo in conceitos_novos
                ],
                cards_para_conceitos=[
                    CardsParaConceito(
                        conceito_id=ConceitoId(lote.conceito_id), cards=_pedidos(lote.cards)
                    )
                    for lote in cards_para_conceitos
                ],
            )
        return DespejoOut(
            despejo_id=registrado.despejo_id,
            ja_registrado=registrado.ja_registrado,
            conceitos_criados=list(registrado.conceito_ids),
            conceitos_reaproveitados=[
                ConceitoReaproveitadoOut(conceito_id=c.conceito_id, nome=c.nome)
                for c in registrado.conceitos_reaproveitados
            ],
            card_ids=list(registrado.card_ids),
            frentes_repetidas=list(registrado.frentes_repetidas),
        )


def _pedidos(cards: list[CardDoDespejoIn]) -> tuple[CardProposto, ...]:
    return tuple(CardProposto(frente=c.frente, verso=c.verso) for c in cards)
