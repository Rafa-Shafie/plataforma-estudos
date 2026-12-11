"""Casos de uso do Arquivo (ADR 0045): guardar uma área e trazê-la de volta.

São atos do Rafael, só na PWA: nenhuma ferramenta do MCP chega aqui.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConsultaDeConceitos
from estudos.pratica.aplicacao.filtro_de_conceito import normalizar
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.card import Card, SituacaoDoCard

GUARDAVEIS = (SituacaoDoCard.PROPOSTO, SituacaoDoCard.ATIVO, SituacaoDoCard.SUSPENSO)


@dataclass(frozen=True)
class CardsDaArea:
    area: str | None
    """None: conceito sem área."""
    cards: int


@dataclass(frozen=True)
class PainelDoArquivo:
    em_uso: tuple[CardsDaArea, ...]
    arquivadas: tuple[CardsDaArea, ...]


class ConsultarArquivo:
    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self) -> PainelDoArquivo:
        """Quantos cards há em cada área, fora e dentro do Arquivo, em ordem de nome."""
        return PainelDoArquivo(
            em_uso=self._por_area(_em_uso(self._cards)),
            arquivadas=self._por_area(self._cards.listar_arquivados()),
        )

    def _por_area(self, cards: Sequence[Card]) -> tuple[CardsDaArea, ...]:
        areas = _areas(cards, self._conceitos)
        contagem = Counter(areas)
        ordem = sorted(contagem, key=lambda area: normalizar(area or ""))
        return tuple(CardsDaArea(area=area, cards=contagem[area]) for area in ordem)


class ArquivarAreas:
    def __init__(
        self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos, relogio: Relogio
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._relogio = relogio

    def executar(self, *, areas: Collection[str | None]) -> list[CardId]:
        """Guarda os cards das áreas escolhidas. Devolve quais foram."""
        agora = self._relogio.agora()
        cards = _das_areas(_em_uso(self._cards), areas, self._conceitos)
        for card in cards:
            card.arquivar(agora)
            self._cards.salvar(card)
        return [card.id for card in cards]


class TrazerDeVolta:
    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self, *, areas: Collection[str | None]) -> list[CardId]:
        """Tira do Arquivo os cards das áreas escolhidas. Devolve quais foram."""
        cards = _das_areas(self._cards.listar_arquivados(), areas, self._conceitos)
        for card in cards:
            card.trazer_de_volta()
            self._cards.salvar(card)
        return [card.id for card in cards]


def _em_uso(cards: RepositorioDeCards) -> list[Card]:
    return [
        card for situacao in GUARDAVEIS for card in cards.listar_por_situacao(situacao=situacao)
    ]


def _areas(cards: Sequence[Card], conceitos: ConsultaDeConceitos) -> list[str | None]:
    """A área de cada card, na mesma ordem."""
    resumos = conceitos.resumos({card.conceito_id for card in cards})
    return [
        resumos[card.conceito_id].area if card.conceito_id in resumos else None for card in cards
    ]


def _das_areas(
    cards: Sequence[Card], areas: Collection[str | None], conceitos: ConsultaDeConceitos
) -> list[Card]:
    return [
        card for card, area in zip(cards, _areas(cards, conceitos), strict=True) if area in areas
    ]
