"""Um conceito de mesmo nome e área é reaproveitado, não criado de novo (ADR 0040)."""

from __future__ import annotations

import pytest

from estudos.conhecimento.aplicacao.propor_conceito_sem_repetir import ProporConceitoSemRepetir
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    NivelDoConceito,
    SituacaoDeAprovacao,
)
from estudos.conhecimento.dominio.conceito import Conceito
from estudos.conhecimento.dominio.erros import NomeDeConceitoInvalido
from tests.conhecimento.aplicacao.fakes import RepositorioDeConceitosEmMemoria
from tests.fakes.comum import GeradorDeIdsSequencial


class _Cenario:
    def __init__(self) -> None:
        self.conceitos = RepositorioDeConceitosEmMemoria()
        self._ids = GeradorDeIdsSequencial()
        self.caso = ProporConceitoSemRepetir(conceitos=self.conceitos, ids=self._ids)

    def existente(
        self,
        nome: str,
        area: str | None = None,
        situacao: SituacaoDeAprovacao = SituacaoDeAprovacao.APROVADO,
    ) -> ConceitoId:
        conceito = Conceito(
            id=ConceitoId(self._ids.novo()), nome=nome, area=area, situacao=situacao
        )
        self.conceitos.salvar(conceito)
        return conceito.id

    def total(self) -> int:
        return sum(len(self.conceitos.listar(situacao=s)) for s in SituacaoDeAprovacao)


def test_sem_nada_igual_o_conceito_nasce_proposto() -> None:
    cenario = _Cenario()

    proposta = cenario.caso.executar(nome="Heap", area="Árvores", nivel=NivelDoConceito.BASICO)

    assert not proposta.reaproveitado
    criado = cenario.conceitos.obter(proposta.conceito_id)
    assert criado is not None
    assert criado.situacao is SituacaoDeAprovacao.PROPOSTO
    assert criado.nivel is NivelDoConceito.BASICO


@pytest.mark.parametrize("situacao", [SituacaoDeAprovacao.PROPOSTO, SituacaoDeAprovacao.APROVADO])
def test_mesmo_nome_e_area_ignorando_acento_maiuscula_e_espaco(
    situacao: SituacaoDeAprovacao,
) -> None:
    cenario = _Cenario()
    existente = cenario.existente("Rotação em AVL", "Árvores", situacao)

    proposta = cenario.caso.executar(
        nome="  rotacao   EM avl ", area="arvores", nivel=NivelDoConceito.AVANCADO
    )

    assert proposta.reaproveitado
    assert proposta.conceito_id == existente
    assert proposta.nome == "Rotação em AVL"
    assert cenario.total() == 1
    # O existente não muda, nem para ganhar o nível que faltava.
    conceito = cenario.conceitos.obter(existente)
    assert conceito is not None
    assert (conceito.nome, conceito.area, conceito.nivel) == ("Rotação em AVL", "Árvores", None)


@pytest.mark.parametrize(
    ("area_existente", "area_nova"),
    [("Estruturas de dados", "Memória"), ("Memória", None), (None, "Memória")],
)
def test_area_diferente_e_outro_conceito(area_existente: str | None, area_nova: str | None) -> None:
    cenario = _Cenario()
    cenario.existente("Heap", area_existente)

    proposta = cenario.caso.executar(nome="Heap", area=area_nova)

    assert not proposta.reaproveitado
    assert cenario.total() == 2


def test_nome_parecido_nao_e_o_mesmo_nome() -> None:
    cenario = _Cenario()
    cenario.existente("Heap binário")

    assert not cenario.caso.executar(nome="Heap", area=None).reaproveitado


def test_conceito_descartado_nao_e_reaproveitado() -> None:
    cenario = _Cenario()
    cenario.existente("Heap", situacao=SituacaoDeAprovacao.DESCARTADO)

    assert not cenario.caso.executar(nome="Heap", area=None).reaproveitado


def test_havendo_dois_iguais_o_aprovado_tem_preferencia() -> None:
    cenario = _Cenario()
    cenario.existente("Heap", situacao=SituacaoDeAprovacao.PROPOSTO)
    aprovado = cenario.existente("Heap", situacao=SituacaoDeAprovacao.APROVADO)

    assert cenario.caso.executar(nome="Heap", area=None).conceito_id == aprovado


def test_nome_invalido_e_recusado_sem_criar_nada() -> None:
    cenario = _Cenario()

    with pytest.raises(NomeDeConceitoInvalido):
        cenario.caso.executar(nome="   ", area=None)

    assert cenario.total() == 0
