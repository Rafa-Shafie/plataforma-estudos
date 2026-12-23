"""Revisão: o registro permanente de uma resposta do Rafael a um card."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda


@dataclass(frozen=True)
class AgendaAnterior:
    """A agenda que o card tinha antes da resposta; `agenda` é None se o card era novo.

    Existe para a revisão poder ser desfeita (ADR 0032). Uma revisão sem isto, de antes do
    desfazer existir, não se desfaz.
    """

    agenda: EstadoDeAgenda | None


@dataclass(frozen=True)
class Revisao:
    """Nunca é apagada nem editada: é o histórico que alimenta métricas e a F6 (ADR 0009).

    O `dia_de_estudo` fica gravado, para o histórico não mudar se a hora de virada mudar.
    A `confianca` é a marcada antes de revelar; fica vazia se o Rafael pulou (ADR 0037).
    Desfazer a resposta só a marca como **anulada**: ela continua aqui, mas não conta (ADR 0032).
    """

    id: RevisaoId
    card_id: CardId
    conceito_id: ConceitoId
    nota: Nota
    revisada_em: datetime
    dia_de_estudo: date
    era_nova: bool
    confianca: Confianca | None = None
    agenda_anterior: AgendaAnterior | None = None
    anulada_em: datetime | None = None
    aquecimento: bool = False
    """Foi respondida no aquecimento (ADR 0062); vale como qualquer outra."""
