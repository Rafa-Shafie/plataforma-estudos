"""Ferramentas MCP de Prática (ADR 0010 e ADR 0027).

Só traduzem a chamada para o caso de uso e de volta: nenhuma regra de negócio mora aqui.
Nenhuma aprova, edita ou descarta: quem decide é o Rafael, na PWA. O texto das `DESCRICAO_*`
e de cada `description` é o que o assistente lê. Não use docstring para isso: o recuo do código
iria junto.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Annotated, Any, Protocol
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.consultar_conceitos import ConsultarConceitos
from estudos.pratica.aplicacao.listar_propostas import ListarPropostas
from estudos.pratica.aplicacao.propor_cards_sem_repetir import ProporCardsSemRepetir
from estudos.pratica.contratos.card import CardProposto, OrigemDoCard

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
# Repetir a mesma chamada não duplica nada (ADR 0027).
SO_PROPOE = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

DESCRICAO_DE_CONSULTAR = (
    "Busca os conceitos que já existem (propostos e aprovados), com as frentes dos cards. "
    "Use antes de propor qualquer coisa, para não repetir conceito nem card."
)
DESCRICAO_DE_LISTAR = "O que está esperando a decisão do Rafael, agrupado por conceito."
DESCRICAO_DE_PROPOR = (
    "Propõe cards para um conceito que já existe, fora de um despejo. "
    "Os cards nascem propostos: quem aprova é o Rafael, na aba Aprovar da PWA. "
    "Para um conceito que ainda não existe, use registrar_despejo."
)


class CasosDeUsoDePraticaNoMcp(Protocol):
    def consultar_conceitos(self) -> ConsultarConceitos: ...

    def listar_propostas(self) -> ListarPropostas: ...

    def propor_cards_sem_repetir(self) -> ProporCardsSemRepetir: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDePraticaNoMcp]]


class CardIn(BaseModel):
    frente: str = Field(description="A pergunta que o Rafael tenta responder de memória.")
    verso: str = Field(description="A resposta.")


class ConceitoEncontradoOut(BaseModel):
    conceito_id: UUID
    nome: str
    area: str | None
    nivel: NivelDoConceito | None
    situacao: SituacaoDeAprovacao
    frentes: list[str] = Field(description="Frentes dos cards que valem ou esperam decisão.")


class ConsultaOut(BaseModel):
    conceitos: list[ConceitoEncontradoOut]
    ficaram_de_fora: int = Field(description="Se não for zero, refine o termo.")


class CardPendenteOut(BaseModel):
    card_id: UUID
    frente: str
    verso: str
    origem: OrigemDoCard


class ConceitoPendenteOut(BaseModel):
    conceito_id: UUID
    nome: str
    area: str | None
    nivel: NivelDoConceito | None
    situacao: SituacaoDeAprovacao = Field(
        description="`aprovado` quando só os cards esperam decisão."
    )
    cards: list[CardPendenteOut]


class PropostasOut(BaseModel):
    propostas: list[ConceitoPendenteOut]


class CardsPropostosOut(BaseModel):
    card_ids: list[UUID] = Field(description="Os cards criados, esperando o Rafael aprovar.")
    frentes_repetidas: list[str] = Field(
        description="Ficaram de fora: o conceito já tinha um card com a mesma frente."
    )


def registrar_ferramentas(servidor: MCPServer[Any], transacao: Transacao) -> None:
    @servidor.tool(description=DESCRICAO_DE_CONSULTAR, annotations=SO_LEITURA)
    def consultar_conceitos(
        termo: Annotated[
            str, Field(description="Palavras do nome ou da área. Vazio traz todos.")
        ] = "",
    ) -> ConsultaOut:
        with transacao() as casos:
            resultado = casos.consultar_conceitos().executar(termo=termo)
        return ConsultaOut(
            conceitos=[
                ConceitoEncontradoOut(
                    conceito_id=c.conceito_id,
                    nome=c.nome,
                    area=c.area,
                    nivel=c.nivel,
                    situacao=c.situacao,
                    frentes=list(c.frentes),
                )
                for c in resultado.conceitos
            ],
            ficaram_de_fora=resultado.ficaram_de_fora,
        )

    @servidor.tool(description=DESCRICAO_DE_LISTAR, annotations=SO_LEITURA)
    def listar_propostas() -> PropostasOut:
        with transacao() as casos:
            propostas = casos.listar_propostas().executar()
        return PropostasOut(
            propostas=[
                ConceitoPendenteOut(
                    conceito_id=item.conceito_id,
                    nome=item.nome,
                    area=item.area,
                    nivel=item.nivel,
                    situacao=item.situacao,
                    cards=[
                        CardPendenteOut(
                            card_id=card.card_id,
                            frente=card.frente,
                            verso=card.verso,
                            origem=card.origem,
                        )
                        for card in item.cards
                    ],
                )
                for item in propostas
            ]
        )

    @servidor.tool(description=DESCRICAO_DE_PROPOR, annotations=SO_PROPOE)
    def propor_cards(
        conceito_id: Annotated[UUID, Field(description="Obtido em consultar_conceitos.")],
        cards: Annotated[list[CardIn], Field(min_length=1)],
    ) -> CardsPropostosOut:
        with transacao() as casos:
            propostos = casos.propor_cards_sem_repetir().executar(
                conceito_id=ConceitoId(conceito_id),
                cards=[CardProposto(frente=c.frente, verso=c.verso) for c in cards],
                origem=OrigemDoCard.ASSISTENTE,
            )
        return CardsPropostosOut(
            card_ids=list(propostos.card_ids),
            frentes_repetidas=list(propostos.frentes_repetidas),
        )
