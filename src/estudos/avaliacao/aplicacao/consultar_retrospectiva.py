"""Caso de uso: a retrospectiva de um ano (ADR 0049).

Reaproveita as contas do Progresso, só que sobre o ano inteiro, e acrescenta o que só o ano mostra:
os meses e quantos dias teve revisão. Conta dias, nunca tempo estudado (ADR 0009).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from estudos.avaliacao.aplicacao.atualizar_respostas import AtualizarRespostas
from estudos.avaliacao.aplicacao.medidas import (
    AcertoPorConfianca,
    AproveitamentoDeArea,
    por_area,
    por_confianca,
)
from estudos.avaliacao.aplicacao.portas import (
    Calendario,
    RepositorioDeRespostas,
    RevisoesPublicadas,
)
from estudos.avaliacao.dominio.progresso import (
    Aproveitamento,
    Faixa,
    Resposta,
    Volume,
    ano_da_retrospectiva,
    aproveitamento,
    primeiras_do_dia,
    volume,
)
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConsultaDeConceitos
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.nota import Nota

MAXIMO_DE_AREAS = 3
_SEGUROS = (Confianca.SEGURO, Confianca.CERTEZA)


@dataclass(frozen=True)
class MesDeRevisao:
    mes: int
    respostas: int
    cards: int


@dataclass(frozen=True)
class Retrospectiva:
    ano: int
    em_epoca: bool
    """O ano está no período em que a retrospectiva aparece (de 15/12 a 15/01)."""
    volume: Volume
    dias_com_revisao: int
    primeiro_dia: date | None
    ultimo_dia: date | None
    meses: tuple[MesDeRevisao, ...]
    notas: Mapping[Nota, int]
    geral: Aproveitamento
    onde_foi_melhor: tuple[AproveitamentoDeArea, ...]
    """As áreas em faixa "bem", da melhor para a pior."""
    pede_atencao: tuple[AproveitamentoDeArea, ...]
    """As áreas em "mal" ou "mais ou menos", da pior para a melhor."""
    conceitos_revisados: int
    confianca: tuple[AcertoPorConfianca, ...]
    achava_que_sabia: int
    achava_que_nao: int


class ConsultarRetrospectiva:
    def __init__(
        self,
        *,
        publicadas: RevisoesPublicadas,
        respostas: RepositorioDeRespostas,
        conceitos: ConsultaDeConceitos,
        relogio: Relogio,
        calendario: Calendario,
    ) -> None:
        self._atualizar = AtualizarRespostas(publicadas=publicadas, respostas=respostas)
        self._respostas = respostas
        self._conceitos = conceitos
        self._relogio = relogio
        self._calendario = calendario

    def executar(self, *, ano: int | None = None) -> Retrospectiva:
        """Sem `ano`, o da época da retrospectiva ou, fora dela, o ano corrente."""
        self._atualizar.executar()
        hoje = self._calendario.dia_de_estudo(self._relogio.agora())
        da_epoca = ano_da_retrospectiva(hoje)
        ano = ano if ano is not None else (da_epoca or hoje.year)
        do_ano = [r for r in self._respostas.listar() if r.dia_de_estudo.year == ano]
        primeiras = primeiras_do_dia(do_ano)
        conceitos = self._conceitos.resumos({r.conceito_id for r in primeiras})
        areas = [a for a in por_area(primeiras, conceitos) if a.aproveitamento.respostas]
        dias = sorted({r.dia_de_estudo for r in do_ano})
        return Retrospectiva(
            ano=ano,
            em_epoca=ano == da_epoca,
            volume=volume(do_ano),
            dias_com_revisao=len(dias),
            primeiro_dia=dias[0] if dias else None,
            ultimo_dia=dias[-1] if dias else None,
            meses=tuple(_mes(do_ano, mes) for mes in range(1, 13)),
            notas={nota: sum(r.nota is nota for r in do_ano) for nota in Nota},
            geral=aproveitamento(primeiras),
            onde_foi_melhor=tuple(
                reversed([a for a in areas if a.aproveitamento.faixa is Faixa.BEM])
            )[:MAXIMO_DE_AREAS],
            pede_atencao=tuple(
                a for a in areas if a.aproveitamento.faixa in (Faixa.MAL, Faixa.MAIS_OU_MENOS)
            )[:MAXIMO_DE_AREAS],
            conceitos_revisados=len({r.conceito_id for r in do_ano}),
            confianca=por_confianca(primeiras),
            achava_que_sabia=sum(r.confianca in _SEGUROS and not r.acertou for r in primeiras),
            achava_que_nao=sum(r.confianca is Confianca.CHUTANDO and r.acertou for r in primeiras),
        )


def _mes(respostas: Sequence[Resposta], mes: int) -> MesDeRevisao:
    do_mes = volume(r for r in respostas if r.dia_de_estudo.month == mes)
    return MesDeRevisao(mes=mes, respostas=do_mes.respostas, cards=do_mes.cards)
