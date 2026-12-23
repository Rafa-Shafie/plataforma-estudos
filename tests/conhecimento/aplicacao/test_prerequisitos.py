"""Ligar, tirar e consultar pré-requisitos (ADR 0062), sem banco."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.aplicacao.erros import (
    CicloDePrerequisitos,
    ConceitoNaoEncontrado,
    PrerequisitoNaoEncontrado,
    PrerequisitosDemais,
)
from estudos.conhecimento.aplicacao.portas import RepositorioDePrerequisitos
from estudos.conhecimento.aplicacao.prerequisitos import (
    MAXIMO_DE_LIGACOES_POR_PEDIDO,
    ConsultarPrerequisitos,
    DesfechoDaLigacao,
    LigarPrerequisito,
    LigarPrerequisitosDoAssistente,
    PedidoDeLigacao,
    TirarPrerequisito,
)
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.conhecimento.dominio.conceito import Conceito
from tests.conhecimento.aplicacao.fakes import (
    RepositorioDeConceitosEmMemoria,
    RepositorioDePrerequisitosEmMemoria,
)
from tests.conhecimento.contrato_dos_prerequisitos import (
    A,
    B,
    C,
    ContratoDoRepositorioDePrerequisitos,
)


class TestRepositorioDePrerequisitosEmMemoria(ContratoDoRepositorioDePrerequisitos):
    @pytest.fixture
    def prerequisitos(self) -> RepositorioDePrerequisitos:
        return RepositorioDePrerequisitosEmMemoria()


class Cenario:
    """A = Heap, B = Árvore, C = Vetor, todos propostos."""

    def __init__(self) -> None:
        self.conceitos = RepositorioDeConceitosEmMemoria()
        self.prerequisitos = RepositorioDePrerequisitosEmMemoria()
        for conceito_id, nome in ((A, "Heap"), (B, "Árvore"), (C, "Vetor")):
            self.conceitos.salvar(Conceito.propor(id=conceito_id, nome=nome))

    def ligar(self, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> None:
        LigarPrerequisito(prerequisitos=self.prerequisitos, conceitos=self.conceitos).executar(
            conceito_id=conceito_id, prerequisito_id=prerequisito_id
        )

    def tirar(self, conceito_id: ConceitoId, prerequisito_id: ConceitoId) -> None:
        TirarPrerequisito(prerequisitos=self.prerequisitos).executar(
            conceito_id=conceito_id, prerequisito_id=prerequisito_id
        )

    def assistente(self, *pares: tuple[ConceitoId, ConceitoId]) -> list[DesfechoDaLigacao]:
        caso = LigarPrerequisitosDoAssistente(
            prerequisitos=self.prerequisitos, conceitos=self.conceitos
        )
        return [f.desfecho for f in caso.executar([PedidoDeLigacao(a, b) for a, b in pares])]

    def consultar(self) -> ConsultarPrerequisitos:
        return ConsultarPrerequisitos(prerequisitos=self.prerequisitos, conceitos=self.conceitos)

    def descartar(self, conceito_id: ConceitoId) -> None:
        conceito = self.conceitos.obter(conceito_id)
        assert conceito is not None
        conceito.descartar()
        self.conceitos.salvar(conceito)


def test_a_ligacao_aparece_dos_dois_lados() -> None:
    cenario = Cenario()

    cenario.ligar(A, B)

    do_heap = cenario.consultar().do_conceito(A)
    da_arvore = cenario.consultar().do_conceito(B)
    assert [c.nome for c in do_heap.precisa_de] == ["Árvore"]
    assert [c.nome for c in da_arvore.base_para] == ["Heap"]
    assert list(da_arvore.precisa_de) == []


@pytest.mark.parametrize(("conceito", "prerequisito"), [(A, A), (B, A), (C, A)])
def test_recusa_o_ciclo_direto_e_o_indireto(conceito: ConceitoId, prerequisito: ConceitoId) -> None:
    cenario = Cenario()
    cenario.ligar(A, B)
    cenario.ligar(B, C)

    with pytest.raises(CicloDePrerequisitos):
        cenario.ligar(conceito, prerequisito)


def test_tirar_guarda_a_ligacao_e_ele_pode_devolver() -> None:
    cenario = Cenario()
    cenario.ligar(A, B)

    cenario.tirar(A, B)
    tirado = cenario.consultar().do_conceito(A)
    cenario.ligar(A, B)

    assert ([c.nome for c in tirado.precisa_de], [c.nome for c in tirado.tirados]) == (
        [],
        ["Árvore"],
    )
    assert [c.nome for c in cenario.consultar().do_conceito(A).precisa_de] == ["Árvore"]


def test_a_ligacao_tirada_nao_conta_para_o_ciclo_e_devolve_la_confere_de_novo() -> None:
    cenario = Cenario()
    cenario.ligar(A, B)
    cenario.tirar(A, B)
    cenario.ligar(B, A)

    with pytest.raises(CicloDePrerequisitos):
        cenario.ligar(A, B)


def test_tirar_o_que_nao_esta_ligado_da_erro() -> None:
    with pytest.raises(PrerequisitoNaoEncontrado):
        Cenario().tirar(A, B)


def test_conceito_descartado_nao_se_liga_e_as_ligacoes_dele_somem() -> None:
    cenario = Cenario()
    cenario.ligar(A, B)

    cenario.descartar(B)

    assert list(cenario.consultar().do_conceito(A).precisa_de) == []
    assert list(cenario.consultar().todas().ligadas) == []
    with pytest.raises(ConceitoNaoEncontrado):
        cenario.ligar(C, B)
    with pytest.raises(ConceitoNaoEncontrado):
        cenario.consultar().do_conceito(B)


def test_o_assistente_recebe_um_desfecho_por_ligacao() -> None:
    cenario = Cenario()
    cenario.ligar(A, C)
    cenario.tirar(A, C)
    desconhecido = ConceitoId(UUID(int=404))

    desfechos = cenario.assistente((A, B), (A, B), (B, A), (A, C), (A, desconhecido))

    assert desfechos == [
        DesfechoDaLigacao.LIGADO,
        DesfechoDaLigacao.JA_LIGADO,
        DesfechoDaLigacao.FECHARIA_CICLO,
        DesfechoDaLigacao.REMOVIDO_POR_ELE,
        DesfechoDaLigacao.CONCEITO_NAO_ENCONTRADO,
    ]


def test_o_assistente_tem_limite_por_pedido() -> None:
    with pytest.raises(PrerequisitosDemais):
        Cenario().assistente(*[(A, B)] * (MAXIMO_DE_LIGACOES_POR_PEDIDO + 1))


def test_a_consulta_de_um_conceito_traz_as_duas_direcoes() -> None:
    cenario = Cenario()
    cenario.ligar(A, B)
    cenario.ligar(B, C)

    do_meio = cenario.consultar().todas(B).ligadas
    de_uma_ponta = cenario.consultar().todas(C).ligadas

    assert [(x.conceito.nome, x.prerequisito.nome) for x in do_meio] == [
        ("Heap", "Árvore"),
        ("Árvore", "Vetor"),
    ]
    assert [x.conceito.nome for x in de_uma_ponta] == ["Árvore"]
