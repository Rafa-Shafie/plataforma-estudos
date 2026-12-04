"""Regras do agregado Conceito."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.conhecimento.dominio.conceito import TAMANHO_MAXIMO_DO_NOME, Conceito
from estudos.conhecimento.dominio.erros import NomeDeConceitoInvalido, TransicaoDeConceitoInvalida

ID = ConceitoId(UUID(int=1))


def test_conceito_nasce_proposto() -> None:
    conceito = Conceito.propor(id=ID, nome="Rotação em AVL", area="Árvores")

    assert conceito.situacao is SituacaoDeAprovacao.PROPOSTO
    assert conceito.nome == "Rotação em AVL"
    assert conceito.area == "Árvores"


def test_area_e_opcional() -> None:
    assert Conceito.propor(id=ID, nome="Heap").area is None


def test_area_em_branco_vira_sem_area() -> None:
    assert Conceito.propor(id=ID, nome="Heap", area="   ").area is None


@pytest.mark.parametrize("nome", ["", "   ", "\n\t"])
def test_nome_vazio_e_recusado(nome: str) -> None:
    with pytest.raises(NomeDeConceitoInvalido):
        Conceito.propor(id=ID, nome=nome)


def test_nome_longo_demais_e_recusado() -> None:
    with pytest.raises(NomeDeConceitoInvalido):
        Conceito.propor(id=ID, nome="a" * (TAMANHO_MAXIMO_DO_NOME + 1))


@given(st.text(min_size=1, max_size=TAMANHO_MAXIMO_DO_NOME).filter(lambda t: t.strip() != ""))
def test_nome_valido_e_guardado_sem_espacos_nas_pontas(nome: str) -> None:
    assert Conceito.propor(id=ID, nome=nome).nome == nome.strip()


def test_proposto_pode_ser_aprovado() -> None:
    conceito = Conceito.propor(id=ID, nome="Heap")

    conceito.aprovar()

    assert conceito.situacao is SituacaoDeAprovacao.APROVADO


def test_proposto_pode_ser_descartado() -> None:
    conceito = Conceito.propor(id=ID, nome="Heap")

    conceito.descartar()

    assert conceito.situacao is SituacaoDeAprovacao.DESCARTADO


def test_conceito_aprovado_nunca_e_descartado() -> None:
    conceito = Conceito.propor(id=ID, nome="Heap")
    conceito.aprovar()

    with pytest.raises(TransicaoDeConceitoInvalida):
        conceito.descartar()

    assert conceito.situacao is SituacaoDeAprovacao.APROVADO


def test_conceito_aprovado_nao_e_aprovado_de_novo() -> None:
    conceito = Conceito.propor(id=ID, nome="Heap")
    conceito.aprovar()

    with pytest.raises(TransicaoDeConceitoInvalida):
        conceito.aprovar()


def test_conceito_descartado_nao_volta() -> None:
    conceito = Conceito.propor(id=ID, nome="Heap")
    conceito.descartar()

    with pytest.raises(TransicaoDeConceitoInvalida):
        conceito.aprovar()


def test_conceito_proposto_pode_ser_editado() -> None:
    conceito = Conceito.propor(id=ID, nome="Rotacao em AVL", area="Arvores")

    conceito.editar(nome="  Rotação em AVL ", area=" Árvores balanceadas ")

    assert conceito.nome == "Rotação em AVL"
    assert conceito.area == "Árvores balanceadas"
    assert conceito.situacao is SituacaoDeAprovacao.PROPOSTO


def test_editar_pode_tirar_a_area() -> None:
    conceito = Conceito.propor(id=ID, nome="Heap", area="Árvores")

    conceito.editar(nome="Heap", area="  ")

    assert conceito.area is None


def test_editar_com_nome_vazio_e_recusado_e_nada_muda() -> None:
    conceito = Conceito.propor(id=ID, nome="Heap", area="Árvores")

    with pytest.raises(NomeDeConceitoInvalido):
        conceito.editar(nome="  ", area="Outra")

    assert (conceito.nome, conceito.area) == ("Heap", "Árvores")


@pytest.mark.parametrize("decidir", [Conceito.aprovar, Conceito.descartar])
def test_conceito_decidido_nao_pode_ser_editado(decidir: Callable[[Conceito], None]) -> None:
    conceito = Conceito.propor(id=ID, nome="Heap")
    decidir(conceito)

    with pytest.raises(TransicaoDeConceitoInvalida):
        conceito.editar(nome="Outro nome", area=None)

    assert conceito.nome == "Heap"
