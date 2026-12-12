"""Eventos que Prática publica para os outros contextos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from estudos.compartilhado.evento import EventoDeDominio
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota


@dataclass(frozen=True, kw_only=True)
class RevisaoRegistrada(EventoDeDominio):
    """O Rafael respondeu um card. Avaliação usa isto para estimar o domínio do conceito.

    `confianca` é a marcada antes de revelar, ou nada se ele pulou (ADR 0037).
    """

    card_id: CardId
    conceito_id: ConceitoId
    nota: Nota
    dia_de_estudo: date
    era_nova: bool
    confianca: Confianca | None
