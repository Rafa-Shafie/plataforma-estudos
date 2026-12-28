"""A rota que o Painel lê (ADR 0066): só a contagem de revisões por dia.

Quem entra é decidido em `plataforma/acesso.py`, por um AUD que só abre este caminho.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from datetime import date, datetime
from typing import Protocol

from fastapi import APIRouter, Response
from pydantic import BaseModel

from estudos.compartilhado.periodo import PeriodoInvalido
from estudos.pratica.aplicacao.contar_revisoes_por_dia import ContarRevisoesPorDia

ERROS_HTTP: Mapping[type[Exception], int] = {PeriodoInvalido: 422}


class CasosDeUsoDoPainel(Protocol):
    def contar_revisoes_por_dia(self) -> ContarRevisoesPorDia: ...


Transacao = Callable[[], AbstractContextManager[CasosDeUsoDoPainel]]


class DiaDoPainelOut(BaseModel):
    dia: date
    revisoes: int


class DiasDoPainelOut(BaseModel):
    fuso: str
    gerado_em: datetime
    historico_desde: date | None
    dias: list[DiaDoPainelOut]


def criar_router(transacao: Transacao) -> APIRouter:
    router = APIRouter(tags=["Integrações"])

    @router.get("/integracoes/painel/dias")
    def dias_do_painel(de: date, ate: date, resposta: Response) -> DiasDoPainelOut:
        """Revisões por dia de estudo (vira às 03:00), de `de` a `ate`, no máximo 62 dias."""
        with transacao() as casos:
            contagem = casos.contar_revisoes_por_dia().executar(de=de, ate=ate)
        resposta.headers["Cache-Control"] = "no-store"
        return DiasDoPainelOut(
            fuso=contagem.fuso,
            gerado_em=contagem.gerado_em,
            historico_desde=contagem.historico_desde,
            dias=[DiaDoPainelOut(dia=d.dia, revisoes=d.revisoes) for d in contagem.dias],
        )

    return router
