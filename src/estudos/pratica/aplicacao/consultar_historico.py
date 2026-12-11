"""Caso de uso: as revisões feitas num período, com id e instante (ADR 0043).

Serve de evidência: uma revisão feita está aqui; um horário reservado na agenda, não.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from estudos.compartilhado.pagina import ITENS_POR_PAGINA, Pagina, paginar
from estudos.compartilhado.periodo import Periodo
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.pratica.aplicacao.filtro_de_conceito import FiltroDeConceito
from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.parametros import ParametrosDeRevisao


@dataclass(frozen=True)
class RevisaoFeita:
    revisao_id: RevisaoId
    card_id: CardId
    conceito_id: ConceitoId
    conceito: str
    area: str | None
    nota: Nota
    revisada_em: datetime
    dia_de_estudo: date
    era_nova: bool


@dataclass(frozen=True)
class Historico:
    gerado_em: datetime
    periodo: Periodo
    historico_desde: date | None
    """O primeiro dia com alguma revisão. Antes dele não há dado, o que não é o mesmo que zero."""
    revisoes: Pagina[RevisaoFeita]


class ConsultarHistorico:
    def __init__(
        self,
        *,
        revisoes: RepositorioDeRevisoes,
        conceitos: ConsultaDeConceitos,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._revisoes = revisoes
        self._conceitos = conceitos
        self._relogio = relogio
        self._parametros = parametros

    def executar(
        self,
        *,
        de: date | None = None,
        ate: date | None = None,
        area: str | None = None,
        conceito_id: ConceitoId | None = None,
        pagina: int = 1,
        por_pagina: int = ITENS_POR_PAGINA,
    ) -> Historico:
        agora = self._relogio.agora()
        periodo = Periodo.pedido(de, ate, hoje=self._parametros.dia_de_estudo(agora))
        revisoes = self._revisoes.listar_no_periodo(de=periodo.de, ate=periodo.ate)
        resumos = self._conceitos.resumos({revisao.conceito_id for revisao in revisoes})
        filtro = FiltroDeConceito(area=area, conceito_id=conceito_id)

        feitas = []
        for revisao in revisoes:
            resumo = resumos.get(revisao.conceito_id)
            if not filtro.aceita(revisao.conceito_id, resumo):
                continue
            feitas.append(
                RevisaoFeita(
                    revisao_id=revisao.id,
                    card_id=revisao.card_id,
                    conceito_id=revisao.conceito_id,
                    conceito=resumo.nome if resumo else "",
                    area=resumo.area if resumo else None,
                    nota=revisao.nota,
                    revisada_em=revisao.revisada_em.astimezone(self._parametros.fuso),
                    dia_de_estudo=revisao.dia_de_estudo,
                    era_nova=revisao.era_nova,
                )
            )
        return Historico(
            gerado_em=agora.astimezone(self._parametros.fuso),
            periodo=periodo,
            historico_desde=self._revisoes.primeiro_dia_de_estudo(),
            revisoes=paginar(feitas, numero=pagina, por_pagina=por_pagina),
        )
