"""Os despejos de um período, sem o texto (ADR 0043)."""

from __future__ import annotations

from datetime import date, time, timedelta

import pytest

from estudos.compartilhado.pagina import PaginaInvalida
from estudos.compartilhado.periodo import PeriodoInvalido
from estudos.ingestao.aplicacao.listar_despejos import ListarDespejos
from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from estudos.pratica.dominio.parametros import ParametrosDeRevisao
from tests.fakes.comum import RelogioFixo
from tests.ingestao.aplicacao.fakes import RepositorioDeDespejosEmMemoria
from tests.ingestao.contrato_da_listagem import AGORA, DIA, ContratoDaListagemDeDespejos, despejo
from tests.pratica.aplicacao.cenario import SAO_PAULO


class TestListagemEmMemoria(ContratoDaListagemDeDespejos):
    @pytest.fixture
    def despejos(self) -> RepositorioDeDespejos:
        return RepositorioDeDespejosEmMemoria()


def _listar(repositorio: RepositorioDeDespejos) -> ListarDespejos:
    return ListarDespejos(
        despejos=repositorio,
        calendario=ParametrosDeRevisao(
            limite_de_novos_por_dia=10, fuso=SAO_PAULO, virada_do_dia=time(3, 0)
        ),
        relogio=RelogioFixo(AGORA),
    )


def test_sem_periodo_traz_os_ultimos_sete_dias_com_as_contagens_e_sem_o_texto() -> None:
    repositorio = RepositorioDeDespejosEmMemoria()
    repositorio.salvar(despejo(1))
    repositorio.salvar(despejo(2, dia=DIA - timedelta(days=7)))  # fora dos sete dias

    resultado = _listar(repositorio).executar()

    assert (resultado.periodo.de, resultado.periodo.ate) == (date(2026, 12, 1), DIA)
    [feito] = resultado.despejos.itens
    assert (feito.despejo_id.int, feito.conceitos, feito.cards) == (1, 1, 2)
    assert not hasattr(feito, "texto")
    assert feito.registrado_em.utcoffset() == timedelta(hours=-3)
    assert feito.registrado_em == AGORA


def test_sai_em_paginas() -> None:
    repositorio = RepositorioDeDespejosEmMemoria()
    for numero in (1, 2, 3):
        repositorio.salvar(despejo(numero, minutos=numero))

    segunda = _listar(repositorio).executar(pagina=2, por_pagina=2).despejos

    assert (segunda.total, segunda.numero, segunda.paginas) == (3, 2, 2)
    assert [d.despejo_id.int for d in segunda.itens] == [3]


def test_recusa_periodo_invertido_e_pagina_grande_demais() -> None:
    listar = _listar(RepositorioDeDespejosEmMemoria())

    with pytest.raises(PeriodoInvalido):
        listar.executar(de=DIA, ate=DIA - timedelta(days=1))
    with pytest.raises(PaginaInvalida):
        listar.executar(por_pagina=201)
