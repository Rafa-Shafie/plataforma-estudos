"""O despejo de ponta a ponta no Postgres: três esquemas numa transação (ADR 0029)."""

from __future__ import annotations

from datetime import time

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from estudos.conhecimento.contratos.conceito import NivelDoConceito
from estudos.ingestao.aplicacao.registrar_despejo import ConceitoNovoDoDespejo
from estudos.plataforma.composicao import Aplicacao
from estudos.pratica.adaptadores.saida.agendador_fsrs import AgendadorFsrs
from estudos.pratica.contratos.card import CardProposto
from estudos.pratica.dominio.erros import ConteudoDeCardInvalido
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import GeradorDeIdsSequencial, RelogioFixo
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO

pytestmark = pytest.mark.integracao

TABELAS = (
    "ingestao.despejo",
    "ingestao.proposta_do_despejo",
    "conhecimento.conceito",
    "pratica.card",
)


def _aplicacao(fabrica: sessionmaker[Session]) -> Aplicacao:
    return Aplicacao(
        fabrica=fabrica,
        relogio=RelogioFixo(MEIO_DIA),
        ids=GeradorDeIdsSequencial(),
        agendador=AgendadorFsrs(retencao_desejada=0.9),
        parametros=ParametrosDeRevisao(
            limite_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
    )


def _linhas(fabrica: sessionmaker[Session]) -> list[int]:
    with fabrica() as sessao:
        return [
            sessao.execute(text(f"select count(*) from {tabela}")).scalar_one()
            for tabela in TABELAS
        ]


def _conceito(nome: str, *cards: CardProposto) -> ConceitoNovoDoDespejo:
    return ConceitoNovoDoDespejo(nome=nome, nivel=NivelDoConceito.BASICO, cards=cards)


def test_o_despejo_grava_texto_propostas_e_a_ligacao(fabrica: sessionmaker[Session]) -> None:
    aplicacao = _aplicacao(fabrica)
    heap = _conceito("Heap", CardProposto(frente="O que é?", verso="Uma árvore."))

    with aplicacao.transacao() as casos:
        casos.registrar_despejo().executar(texto="Heap é árvore.", conceitos_novos=[heap])
    with aplicacao.transacao() as casos:
        de_novo = casos.registrar_despejo().executar(texto="Heap é árvore.", conceitos_novos=[heap])
        [encontrado] = casos.consultar_conceitos().executar(termo="heap").conceitos

    assert de_novo.ja_registrado
    assert _linhas(fabrica) == [1, 2, 1, 1]
    assert encontrado.nivel is NivelDoConceito.BASICO
    assert encontrado.frentes == ("O que é?",)


def test_um_card_invalido_no_meio_nao_deixa_nada(fabrica: sessionmaker[Session]) -> None:
    bom = _conceito("Heap", CardProposto(frente="O que é?", verso="Uma árvore."))
    ruim = _conceito("Pilha", CardProposto(frente="sem verso", verso=""))

    with pytest.raises(ConteudoDeCardInvalido), _aplicacao(fabrica).transacao() as casos:
        casos.registrar_despejo().executar(texto="t", conceitos_novos=[bom, ruim])

    assert _linhas(fabrica) == [0, 0, 0, 0]


def test_um_segundo_despejo_reaproveita_o_conceito_de_mesmo_nome(
    fabrica: sessionmaker[Session],
) -> None:
    aplicacao = _aplicacao(fabrica)

    with aplicacao.transacao() as casos:
        primeiro = casos.registrar_despejo().executar(
            texto="aula 1",
            conceitos_novos=[_conceito("Heap", CardProposto(frente="O que é?", verso="a"))],
        )
    with aplicacao.transacao() as casos:
        segundo = casos.registrar_despejo().executar(
            texto="aula 2",
            conceitos_novos=[_conceito("heap", CardProposto(frente="Custo?", verso="b"))],
        )

    assert [c.conceito_id for c in segundo.conceitos_reaproveitados] == list(primeiro.conceito_ids)
    assert segundo.conceito_ids == ()
    assert _linhas(fabrica) == [2, 3, 1, 2]
