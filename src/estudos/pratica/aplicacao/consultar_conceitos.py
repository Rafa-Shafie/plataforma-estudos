"""Caso de uso: achar conceitos e ver as frentes dos cards deles (ADR 0027).

Serve ao assistente, antes de propor, para não criar conceito nem card repetido.
"""

from __future__ import annotations

from dataclasses import dataclass

from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.dominio.card import SituacaoDoCard

MAXIMO_DE_CONCEITOS_NA_CONSULTA = 50


@dataclass(frozen=True)
class ConceitoEncontrado:
    conceito_id: ConceitoId
    nome: str
    area: str | None
    nivel: NivelDoConceito | None
    situacao: SituacaoDeAprovacao
    frentes: tuple[str, ...]


@dataclass(frozen=True)
class ResultadoDaConsulta:
    conceitos: tuple[ConceitoEncontrado, ...]
    ficaram_de_fora: int
    """Quantos conceitos combinavam além do limite: vale refinar o termo."""


class ConsultarConceitos:
    def __init__(self, *, cards: RepositorioDeCards, conceitos: ConsultaDeConceitos) -> None:
        self._cards = cards
        self._conceitos = conceitos

    def executar(self, *, termo: str) -> ResultadoDaConsulta:
        encontrados = self._conceitos.buscar(termo)
        mostrados = encontrados[:MAXIMO_DE_CONCEITOS_NA_CONSULTA]
        return ResultadoDaConsulta(
            conceitos=tuple(
                ConceitoEncontrado(
                    conceito_id=resumo.conceito_id,
                    nome=resumo.nome,
                    area=resumo.area,
                    nivel=resumo.nivel,
                    situacao=resumo.situacao,
                    frentes=self._frentes(resumo.conceito_id),
                )
                for resumo in mostrados
            ),
            ficaram_de_fora=len(encontrados) - len(mostrados),
        )

    def _frentes(self, conceito_id: ConceitoId) -> tuple[str, ...]:
        """Dos cards que valem, estão suspensos ou esperam decisão, do mais antigo ao mais novo."""
        cards = [
            card
            for situacao in (
                SituacaoDoCard.ATIVO,
                SituacaoDoCard.SUSPENSO,
                SituacaoDoCard.PROPOSTO,
            )
            for card in self._cards.listar_do_conceito(conceito_id=conceito_id, situacao=situacao)
        ]
        cards.sort(key=lambda card: (card.criado_em, card.id))
        return tuple(card.conteudo.frente for card in cards)
