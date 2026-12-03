"""Listar cards por situação: é o que a tela de aprovação mostra (ADR 0019)."""

from __future__ import annotations

from estudos.pratica.aplicacao.listar_cards import CardListado
from estudos.pratica.aplicacao.propor_cards import CardProposto
from estudos.pratica.dominio.card import OrigemDoCard, SituacaoDoCard
from tests.pratica.aplicacao.cenario import MEIO_DIA, Cenario


def test_lista_os_propostos_com_o_que_a_tela_de_aprovacao_precisa() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    [card_id] = cenario.propor_cards().executar(
        conceito_id=conceito_id,
        cards=[CardProposto(frente="O que é um heap?", verso="Árvore com a propriedade de heap.")],
        origem=OrigemDoCard.DESPEJO,
    )

    propostos = cenario.listar_cards().executar(situacao=SituacaoDoCard.PROPOSTO)

    assert propostos == (
        CardListado(
            card_id=card_id,
            conceito_id=conceito_id,
            frente="O que é um heap?",
            verso="Árvore com a propriedade de heap.",
            origem=OrigemDoCard.DESPEJO,
            situacao=SituacaoDoCard.PROPOSTO,
            criado_em=MEIO_DIA,
        ),
    )


def test_aprovar_tira_o_card_dos_propostos_e_poe_nos_ativos() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    assert cenario.listar_cards().executar(situacao=SituacaoDoCard.PROPOSTO) == ()
    ativos = cenario.listar_cards().executar(situacao=SituacaoDoCard.ATIVO)
    assert [card.card_id for card in ativos] == [card_id]


def test_sem_cards_na_situacao_devolve_vazio() -> None:
    assert Cenario().listar_cards().executar(situacao=SituacaoDoCard.DESCARTADO) == ()
