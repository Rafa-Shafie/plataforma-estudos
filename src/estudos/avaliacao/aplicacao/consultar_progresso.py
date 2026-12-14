"""Caso de uso: o Progresso do Rafael num recorte (ADR 0049).

Primeiro traz para o modelo de leitura o que Prática publicou desde a última vez; depois conta.
Todos os números saem daqui: a tela só mostra (ADR 0008). Tempo estudado não entra (ADR 0009).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from estudos.avaliacao.aplicacao.portas import (
    Calendario,
    RepositorioDeRespostas,
    RevisaoPublicada,
    RevisoesPublicadas,
)
from estudos.avaliacao.dominio.progresso import (
    Aproveitamento,
    Faixa,
    Recorte,
    Resposta,
    Volume,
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

FOLGA_DE_LEITURA = 100
"""Quantas posições reler: uma transação lenta pode confirmar depois de uma posição maior."""
DIAS_NO_GRAFICO = 14
MAXIMO_DE_ENGANOS = 20

_ORDEM_DA_FAIXA = {
    Faixa.MAL: 0,
    Faixa.MAIS_OU_MENOS: 1,
    Faixa.BEM: 2,
    Faixa.DADOS_INSUFICIENTES: 3,
}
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
        self._publicadas = publicadas
        self._respostas = respostas
        self._conceitos = conceitos
        self._cards = cards
        self._relogio = relogio
        self._calendario = calendario
        self._meta_de_novos = meta_de_novos

    def executar(self, *, recorte: Recorte) -> Progresso:
        self._atualizar_modelo_de_leitura()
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
            areas=_por_area(primeiras, conceitos),
            conceitos=_por_conceito(primeiras, conceitos),
            confianca=tuple(
                AcertoPorConfianca(
                    grau, aproveitamento([r for r in primeiras if r.confianca is grau])
                )
                for grau in Confianca
            ),
            sem_confianca=sum(r.confianca is None for r in primeiras),
            achava_que_sabia=self._enganos(
                [r for r in primeiras if r.confianca in _SEGUROS and not r.acertou], conceitos
            ),
            achava_que_nao=self._enganos(
                [r for r in primeiras if r.confianca is Confianca.CHUTANDO and r.acertou],
                conceitos,
            ),
        )

    def _atualizar_modelo_de_leitura(self) -> None:
        desde = max(0, self._respostas.ultima_posicao() - FOLGA_DE_LEITURA)
        self._respostas.registrar([_resposta(p) for p in self._publicadas.a_partir_de(desde)])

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


def _resposta(publicada: RevisaoPublicada) -> Resposta:
    evento = publicada.evento
    return Resposta(
        posicao=publicada.posicao,
        card_id=evento.card_id,
        conceito_id=evento.conceito_id,
        nota=evento.nota,
        confianca=evento.confianca,
        dia_de_estudo=evento.dia_de_estudo,
        era_nova=evento.era_nova,
        respondida_em=evento.ocorreu_em,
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


def _do_pior_ao_melhor(medido: Aproveitamento, nome: str) -> tuple[int, int, str]:
    return (_ORDEM_DA_FAIXA[medido.faixa], medido.percentual or 0, nome.casefold())


def _por_area(
    respostas: Sequence[Resposta], conceitos: Mapping[ConceitoId, ResumoDeConceito]
) -> tuple[AproveitamentoDeArea, ...]:
    grupos: dict[str | None, list[Resposta]] = {}
    for resposta in respostas:
        grupos.setdefault(conceitos[resposta.conceito_id].area, []).append(resposta)
    areas = [AproveitamentoDeArea(area, aproveitamento(grupo)) for area, grupo in grupos.items()]
    return tuple(sorted(areas, key=lambda a: _do_pior_ao_melhor(a.aproveitamento, a.area or "")))


def _por_conceito(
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
