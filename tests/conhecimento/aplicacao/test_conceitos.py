"""Casos de uso de Conhecimento, com fakes das portas."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.aplicacao.consulta_de_conceitos import ConsultaDeConceitosPeloRepositorio
from estudos.conhecimento.aplicacao.decidir_proposta_de_conceito import (
    AprovarConceito,
    DescartarConceito,
)
from estudos.conhecimento.aplicacao.erros import ConceitoNaoEncontrado
from estudos.conhecimento.aplicacao.listar_conceitos import ConceitoListado, ListarConceitos
from estudos.conhecimento.aplicacao.propor_conceito import ProporConceito
from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.erros import TransicaoDeConceitoInvalida
from tests.conhecimento.aplicacao.fakes import RepositorioDeConceitosEmMemoria
from tests.fakes.comum import GeradorDeIdsSequencial


def test_propor_conceito_guarda_o_conceito_como_proposto() -> None:
    repositorio = RepositorioDeConceitosEmMemoria()
    propor = ProporConceito(conceitos=repositorio, ids=GeradorDeIdsSequencial())

    conceito_id = propor.executar(nome="Rotação em AVL", area="Árvores")

    conceito = repositorio.obter(conceito_id)
    assert conceito is not None
    assert conceito.nome == "Rotação em AVL"
    assert conceito.situacao is SituacaoDeAprovacao.PROPOSTO


def test_aprovar_conceito() -> None:
    repositorio = RepositorioDeConceitosEmMemoria()
    conceito_id = ProporConceito(conceitos=repositorio, ids=GeradorDeIdsSequencial()).executar(
        nome="Heap"
    )

    AprovarConceito(conceitos=repositorio).executar(conceito_id=conceito_id)

    conceito = repositorio.obter(conceito_id)
    assert conceito is not None
    assert conceito.situacao is SituacaoDeAprovacao.APROVADO


def test_descartar_conceito_proposto() -> None:
    repositorio = RepositorioDeConceitosEmMemoria()
    conceito_id = ProporConceito(conceitos=repositorio, ids=GeradorDeIdsSequencial()).executar(
        nome="Heap"
    )

    DescartarConceito(conceitos=repositorio).executar(conceito_id=conceito_id)

    conceito = repositorio.obter(conceito_id)
    assert conceito is not None
    assert conceito.situacao is SituacaoDeAprovacao.DESCARTADO


def test_conceito_aprovado_nao_pode_ser_descartado_pelo_caso_de_uso() -> None:
    repositorio = RepositorioDeConceitosEmMemoria()
    conceito_id = ProporConceito(conceitos=repositorio, ids=GeradorDeIdsSequencial()).executar(
        nome="Heap"
    )
    AprovarConceito(conceitos=repositorio).executar(conceito_id=conceito_id)

    with pytest.raises(TransicaoDeConceitoInvalida):
        DescartarConceito(conceitos=repositorio).executar(conceito_id=conceito_id)


@pytest.mark.parametrize("caso_de_uso", [AprovarConceito, DescartarConceito])
def test_decidir_conceito_inexistente(
    caso_de_uso: type[AprovarConceito] | type[DescartarConceito],
) -> None:
    inexistente = ConceitoId(UUID(int=99))

    with pytest.raises(ConceitoNaoEncontrado):
        caso_de_uso(conceitos=RepositorioDeConceitosEmMemoria()).executar(conceito_id=inexistente)


def test_listar_conceitos_devolve_so_a_situacao_pedida() -> None:
    repositorio = RepositorioDeConceitosEmMemoria()
    propor = ProporConceito(conceitos=repositorio, ids=GeradorDeIdsSequencial())
    heap = propor.executar(nome="Heap", area="Árvores")
    avl = propor.executar(nome="AVL")
    AprovarConceito(conceitos=repositorio).executar(conceito_id=heap)

    propostos = ListarConceitos(conceitos=repositorio).executar(
        situacao=SituacaoDeAprovacao.PROPOSTO
    )
    aprovados = ListarConceitos(conceitos=repositorio).executar(
        situacao=SituacaoDeAprovacao.APROVADO
    )

    assert propostos == (
        ConceitoListado(
            conceito_id=avl, nome="AVL", area=None, situacao=SituacaoDeAprovacao.PROPOSTO
        ),
    )
    assert aprovados == (
        ConceitoListado(
            conceito_id=heap, nome="Heap", area="Árvores", situacao=SituacaoDeAprovacao.APROVADO
        ),
    )


def test_consulta_informa_a_situacao_do_conceito() -> None:
    repositorio = RepositorioDeConceitosEmMemoria()
    conceito_id = ProporConceito(conceitos=repositorio, ids=GeradorDeIdsSequencial()).executar(
        nome="Heap"
    )
    consulta = ConsultaDeConceitosPeloRepositorio(conceitos=repositorio)

    assert consulta.situacao_do(conceito_id) is SituacaoDeAprovacao.PROPOSTO

    AprovarConceito(conceitos=repositorio).executar(conceito_id=conceito_id)

    assert consulta.situacao_do(conceito_id) is SituacaoDeAprovacao.APROVADO


def test_consulta_de_conceito_inexistente_devolve_none() -> None:
    consulta = ConsultaDeConceitosPeloRepositorio(conceitos=RepositorioDeConceitosEmMemoria())

    assert consulta.situacao_do(ConceitoId(UUID(int=99))) is None
