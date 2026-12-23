"""Nível de evidência e dificuldade recente (ADR 0062). São contagens, não domínio."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from estudos.avaliacao.dominio.padroes import Resultado
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.nota import Nota

MINIMO_PARA_FIRME = 5
"""Respostas e tentativas somadas."""
MINIMO_DE_DIAS_PARA_FIRME = 2
JANELA_DE_DIFICULDADE_EM_DIAS = 30


class NivelDeEvidencia(StrEnum):
    NAO_TESTADO = "nao_testado"
    POUCA = "pouca_evidencia"
    FIRME = "estimativa_firme"


@dataclass(frozen=True)
class Evidencia:
    nivel: NivelDeEvidencia
    respostas: int
    dias: int


@dataclass(frozen=True)
class Dificuldade:
    errei: int
    dificil: int


def evidencia(
    conceito_id: ConceitoId, respostas: Sequence[Resposta], resultados: Sequence[Resultado]
) -> Evidencia:
    """Recebe o que não foi anulado: respostas de revisão e tentativas confirmadas."""
    dias = [r.dia_de_estudo for r in respostas if r.conceito_id == conceito_id]
    dias += [r.feita_em for r in resultados if r.conceito_id == conceito_id]
    total, distintos = len(dias), len(set(dias))
    if total == 0:
        nivel = NivelDeEvidencia.NAO_TESTADO
    elif total >= MINIMO_PARA_FIRME and distintos >= MINIMO_DE_DIAS_PARA_FIRME:
        nivel = NivelDeEvidencia.FIRME
    else:
        nivel = NivelDeEvidencia.POUCA
    return Evidencia(nivel=nivel, respostas=total, dias=distintos)


def dificuldade(conceito_id: ConceitoId, respostas: Sequence[Resposta], hoje: date) -> Dificuldade:
    """Quantos "errei" e "difícil" nos últimos 30 dias de estudo, contando hoje."""
    desde = hoje - timedelta(days=JANELA_DE_DIFICULDADE_EM_DIAS - 1)
    notas = [
        r.nota
        for r in respostas
        if r.conceito_id == conceito_id and desde <= r.dia_de_estudo <= hoje
    ]
    return Dificuldade(errei=notas.count(Nota.ERREI), dificil=notas.count(Nota.DIFICIL))
