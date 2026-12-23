"""Caso de uso: o que está para revisar, sem entregar nenhuma pergunta nem resposta (ADR 0043)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from estudos.compartilhado.periodo import PeriodoInvalido
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.curriculo.contratos.curso import ConsultaDeCursos
from estudos.pratica.aplicacao.filtro_de_conceito import FiltroDeConceito, normalizar
from estudos.pratica.aplicacao.foco import foco_do_momento
from estudos.pratica.aplicacao.portas import (
    RepositorioDeCards,
    RepositorioDeRevisoes,
    RepositorioDoFoco,
)
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.parametros import ParametrosDeRevisao

MAXIMO_DE_DIAS_A_FRENTE = 60


@dataclass(frozen=True)
class RevisoesDoConceito:
    conceito_id: ConceitoId
    nome: str
    area: str | None
    vencidos: int
    aguardando: int
    novos_na_fila: int
    vencido_desde: date | None


@dataclass(frozen=True)
class DiaPrevisto:
    dia_de_estudo: date
    cards: int


@dataclass(frozen=True)
class PanoramaDeRevisoes:
    gerado_em: datetime
    dia_de_estudo: date
    vencidos: int
    aguardando: int
    proximo_vencimento: datetime | None
    feitas_hoje: int
    meta_de_novos_por_dia: int
    novos_disponiveis_hoje: int
    """Do app inteiro, não da área pedida. Com foco, só os das áreas dele (ADR 0059)."""
    novos_na_fila: int
    conceitos: tuple[RevisoesDoConceito, ...]
    """Na ordem em que a plataforma cobra: o vencimento mais antigo primeiro."""
    proximos_dias: tuple[DiaPrevisto, ...]
    """O que já está agendado para os dias seguintes. Cards novos não entram."""


class ConsultarRevisoes:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        revisoes: RepositorioDeRevisoes,
        conceitos: ConsultaDeConceitos,
        foco: RepositorioDoFoco,
        cursos: ConsultaDeCursos,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._cards = cards
        self._revisoes = revisoes
        self._conceitos = conceitos
        self._foco = foco
        self._cursos = cursos
        self._relogio = relogio
        self._parametros = parametros

    def executar(
        self,
        *,
        area: str | None = None,
        conceito_id: ConceitoId | None = None,
        dias: int = 7,
    ) -> PanoramaDeRevisoes:
        if not 1 <= dias <= MAXIMO_DE_DIAS_A_FRENTE:
            raise PeriodoInvalido(f"São de 1 a {MAXIMO_DE_DIAS_A_FRENTE} dias à frente.")
        agora = self._relogio.agora()
        hoje = self._parametros.dia_de_estudo(agora)
        fim_do_dia = self._parametros.fim_do_dia_de_estudo(agora)

        ativos = self._cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)
        feitas = self._revisoes.listar_no_periodo(de=hoje, ate=hoje)
        resumos = self._conceitos.resumos(
            {card.conceito_id for card in ativos} | {revisao.conceito_id for revisao in feitas}
        )
        filtro = FiltroDeConceito(area=area, conceito_id=conceito_id)
        escolhidos = [
            card
            for card in ativos
            if filtro.aceita(card.conceito_id, resumos.get(card.conceito_id))
        ]

        vencidos = [
            c for c in escolhidos if c.esta_vencido(agora=agora, fim_do_dia_de_estudo=fim_do_dia)
        ]
        aguardando = [
            c for c in escolhidos if c.esta_aguardando(agora=agora, fim_do_dia_de_estudo=fim_do_dia)
        ]
        novos = [c for c in escolhidos if c.e_novo]

        agendados = Counter(
            self._parametros.dia_de_estudo(c.agenda.vence_em)
            for c in escolhidos
            if c.agenda is not None
        )

        iniciados_hoje = self._revisoes.contar_novas_no_dia(hoje)
        foco = foco_do_momento(self._foco, self._cursos)
        areas = {conceito_id: resumo.area for conceito_id, resumo in resumos.items()}
        do_foco = sum(
            1 for c in ativos if c.e_novo and foco.inclui(c.conceito_id, areas.get(c.conceito_id))
        )
        restante = self._parametros.novos_da_sessao(iniciados_hoje=iniciados_hoje)

        return PanoramaDeRevisoes(
            gerado_em=agora.astimezone(self._parametros.fuso),
            dia_de_estudo=hoje,
            vencidos=len(vencidos),
            aguardando=len(aguardando),
            proximo_vencimento=min(
                (_vence_em(c).astimezone(self._parametros.fuso) for c in aguardando), default=None
            ),
            feitas_hoje=sum(
                1 for r in feitas if filtro.aceita(r.conceito_id, resumos.get(r.conceito_id))
            ),
            meta_de_novos_por_dia=self._parametros.meta_de_novos_por_dia,
            novos_disponiveis_hoje=min(restante, do_foco),
            novos_na_fila=len(novos),
            conceitos=self._por_conceito(vencidos, aguardando, novos),
            proximos_dias=tuple(
                DiaPrevisto(dia_de_estudo=dia, cards=agendados[dia])
                for dia in (hoje + timedelta(days=passo) for passo in range(1, dias + 1))
            ),
        )

    def _por_conceito(
        self, vencidos: list[Card], aguardando: list[Card], novos: list[Card]
    ) -> tuple[RevisoesDoConceito, ...]:
        ids = {card.conceito_id for card in (*vencidos, *aguardando, *novos)}
        resumos = self._conceitos.resumos(ids)
        linhas = []
        for conceito_id in ids:
            resumo = resumos.get(conceito_id)
            meus_vencidos = [c for c in vencidos if c.conceito_id == conceito_id]
            linhas.append(
                RevisoesDoConceito(
                    conceito_id=conceito_id,
                    nome=resumo.nome if resumo else "",
                    area=resumo.area if resumo else None,
                    vencidos=len(meus_vencidos),
                    aguardando=sum(1 for c in aguardando if c.conceito_id == conceito_id),
                    novos_na_fila=sum(1 for c in novos if c.conceito_id == conceito_id),
                    vencido_desde=min(
                        (self._parametros.dia_de_estudo(_vence_em(c)) for c in meus_vencidos),
                        default=None,
                    ),
                )
            )
        linhas.sort(
            key=lambda linha: (
                linha.vencido_desde or date.max,
                -linha.vencidos,
                normalizar(linha.nome),
                linha.conceito_id,
            )
        )
        return tuple(linhas)


def _vence_em(card: Card) -> datetime:
    assert card.agenda is not None, "só card respondido vence"
    return card.agenda.vence_em
