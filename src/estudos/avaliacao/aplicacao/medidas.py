"""Aproveitamento agrupado por área, por conceito e por grau de confiança (ADR 0049)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from estudos.avaliacao.dominio.progresso import Aproveitamento, Faixa, Resposta, aproveitamento
from estudos.conhecimento.contratos.conceito import ConceitoId, ResumoDeConceito
from estudos.pratica.contratos.confianca import Confianca

_ORDEM_DA_FAIXA = {
    Faixa.MAL: 0,
    Faixa.MAIS_OU_MENOS: 1,
    Faixa.BEM: 2,
    Faixa.DADOS_INSUFICIENTES: 3,
}


@dataclass(frozen=True)
class AproveitamentoDeArea:
    area: str | None
    aproveitamento: Aproveitamento


@dataclass(frozen=True)
class AproveitamentoDeConceito:
    conceito_id: ConceitoId
    nome: str
    area: str | None
    aproveitamento: Aproveitamento


@dataclass(frozen=True)
class AcertoPorConfianca:
    confianca: Confianca
    aproveitamento: Aproveitamento


def _do_pior_ao_melhor(medido: Aproveitamento, nome: str) -> tuple[int, int, str]:
    return (_ORDEM_DA_FAIXA[medido.faixa], medido.percentual or 0, nome.casefold())


def por_area(
    respostas: Sequence[Resposta], conceitos: Mapping[ConceitoId, ResumoDeConceito]
) -> tuple[AproveitamentoDeArea, ...]:
    """Do pior ao melhor; "dados insuficientes" por último."""
    grupos: dict[str | None, list[Resposta]] = {}
    for resposta in respostas:
        grupos.setdefault(conceitos[resposta.conceito_id].area, []).append(resposta)
    areas = [AproveitamentoDeArea(area, aproveitamento(grupo)) for area, grupo in grupos.items()]
    return tuple(sorted(areas, key=lambda a: _do_pior_ao_melhor(a.aproveitamento, a.area or "")))


def por_conceito(
    respostas: Sequence[Resposta], conceitos: Mapping[ConceitoId, ResumoDeConceito]
) -> tuple[AproveitamentoDeConceito, ...]:
    grupos: dict[ConceitoId, list[Resposta]] = {}
    for resposta in respostas:
        grupos.setdefault(resposta.conceito_id, []).append(resposta)
    achados = [
        AproveitamentoDeConceito(
            conceito_id=conceito_id,
            nome=conceitos[conceito_id].nome,
            area=conceitos[conceito_id].area,
            aproveitamento=aproveitamento(grupo),
        )
        for conceito_id, grupo in grupos.items()
    ]
    return tuple(sorted(achados, key=lambda c: _do_pior_ao_melhor(c.aproveitamento, c.nome)))


def por_confianca(respostas: Sequence[Resposta]) -> tuple[AcertoPorConfianca, ...]:
    """Um item para cada um dos quatro graus, mesmo sem resposta."""
    return tuple(
        AcertoPorConfianca(grau, aproveitamento([r for r in respostas if r.confianca is grau]))
        for grau in Confianca
    )
