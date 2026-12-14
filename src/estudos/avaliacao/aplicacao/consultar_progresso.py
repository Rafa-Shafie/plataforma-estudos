"""Caso de uso: o Progresso do Rafael num recorte (ADR 0049).

Primeiro traz para o modelo de leitura o que Prática publicou desde a última vez; depois conta.
Todos os números saem daqui: a tela só mostra (ADR 0008). Tempo estudado não entra (ADR 0009).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from estudos.avaliacao.aplicacao.atualizar_respostas import AtualizarRespostas
from estudos.avaliacao.aplicacao.medidas import (
    AcertoPorConfianca,
    AproveitamentoDeArea,
    AproveitamentoDeConceito,
    por_area,
    por_conceito,
    por_confianca,
)
from estudos.avaliacao.aplicacao.portas import (
    Calendario,
    RepositorioDeRespostas,
    RevisoesPublicadas,
)
from estudos.avaliacao.dominio.progresso import (
    Aproveitamento,
    Recorte,
    Resposta,
    Volume,
    ano_da_retrospectiva,
    aproveitamento,
    inicio_do_recorte,
    primeiras_do_dia,
    volume,
)
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    ResumoDeConceito,
)
from estudos.pratica.contratos.card import CardId, ConsultaDeCards
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota

DIAS_NO_GRAFICO = 14
MAXIMO_DE_ENGANOS = 20

_SEGUROS = (Confianca.SEGURO, Confianca.CERTEZA)


@dataclass(frozen=True)
class Volumes:
    hoje: Volume
    semana: Volume
    mes: Volume
    ano: Volume


@dataclass(frozen=True)
class DiaDeRevisao:
    dia: date
    respostas: int
    cards: int


@dataclass(frozen=True)
class Engano:
    """Uma resposta em que a confiança marcada não bateu com o resultado. Sem o verso."""

    card_id: CardId
    frente: str
    conceito: str
    dia: date
    confianca: Confianca
    nota: Nota


@dataclass(frozen=True)
class Enganos:
    total: int
    itens: tuple[Engano, ...]
    """Os mais recentes."""


@dataclass(frozen=True)
class Progresso:
    hoje: date
    meta_de_novos: int
    volumes: Volumes
    ultimos_dias: tuple[DiaDeRevisao, ...]
    recorte: Recorte
    notas: Mapping[Nota, int]
    """Todas as respostas do recorte, repetições incluídas."""
    geral: Aproveitamento
    areas: tuple[AproveitamentoDeArea, ...]
    conceitos: tuple[AproveitamentoDeConceito, ...]
    confianca: tuple[AcertoPorConfianca, ...]
    sem_confianca: int
    achava_que_sabia: Enganos
    achava_que_nao: Enganos
    retrospectiva_do_ano: int | None
    """O ano da retrospectiva, enquanto ela está aberta (de 15/12 a 15/01)."""


class ConsultarProgresso:
    def __init__(
        self,
        *,
        publicadas: RevisoesPublicadas,
        respostas: RepositorioDeRespostas,
        conceitos: ConsultaDeConceitos,
        cards: ConsultaDeCards,
        relogio: Relogio,
        calendario: Calendario,
        meta_de_novos: int,
    ) -> None:
        self._atualizar = AtualizarRespostas(publicadas=publicadas, respostas=respostas)
        self._respostas = respostas
        self._conceitos = conceitos
        self._cards = cards
        self._relogio = relogio
        self._calendario = calendario
        self._meta_de_novos = meta_de_novos

    def executar(self, *, recorte: Recorte) -> Progresso:
        self._atualizar.executar()
        todas = self._respostas.listar()
        hoje = self._calendario.dia_de_estudo(self._relogio.agora())
        no_recorte = _desde(todas, inicio_do_recorte(recorte, hoje))
        primeiras = primeiras_do_dia(no_recorte)
        conceitos = self._conceitos.resumos({r.conceito_id for r in primeiras})
        return Progresso(
            hoje=hoje,
            meta_de_novos=self._meta_de_novos,
            volumes=_volumes(todas, hoje),
            ultimos_dias=_ultimos_dias(todas, hoje),
            recorte=recorte,
            notas={nota: sum(r.nota is nota for r in no_recorte) for nota in Nota},
            geral=aproveitamento(primeiras),
            areas=por_area(primeiras, conceitos),
            conceitos=por_conceito(primeiras, conceitos),
            confianca=por_confianca(primeiras),
            sem_confianca=sum(r.confianca is None for r in primeiras),
            achava_que_sabia=self._enganos(
                [r for r in primeiras if r.confianca in _SEGUROS and not r.acertou], conceitos
            ),
            retrospectiva_do_ano=ano_da_retrospectiva(hoje),
            achava_que_nao=self._enganos(
                [r for r in primeiras if r.confianca is Confianca.CHUTANDO and r.acertou],
                conceitos,
            ),
        )

    def _enganos(
        self,
        respostas: Sequence[Resposta],
        conceitos: Mapping[ConceitoId, ResumoDeConceito],
    ) -> Enganos:
        recentes = list(reversed(respostas))[:MAXIMO_DE_ENGANOS]
        frentes = self._cards.frentes({r.card_id for r in recentes})
        return Enganos(
            total=len(respostas),
            itens=tuple(
                Engano(
                    card_id=r.card_id,
                    frente=frentes[r.card_id],
                    conceito=conceitos[r.conceito_id].nome,
                    dia=r.dia_de_estudo,
                    confianca=r.confianca,
                    nota=r.nota,
                )
                for r in recentes
                if r.confianca is not None
            ),
        )


def _desde(respostas: Sequence[Resposta], inicio: date | None) -> list[Resposta]:
    return [r for r in respostas if inicio is None or r.dia_de_estudo >= inicio]


def _volumes(respostas: Sequence[Resposta], hoje: date) -> Volumes:
    def de(recorte: Recorte) -> Volume:
        return volume(_desde(respostas, inicio_do_recorte(recorte, hoje)))

    return Volumes(
        hoje=de(Recorte.HOJE),
        semana=de(Recorte.SEMANA),
        mes=de(Recorte.MES),
        ano=de(Recorte.ANO),
    )


def _ultimos_dias(respostas: Sequence[Resposta], hoje: date) -> tuple[DiaDeRevisao, ...]:
    dias = []
    for atras in range(DIAS_NO_GRAFICO - 1, -1, -1):
        dia = hoje - timedelta(days=atras)
        no_dia = volume(r for r in respostas if r.dia_de_estudo == dia)
        dias.append(DiaDeRevisao(dia=dia, respostas=no_dia.respostas, cards=no_dia.cards))
    return tuple(dias)
