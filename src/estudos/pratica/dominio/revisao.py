"""Revisão: o registro permanente de uma resposta do Rafael a um card."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.nota import Nota


@dataclass(frozen=True)
class Revisao:
    """Nunca é alterada nem apagada: é o histórico que alimenta métricas e a F6 (ADR 0009).

    O `dia_de_estudo` fica gravado, para o histórico não mudar se a hora de virada mudar.
    """

    id: RevisaoId
    card_id: CardId
    conceito_id: ConceitoId
    nota: Nota
    revisada_em: datetime
    dia_de_estudo: date
    era_nova: bool
