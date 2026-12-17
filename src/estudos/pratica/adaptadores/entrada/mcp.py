"""Ferramentas MCP de Prática (ADR 0010 e ADR 0027).

Só traduzem a chamada para o caso de uso e de volta: nenhuma regra de negócio mora aqui.
Nenhuma aprova, edita, descarta nem liga a aprovação automática: quem decide é o Rafael, na PWA.
O texto das `DESCRICAO_*` e de cada `description` é o que o assistente lê. Não use docstring para
isso: o recuo do código
iria junto.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Annotated, Any, Literal, Protocol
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
    "Se o Rafael ligou a aprovação automática, o que passa nas conferências entra direto na "
    "revisão (entraram_na_revisao); o resto espera por ele na aba Aprovar (retidos, com o "
    "motivo). Desligada, tudo espera. Com a conferência ligada, o que passaria direto espera um "
    "segundo modelo (aguardando_conferencia). Diga a ele quantos entraram, quantos esperam a "
    "conferência e quantos ficaram. "
    "Para um conceito que ainda não existe, use registrar_despejo. "
    "Se o Rafael ainda não estudou o assunto, não crie card: use "
    "registrar_na_fila_de_aprendizado."
)
DESCRICAO_DE_MODELO = (
    "O nome do modelo que escreveu os cards, como você se identifica. Fica registrado."
)
DESCRICAO_DO_TIPO = (
    "pergunta_resposta (o padrão), multipla_escolha ou termo. "
    "multipla_escolha: frente é o enunciado, verso explica a alternativa certa, e vão "
    "alternativas e correta; escreva a questão você mesmo, nunca copie de lista, simulado ou "
    "prova. termo: frente é a palavra, verso é o que é, e vão como_funciona e onde_aparece."
)
DESCRICAO_DE_DUVIDOSO = (
    "Marque quando não tiver certeza do verso: o card espera o Rafael conferir. "
    "Nunca faz um card entrar."
)


class CasosDeUsoDePraticaNoMcp(Protocol):
    def consultar_conceitos(self) -> ConsultarConceitos: ...

    def listar_propostas(self) -> ListarPropostas: ...

    def propor_cards_sem_repetir(self) -> ProporCardsSemRepetir: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDePraticaNoMcp]]


class CardIn(BaseModel):
    frente: str = Field(description="A pergunta que o Rafael tenta responder de memória.")
    verso: str = Field(description="A resposta.")
    duvidoso: bool = Field(default=False, description=DESCRICAO_DE_DUVIDOSO)
    tipo: Literal["pergunta_resposta", "multipla_escolha", "termo"] = Field(
        default="pergunta_resposta", description=DESCRICAO_DO_TIPO
    )
    alternativas: list[str] | None = Field(
        default=None,
        description="Só em multipla_escolha: de 3 a 5 alternativas, diferentes entre si.",
    )
    correta: int | None = Field(
        default=None,
        description="Só em multipla_escolha: a posição da alternativa certa, a partir de 0.",
    )
    como_funciona: str | None = Field(
        default=None, description="Só em termo: como o mecanismo funciona."
    )
    onde_aparece: str | None = Field(
        default=None, description="Só em termo: onde o Rafael vai encontrá-lo na prática."
    )

    def detalhes(self) -> dict[str, Any]:
        campos = {
            "alternativas": self.alternativas,
            "correta": self.correta,
            "como_funciona": self.como_funciona,
            "onde_aparece": self.onde_aparece,
        }
        return {nome: valor for nome, valor in campos.items() if valor is not None}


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
    retido_por: str | None = Field(
        default=None, description="Por que a aprovação automática o deixou na fila."
    )
    aguarda_conferencia: bool = Field(
        default=False, description="Espera um segundo modelo conferir antes de entrar."
    )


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


class CardRetidoOut(BaseModel):
    card_id: UUID
    motivo: str


class CardsPropostosOut(BaseModel):
    card_ids: list[UUID] = Field(description="Os cards criados.")
    frentes_repetidas: list[str] = Field(
        description="Ficaram de fora: o conceito já tinha um card com a mesma frente."
    )
    entraram_na_revisao: list[UUID] = Field(
        description="Aprovados pela política do Rafael. Vazio com a automação desligada."
    )
    retidos: list[CardRetidoOut] = Field(
        description="Seguraram na fila por uma conferência. Os demais criados também esperam."
    )
    aguardando_conferencia: list[UUID] = Field(
        description="Ainda não entraram: esperam um segundo modelo conferir."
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
                            retido_por=card.retido_por,
                            aguarda_conferencia=card.aguarda_conferencia,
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
        modelo: Annotated[str | None, Field(description=DESCRICAO_DE_MODELO)] = None,
    ) -> CardsPropostosOut:
        with transacao() as casos:
            propostos = casos.propor_cards_sem_repetir().executar(
                conceito_id=ConceitoId(conceito_id),
                cards=[
                    CardProposto(
                        frente=c.frente,
                        verso=c.verso,
                        tipo=c.tipo,
                        detalhes=c.detalhes(),
                        duvidoso=c.duvidoso,
                        modelo=modelo,
                    )
                    for c in cards
                ],
                origem=OrigemDoCard.ASSISTENTE,
            )
        return CardsPropostosOut(
            card_ids=list(propostos.card_ids),
            frentes_repetidas=list(propostos.frentes_repetidas),
            entraram_na_revisao=list(propostos.aprovados),
            retidos=[CardRetidoOut(card_id=r.card_id, motivo=r.motivo) for r in propostos.retidos],
            aguardando_conferencia=list(propostos.aguardando),
        )
