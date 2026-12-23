"""O aquecimento e a trava leve (ADR 0062): o que lembrar antes e do que avisar."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from enum import StrEnum

from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Card
from estudos.pratica.dominio.revisao import Revisao

MAXIMO_DE_CARDS_NO_AQUECIMENTO = 5
"""Por dia de estudo."""

_COM_DIFICULDADE = (Nota.ERREI, Nota.DIFICIL)


class MotivoDeAtencao(StrEnum):
    NAO_TESTADO = "nao_testado"
    ERROU = "errou"
    """ "Errei" na última resposta."""


def escolher_para_aquecer(
    candidatos: Sequence[Card], ultimas: Mapping[CardId, Revisao], *, quantos: int
) -> list[Card]:
    """Primeiro os com "errei" ou "difícil" na última resposta, depois os respondidos há mais tempo.

    `ultimas` tem a última revisão válida de cada candidato.
    """

    def ordem(card: Card) -> tuple[bool, float, str]:
        ultima = ultimas[card.id]
        return (
            ultima.nota not in _COM_DIFICULDADE,
            ultima.revisada_em.timestamp(),
            str(card.id),
        )

    return sorted(candidatos, key=ordem)[: max(0, quantos)]


def motivo_de_atencao(ultima: Revisao | None, *, tem_tentativa: bool) -> MotivoDeAtencao | None:
    """Se um pré-requisito pede aviso. `ultima` é a revisão mais recente do conceito."""
    if ultima is None:
        return None if tem_tentativa else MotivoDeAtencao.NAO_TESTADO
    return MotivoDeAtencao.ERROU if ultima.nota is Nota.ERREI else None
