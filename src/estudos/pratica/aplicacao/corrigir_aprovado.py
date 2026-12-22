"""Casos de uso: o Rafael tira da revisão, corrige e devolve um card aprovado (ADR 0031).

Só a PWA chega aqui: nenhuma ferramenta MCP corrige ou suspende. Nada é apagado.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.pratica.aplicacao.erros import CardNaoEncontrado, ConceitoInexistente
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId, VersaoId
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.conteudo import corrigido


class SuspenderCard:
    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(self, *, card_id: CardId) -> None:
        card = _obter(self._cards, card_id)
        card.suspender()
        self._cards.salvar(card)


class ReativarCard:
    def __init__(self, *, cards: RepositorioDeCards) -> None:
        self._cards = cards

    def executar(self, *, card_id: CardId) -> None:
        card = _obter(self._cards, card_id)
        card.reativar()
        self._cards.salvar(card)


class SuspenderConceito:
    """ "Não quero este assunto": tira da revisão todos os cards ativos do conceito (ADR 0060)."""

    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self, *, conceito_id: ConceitoId) -> list[CardId]:
        """Devolve quais saíram. A agenda fica guardada."""
        ativos = _do_conceito(self._cards, self._conceitos, conceito_id, SituacaoDoCard.ATIVO)
        for card in ativos:
            card.suspender()
            self._cards.salvar(card)
        return [card.id for card in ativos]


class ReativarConceito:
    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self, *, conceito_id: ConceitoId) -> list[CardId]:
        """Devolve à revisão todos os cards suspensos do conceito, com a agenda que tinham."""
        suspensos = _do_conceito(self._cards, self._conceitos, conceito_id, SituacaoDoCard.SUSPENSO)
        for card in suspensos:
            card.reativar()
            self._cards.salvar(card)
        return [card.id for card in suspensos]


class CorrigirCard:
    def __init__(self, *, cards: RepositorioDeCards, ids: GeradorDeIds, relogio: Relogio) -> None:
        self._cards = cards
        self._ids = ids
        self._relogio = relogio

    def executar(
        self,
        *,
        card_id: CardId,
        frente: str,
        verso: str,
        detalhes: Mapping[str, Any] | None = None,
        tratar_como_novo: bool = False,
    ) -> None:
        card = _obter(self._cards, card_id)
        anterior = card.corrigir(
            conteudo=corrigido(card.conteudo, frente=frente, verso=verso, detalhes=detalhes),
            tratar_como_novo=tratar_como_novo,
            versao_id=VersaoId(self._ids.novo()),
            instante=self._relogio.agora(),
        )
        self._cards.guardar_versao(anterior)
        self._cards.salvar(card)


@dataclass(frozen=True)
class CardSuspenso:
    card_id: CardId
    conceito_id: ConceitoId
    conceito: str
    area: str | None
    frente: str
    verso: str
    tipo: str = "pergunta_resposta"
    detalhes: Mapping[str, Any] = field(default_factory=dict)


class ListarSuspensos:
    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self) -> list[CardSuspenso]:
        suspensos = self._cards.listar_por_situacao(situacao=SituacaoDoCard.SUSPENSO)
        resumos = self._conceitos.resumos({card.conceito_id for card in suspensos})
        linhas = []
        for card in suspensos:
            resumo = resumos.get(card.conceito_id)
            linhas.append(
                CardSuspenso(
                    card_id=card.id,
                    conceito_id=card.conceito_id,
                    conceito=resumo.nome if resumo else "",
                    area=resumo.area if resumo else None,
                    frente=card.conteudo.frente,
                    verso=card.conteudo.verso,
                    tipo=card.tipo.value,
                    detalhes=card.conteudo.detalhes,
                )
            )
        return linhas


def _do_conceito(
    cards: RepositorioDeCards,
    conceitos: ConsultaDeConceitos,
    conceito_id: ConceitoId,
    situacao: SituacaoDoCard,
) -> list[Card]:
    if conceitos.situacao_do(conceito_id) is None:
        raise ConceitoInexistente(conceito_id)
    # O que está no Arquivo não se mexe por aqui (ADR 0045).
    achados = cards.listar_do_conceito(conceito_id=conceito_id, situacao=situacao)
    return [card for card in achados if not card.arquivado]


def _obter(cards: RepositorioDeCards, card_id: CardId) -> Card:
    card = cards.obter(card_id)
    if card is None:
        raise CardNaoEncontrado(card_id)
    return card
