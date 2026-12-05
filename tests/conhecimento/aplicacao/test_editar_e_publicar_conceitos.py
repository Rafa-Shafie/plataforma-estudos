"""Editar conceito e o que Conhecimento publica a outros contextos (consulta e comandos)."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.aplicacao.comandos_de_conceitos import (
    ComandosDeConceitosPelosCasosDeUso,
)
from estudos.conhecimento.aplicacao.consulta_de_conceitos import ConsultaDeConceitosPeloRepositorio
from estudos.conhecimento.aplicacao.editar_conceito import EditarConceito
from estudos.conhecimento.aplicacao.erros import ConceitoNaoEncontrado
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ResumoDeConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.erros import NomeDeConceitoInvalido, TransicaoDeConceitoInvalida
from tests.conhecimento.aplicacao.fakes import RepositorioDeConceitosEmMemoria
from tests.fakes.comum import GeradorDeIdsSequencial

INEXISTENTE = ConceitoId(UUID(int=404))


@pytest.fixture
def repositorio() -> RepositorioDeConceitosEmMemoria:
    return RepositorioDeConceitosEmMemoria()


@pytest.fixture
def comandos(repositorio: RepositorioDeConceitosEmMemoria) -> ComandosDeConceitosPelosCasosDeUso:
    return ComandosDeConceitosPelosCasosDeUso(conceitos=repositorio, ids=GeradorDeIdsSequencial())


def test_editar_conceito_proposto(
    repositorio: RepositorioDeConceitosEmMemoria, comandos: ComandosDeConceitosPelosCasosDeUso
) -> None:
    conceito_id = comandos.propor(nome="Rotacao AVL", area=None)

    EditarConceito(conceitos=repositorio).executar(
        conceito_id=conceito_id, nome="Rotação em AVL", area="Árvores"
    )

    conceito = repositorio.obter(conceito_id)
    assert conceito is not None
    assert (conceito.nome, conceito.area) == ("Rotação em AVL", "Árvores")


def test_editar_conceito_inexistente(repositorio: RepositorioDeConceitosEmMemoria) -> None:
    with pytest.raises(ConceitoNaoEncontrado):
        EditarConceito(conceitos=repositorio).executar(
            conceito_id=INEXISTENTE, nome="Heap", area=None
        )


def test_editar_conceito_aprovado_e_recusado(
    repositorio: RepositorioDeConceitosEmMemoria, comandos: ComandosDeConceitosPelosCasosDeUso
) -> None:
    conceito_id = comandos.propor(nome="Heap", area=None)
    comandos.aprovar(conceito_id)

    with pytest.raises(TransicaoDeConceitoInvalida):
        EditarConceito(conceitos=repositorio).executar(
            conceito_id=conceito_id, nome="Outro", area=None
        )


def test_comandos_seguem_as_regras_de_conhecimento(
    repositorio: RepositorioDeConceitosEmMemoria, comandos: ComandosDeConceitosPelosCasosDeUso
) -> None:
    aprovado = comandos.propor(nome="Heap", area="Árvores")
    descartado = comandos.propor(nome="Pilha", area=None)

    comandos.aprovar(aprovado)
    comandos.descartar(descartado)

    assert [c.situacao for c in map(repositorio.obter, (aprovado, descartado)) if c] == [
        SituacaoDeAprovacao.APROVADO,
        SituacaoDeAprovacao.DESCARTADO,
    ]
    with pytest.raises(TransicaoDeConceitoInvalida):
        comandos.descartar(aprovado)  # aprovado nunca é descartado (ADR 0011)
    with pytest.raises(ConceitoNaoEncontrado):
        comandos.aprovar(INEXISTENTE)
    with pytest.raises(NomeDeConceitoInvalido):
        comandos.propor(nome=" ", area=None)


def test_consulta_devolve_resumos_dos_que_existem(
    repositorio: RepositorioDeConceitosEmMemoria, comandos: ComandosDeConceitosPelosCasosDeUso
) -> None:
    heap = comandos.propor(nome="Heap", area="Árvores")
    comandos.aprovar(heap)
    consulta = ConsultaDeConceitosPeloRepositorio(conceitos=repositorio)

    resumos = consulta.resumos({heap, INEXISTENTE})

    assert resumos == {
        heap: ResumoDeConceito(
            conceito_id=heap, nome="Heap", area="Árvores", situacao=SituacaoDeAprovacao.APROVADO
        )
    }
    assert consulta.resumos(set()) == {}


def test_consulta_lista_os_propostos_por_nome(
    repositorio: RepositorioDeConceitosEmMemoria, comandos: ComandosDeConceitosPelosCasosDeUso
) -> None:
    pilha = comandos.propor(nome="pilha", area=None)
    fila = comandos.propor(nome="Fila", area=None)
    comandos.aprovar(comandos.propor(nome="Árvore", area=None))

    propostos = ConsultaDeConceitosPeloRepositorio(conceitos=repositorio).propostos()

    assert [r.conceito_id for r in propostos] == [fila, pilha]
