"""Rotas REST de Prática (ADR 0010 e ADR 0023).

Só traduzem HTTP para os casos de uso e de volta: nenhuma regra de negócio mora aqui.
A transação de cada requisição é aberta na própria rota (`with transacao() as casos:`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.decidir_proposta_de_card import AprovarCard, DescartarCard
from estudos.pratica.aplicacao.erros import (
    CardNaoEncontrado,
    ConceitoDescartado,
    ConceitoInexistente,
    ConceitoNaoAprovado,
)
from estudos.pratica.aplicacao.iniciar_sessao import CardParaRevisar, IniciarSessao
from estudos.pratica.aplicacao.listar_cards import ListarCards
from estudos.pratica.aplicacao.propor_cards import CardProposto, ProporCards
from estudos.pratica.aplicacao.responder_card import ResponderCard
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import OrigemDoCard, SituacaoDoCard
from estudos.pratica.dominio.erros import (
    CardNaoEstaAtivo,
    ConteudoDeCardInvalido,
    TransicaoDeCardInvalida,
)

# Erro de regra → status HTTP. A plataforma monta a resposta (ADR 0023). Erro novo entra aqui.
ERROS_HTTP: Mapping[type[Exception], int] = {
    CardNaoEncontrado: 404,
    ConceitoInexistente: 404,
    ConceitoDescartado: 409,
    ConceitoNaoAprovado: 409,
    TransicaoDeCardInvalida: 409,
    CardNaoEstaAtivo: 409,
    ConteudoDeCardInvalido: 422,
}


class CasosDeUsoDePratica(Protocol):
    """Os casos de uso que as rotas chamam. Quem os entrega é a raiz de composição."""

    def iniciar_sessao(self) -> IniciarSessao: ...

    def responder_card(self) -> ResponderCard: ...

    def aprovar_card(self) -> AprovarCard: ...

    def descartar_card(self) -> DescartarCard: ...

    def propor_cards(self) -> ProporCards: ...

    def listar_cards(self) -> ListarCards: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDePratica]]


class CardParaRevisarOut(BaseModel):
    card_id: UUID
    conceito_id: UUID
    frente: str
    verso: str
    e_novo: bool


class SessaoOut(BaseModel):
    """Os cards do dia: primeiro os vencidos, depois os novos que ainda cabem no limite.

    `aguardando` conta os cards que ainda vencem hoje, mais tarde (os errados voltam em
    minutos); `proximo_vencimento` diz quando o primeiro deles vence (ADR 0024).
    """

    dia_de_estudo: date
    vencidos: list[CardParaRevisarOut]
    novos: list[CardParaRevisarOut]
    aguardando: int
    proximo_vencimento: datetime | None


class RespostaIn(BaseModel):
    nota: Nota


class RespostaOut(BaseModel):
    vence_em: datetime


class CardOut(BaseModel):
    id: UUID
    conceito_id: UUID
    frente: str
    verso: str
    origem: OrigemDoCard
    situacao: SituacaoDoCard
    criado_em: datetime


class CardNovoIn(BaseModel):
    frente: str
    verso: str


class CardsNovosIn(BaseModel):
    cards: list[CardNovoIn] = Field(min_length=1)


class CardsCriadosOut(BaseModel):
    ids: list[UUID]


def _para_revisar(card: CardParaRevisar) -> CardParaRevisarOut:
    return CardParaRevisarOut(
        card_id=card.card_id,
        conceito_id=card.conceito_id,
        frente=card.frente,
        verso=card.verso,
        e_novo=card.e_novo,
    )


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Prática"])

    @router.get("/sessao")
    def iniciar_sessao() -> SessaoOut:
        """Os cards do dia. Cards vencidos nunca são cortados; o limite vale só para os novos."""
        with transacao() as casos:
            sessao = casos.iniciar_sessao().executar()
        return SessaoOut(
            dia_de_estudo=sessao.dia_de_estudo,
            vencidos=[_para_revisar(card) for card in sessao.vencidos],
            novos=[_para_revisar(card) for card in sessao.novos],
            aguardando=sessao.aguardando,
            proximo_vencimento=sessao.proximo_vencimento,
        )

    @router.post("/cards/{card_id}/resposta")
    def responder_card(card_id: UUID, resposta: RespostaIn) -> RespostaOut:
        """Registra a nota do Rafael e devolve quando o card vence de novo."""
        with transacao() as casos:
            resultado = casos.responder_card().executar(card_id=CardId(card_id), nota=resposta.nota)
        return RespostaOut(vence_em=resultado.vence_em)

    @router.get("/cards")
    def listar_cards(situacao: SituacaoDoCard) -> list[CardOut]:
        """Os cards numa situação, do mais antigo ao mais novo (ex.: os propostos, para aprovar)."""
        with transacao() as casos:
            cards = casos.listar_cards().executar(situacao=situacao)
        return [
            CardOut(
                id=card.card_id,
                conceito_id=card.conceito_id,
                frente=card.frente,
                verso=card.verso,
                origem=card.origem,
                situacao=card.situacao,
                criado_em=card.criado_em,
            )
            for card in cards
        ]

    @router.post("/cards/{card_id}/aprovar", status_code=204)
    def aprovar_card(card_id: UUID) -> None:
        """Só entra na revisão um card aprovado, e só se o conceito dele já estiver aprovado."""
        with transacao() as casos:
            casos.aprovar_card().executar(card_id=CardId(card_id))

    @router.post("/cards/{card_id}/descartar", status_code=204)
    def descartar_card(card_id: UUID) -> None:
        """Só um card proposto pode ser descartado."""
        with transacao() as casos:
            casos.descartar_card().executar(card_id=CardId(card_id))

    @router.post("/conceitos/{conceito_id}/cards", status_code=201)
    def propor_cards(conceito_id: UUID, pedido: CardsNovosIn) -> CardsCriadosOut:
        """Propõe cards (origem `manual`) para um conceito. Eles nascem *propostos* (ADR 0019)."""
        with transacao() as casos:
            ids = casos.propor_cards().executar(
                conceito_id=ConceitoId(conceito_id),
                cards=[CardProposto(frente=c.frente, verso=c.verso) for c in pedido.cards],
                origem=OrigemDoCard.MANUAL,
            )
        return CardsCriadosOut(ids=list(ids))

    return router
