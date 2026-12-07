"""A busca que o assistente usa antes de propor, com as frentes dos cards (ADR 0027)."""

from __future__ import annotations

from datetime import timedelta

from estudos.conhecimento.contratos.conceito import NivelDoConceito, SituacaoDeAprovacao
from estudos.pratica.aplicacao.consultar_conceitos import (
    MAXIMO_DE_CONCEITOS_NA_CONSULTA,
    ConsultarConceitos,
)
from estudos.pratica.contratos.card import OrigemDoCard
from tests.pratica.aplicacao.cenario import Cenario


def _caso(cenario: Cenario) -> ConsultarConceitos:
    return ConsultarConceitos(cards=cenario.cards, conceitos=cenario.conceitos)


def test_traz_o_conceito_com_as_frentes_dos_cards_propostos_e_ativos() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(nome="Heap")
    cenario.card_ativo(conceito_id, "Ativo?")
    cenario.relogio.avancar(timedelta(minutes=1))
    cenario.cards_propostos(conceito_id, "Proposto?")
    [descartado] = cenario.cards_propostos(conceito_id, "Descartado?")
    cenario.descartar_card().executar(card_id=descartado)

    resultado = _caso(cenario).executar(termo="heap")

    [heap] = resultado.conceitos
    assert (heap.conceito_id, heap.nome, heap.situacao) == (
        conceito_id,
        "Heap",
        SituacaoDeAprovacao.APROVADO,
    )
    assert heap.frentes == ("Ativo?", "Proposto?")
    assert resultado.ficaram_de_fora == 0


def test_o_nivel_vai_junto() -> None:
    cenario = Cenario()
    cenario.conceitos.propor(nome="Heap", area=None, nivel=NivelDoConceito.INTERMEDIARIO)

    [heap] = _caso(cenario).executar(termo="").conceitos

    assert heap.nivel is NivelDoConceito.INTERMEDIARIO


def test_devolve_no_maximo_o_limite_e_conta_o_que_ficou_de_fora() -> None:
    cenario = Cenario()
    for numero in range(MAXIMO_DE_CONCEITOS_NA_CONSULTA + 3):
        cenario.conceito(nome=f"conceito {numero:03}")

    resultado = _caso(cenario).executar(termo="")

    assert len(resultado.conceitos) == MAXIMO_DE_CONCEITOS_NA_CONSULTA
    assert resultado.ficaram_de_fora == 3


def test_o_nivel_aparece_nas_propostas_e_vem_do_formulario() -> None:
    cenario = Cenario()

    cenario.propor_conceito_com_cards().executar(
        nome="Heap",
        area=None,
        nivel=NivelDoConceito.BASICO,
        cards=[],
        origem=OrigemDoCard.MANUAL,
    )

    [proposta] = cenario.listar_propostas().executar()
    assert proposta.nivel is NivelDoConceito.BASICO
