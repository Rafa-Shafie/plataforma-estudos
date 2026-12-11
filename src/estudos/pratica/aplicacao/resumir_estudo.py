"""Caso de uso: o que foi revisado num período, só em contagens (ADR 0043 e ADR 0008).

Não há domínio nem retenção aqui (chegam na F3), nem tempo estudado, que não é métrica.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime

from estudos.compartilhado.periodo import Periodo
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    ResumoDeConceito,
)
from estudos.pratica.aplicacao.filtro_de_conceito import FiltroDeConceito, normalizar
from estudos.pratica.aplicacao.portas import RepositorioDeCards, RepositorioDeRevisoes
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Aprovador, Card, SituacaoDoCard
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from estudos.pratica.dominio.revisao import Revisao

QUANTOS_COM_DIFICULDADE = 10
DIFICEIS = (Nota.ERREI, Nota.DIFICIL)


@dataclass(frozen=True)
class DiaDeRevisoes:
    dia_de_estudo: date
    revisoes: int
    novos: int


@dataclass(frozen=True)
class AreaRevisada:
    area: str | None
    revisoes: int
    errei: int
    dificil: int


@dataclass(frozen=True)
class ConceitoDificil:
    conceito_id: ConceitoId
    nome: str
    area: str | None
    revisoes: int
    errei: int
    dificil: int


@dataclass(frozen=True)
class CardDificil:
    card_id: CardId
    conceito_id: ConceitoId
    frente: str
    """Só a pergunta: o verso nunca sai por aqui."""
    revisoes: int
    errei: int
    dificil: int


@dataclass(frozen=True)
class Entradas:
    """Quem passou a valer no período. Aprovações anteriores à ADR 0042 não têm registro."""

    pela_politica: int
    pelo_rafael: int
    """Um a um ou aprovando a fila de uma vez."""
    pela_conferencia: int = 0
    """Entraram depois do parecer de um segundo modelo (ADR 0046)."""


@dataclass(frozen=True)
class SituacaoDosCards:
    """Como os cards estão agora, e não no período."""

    ativos: int
    esperando_aprovacao: int
    descartados: int
    suspensos: int
    arquivados: int
    """Guardados pelo Rafael; não entram nas outras contagens (ADR 0045)."""


@dataclass(frozen=True)
class ResumoDeEstudo:
    gerado_em: datetime
    periodo: Periodo
    historico_desde: date | None
    revisoes: int
    cards_novos_iniciados: int
    por_nota: dict[Nota, int]
    por_dia: tuple[DiaDeRevisoes, ...]
    """Do começo do histórico até hoje: dia fora disso não aparece como zero."""
    por_area: tuple[AreaRevisada, ...]
    conceitos_com_mais_dificuldade: tuple[ConceitoDificil, ...]
    cards_com_mais_dificuldade: tuple[CardDificil, ...]
    entraram: Entradas
    """No app inteiro: o filtro de área não vale aqui, como em `cards`."""
    cards: SituacaoDosCards


class ResumirEstudo:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        revisoes: RepositorioDeRevisoes,
        conceitos: ConsultaDeConceitos,
        relogio: Relogio,
        parametros: ParametrosDeRevisao,
    ) -> None:
        self._cards = cards
        self._revisoes = revisoes
        self._conceitos = conceitos
        self._relogio = relogio
        self._parametros = parametros

    def executar(
        self, *, de: date | None = None, ate: date | None = None, area: str | None = None
    ) -> ResumoDeEstudo:
        agora = self._relogio.agora()
        hoje = self._parametros.dia_de_estudo(agora)
        periodo = Periodo.pedido(de, ate, hoje=hoje)
        desde = self._revisoes.primeiro_dia_de_estudo()

        todas = self._revisoes.listar_no_periodo(de=periodo.de, ate=periodo.ate)
        resumos = self._conceitos.resumos({revisao.conceito_id for revisao in todas})
        filtro = FiltroDeConceito(area=area)
        revisoes = [r for r in todas if filtro.aceita(r.conceito_id, resumos.get(r.conceito_id))]
        notas = Counter(r.nota for r in revisoes)
        ativos = self._cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)
        suspensos = self._cards.listar_por_situacao(situacao=SituacaoDoCard.SUSPENSO)

        return ResumoDeEstudo(
            gerado_em=agora.astimezone(self._parametros.fuso),
            periodo=periodo,
            historico_desde=desde,
            revisoes=len(revisoes),
            cards_novos_iniciados=sum(1 for r in revisoes if r.era_nova),
            por_nota={nota: notas[nota] for nota in Nota},
            por_dia=_por_dia(revisoes, periodo, desde=desde, hoje=hoje),
            por_area=_por_area(revisoes, resumos),
            conceitos_com_mais_dificuldade=_conceitos_dificeis(revisoes, resumos),
            cards_com_mais_dificuldade=self._cards_dificeis(revisoes),
            entraram=self._entradas((*ativos, *suspensos), periodo),
            cards=SituacaoDosCards(
                ativos=len(ativos),
                esperando_aprovacao=self._quantos(SituacaoDoCard.PROPOSTO),
                descartados=self._quantos(SituacaoDoCard.DESCARTADO),
                suspensos=len(suspensos),
                arquivados=len(self._cards.listar_arquivados()),
            ),
        )

    def _entradas(self, aprovados: Sequence[Card], periodo: Periodo) -> Entradas:
        quem = Counter(
            card.aprovacao.por
            for card in aprovados
            if card.aprovacao is not None
            and periodo.de <= self._parametros.dia_de_estudo(card.aprovacao.em) <= periodo.ate
        )
        return Entradas(
            pela_politica=quem[Aprovador.POLITICA],
            pelo_rafael=quem[Aprovador.RAFAEL] + quem[Aprovador.LOTE],
            pela_conferencia=quem[Aprovador.CONFERENCIA],
        )

    def _quantos(self, situacao: SituacaoDoCard) -> int:
        return len(self._cards.listar_por_situacao(situacao=situacao))

    def _cards_dificeis(self, revisoes: Sequence[Revisao]) -> tuple[CardDificil, ...]:
        escolhidos = []
        for card_id, notas in _mais_dificeis(revisoes, lambda r: r.card_id):
            card = self._cards.obter(card_id)
            if card is None:
                continue
            escolhidos.append(
                CardDificil(
                    card_id=card_id,
                    conceito_id=card.conceito_id,
                    frente=card.conteudo.frente,
                    revisoes=notas.total(),
                    errei=notas[Nota.ERREI],
                    dificil=notas[Nota.DIFICIL],
                )
            )
        return tuple(escolhidos)


def _mais_dificeis[Chave](
    revisoes: Sequence[Revisao], chave: Callable[[Revisao], Chave]
) -> list[tuple[Chave, Counter[Nota]]]:
    """Quem teve mais "errei", depois mais "difícil". Sem nenhum dos dois, fica de fora."""
    grupos: dict[Chave, Counter[Nota]] = {}
    for revisao in revisoes:
        grupos.setdefault(chave(revisao), Counter())[revisao.nota] += 1
    dificeis = [item for item in grupos.items() if any(item[1][nota] for nota in DIFICEIS)]
    dificeis.sort(key=lambda item: (-item[1][Nota.ERREI], -item[1][Nota.DIFICIL], str(item[0])))
    return dificeis[:QUANTOS_COM_DIFICULDADE]


def _conceitos_dificeis(
    revisoes: Sequence[Revisao], resumos: Mapping[ConceitoId, ResumoDeConceito]
) -> tuple[ConceitoDificil, ...]:
    linhas = []
    for conceito_id, notas in _mais_dificeis(revisoes, lambda r: r.conceito_id):
        resumo = resumos.get(conceito_id)
        linhas.append(
            ConceitoDificil(
                conceito_id=conceito_id,
                nome=resumo.nome if resumo else "",
                area=resumo.area if resumo else None,
                revisoes=notas.total(),
                errei=notas[Nota.ERREI],
                dificil=notas[Nota.DIFICIL],
            )
        )
    return tuple(linhas)


def _por_dia(
    revisoes: Sequence[Revisao], periodo: Periodo, *, desde: date | None, hoje: date
) -> tuple[DiaDeRevisoes, ...]:
    if desde is None:
        return ()
    feitas = Counter(r.dia_de_estudo for r in revisoes)
    novas = Counter(r.dia_de_estudo for r in revisoes if r.era_nova)
    return tuple(
        DiaDeRevisoes(dia_de_estudo=dia, revisoes=feitas[dia], novos=novas[dia])
        for dia in periodo.dias()
        if desde <= dia <= hoje
    )


def _por_area(
    revisoes: Sequence[Revisao], resumos: Mapping[ConceitoId, ResumoDeConceito]
) -> tuple[AreaRevisada, ...]:
    grupos: dict[str | None, Counter[Nota]] = {}
    for revisao in revisoes:
        resumo = resumos.get(revisao.conceito_id)
        grupos.setdefault(resumo.area if resumo else None, Counter())[revisao.nota] += 1
    return tuple(
        AreaRevisada(
            area=area,
            revisoes=notas.total(),
            errei=notas[Nota.ERREI],
            dificil=notas[Nota.DIFICIL],
        )
        for area, notas in sorted(grupos.items(), key=lambda item: normalizar(item[0] or ""))
    )
