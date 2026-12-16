"""Eventos que Prática publica para os outros contextos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from estudos.compartilhado.evento import EventoDeDominio
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro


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
    revisao_id: RevisaoId | None = None
    """Qual revisão foi; vazio nos eventos de antes do desfazer (ADR 0052)."""


@dataclass(frozen=True, kw_only=True)
class RevisaoDesfeita(EventoDeDominio):
    """O Rafael desfez a última resposta: a revisão fica anulada e não conta mais (ADR 0032)."""

    revisao_id: RevisaoId
    card_id: CardId
    conceito_id: ConceitoId


@dataclass(frozen=True, kw_only=True)
class TentativaConfirmada(EventoDeDominio):
    """O Rafael confirmou o resultado de uma questão (ADR 0054). Vai sem o nome da atividade."""

    tentativa_id: TentativaId
    conceito_id: ConceitoId
    fonte: Fonte
    acertou: bool
    tipo_de_erro: TipoDeErro | None
    confianca: Confianca | None
    feita_em: date


@dataclass(frozen=True, kw_only=True)
class TentativaAnulada(EventoDeDominio):
    """Uma tentativa confirmada foi descartada e deixa de contar (ADR 0054)."""

    tentativa_id: TentativaId
    conceito_id: ConceitoId
