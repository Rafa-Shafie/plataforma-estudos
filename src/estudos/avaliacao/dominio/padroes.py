"""O padrão de erro (ADR 0054): o mesmo tipo de erro em conceitos diferentes."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.tentativa import Fonte, TentativaId, TipoDeErro

JANELA_EM_DIAS = 90
CONCEITOS_PARA_PADRAO = 3


@dataclass(frozen=True)
class Resultado:
    """Uma tentativa confirmada como Avaliação a guarda. `posicao` é a ordem da publicação."""

    posicao: int
    tentativa_id: TentativaId
    conceito_id: ConceitoId
    fonte: Fonte
    acertou: bool
    tipo_de_erro: TipoDeErro | None
    confianca: Confianca | None
    feita_em: date


@dataclass(frozen=True)
class Padrao:
    tipo: TipoDeErro
    conceito_ids: tuple[ConceitoId, ...]
    erros: int


def inicio_da_janela(hoje: date) -> date:
    """O primeiro dia dos últimos 90, contando hoje."""
    return hoje - timedelta(days=JANELA_EM_DIAS - 1)


def na_janela(resultados: Sequence[Resultado], hoje: date) -> list[Resultado]:
    desde = inicio_da_janela(hoje)
    return [r for r in resultados if desde <= r.feita_em <= hoje]


def padroes(resultados: Sequence[Resultado], hoje: date) -> list[Padrao]:
    """Os tipos de erro que se repetem, do que pega mais conceitos ao que pega menos."""
    recentes = na_janela(resultados, hoje)
    achados = []
    for tipo in TipoDeErro:
        deste = [r for r in recentes if r.tipo_de_erro is tipo]
        conceitos = tuple(dict.fromkeys(r.conceito_id for r in deste))
        if len(conceitos) >= CONCEITOS_PARA_PADRAO:
            achados.append(Padrao(tipo=tipo, conceito_ids=conceitos, erros=len(deste)))
    return sorted(achados, key=lambda p: (-len(p.conceito_ids), -p.erros))
