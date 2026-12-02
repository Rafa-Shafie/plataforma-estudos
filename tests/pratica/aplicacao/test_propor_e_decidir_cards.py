"""Propor, aprovar e descartar cards: o portão de aprovação do Rafael (ADR 0019)."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.erros import (
    CardNaoEncontrado,
    ConceitoDescartado,
    ConceitoInexistente,
    ConceitoNaoAprovado,
)
from estudos.pratica.aplicacao.propor_cards import CardProposto
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.card import OrigemDoCard, SituacaoDoCard
from estudos.pratica.dominio.erros import ConteudoDeCardInvalido, TransicaoDeCardInvalida
from tests.pratica.aplicacao.cenario import MEIO_DIA, Cenario

PEDIDOS = [
    CardProposto(frente="O que é um heap?", verso="Uma árvore com a propriedade de heap."),
    CardProposto(frente="Custo de inserir num heap?", verso="O(log n)."),
]


def test_propor_cards_cria_cards_propostos_com_origem_e_data() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()

    ids = cenario.propor_cards().executar(
        conceito_id=conceito_id, cards=PEDIDOS, origem=OrigemDoCard.DESPEJO
    )

    assert len(ids) == 2
    for card_id, pedido in zip(ids, PEDIDOS, strict=True):
        card = cenario.cards.obter(card_id)
        assert card is not None
        assert card.situacao is SituacaoDoCard.PROPOSTO
        assert card.conceito_id == conceito_id
        assert card.origem is OrigemDoCard.DESPEJO
        assert card.criado_em == MEIO_DIA
        assert card.conteudo.frente == pedido.frente


def test_card_proposto_ainda_nao_entra_na_revisao() -> None:
    cenario = Cenario()
    cenario.propor_cards().executar(
        conceito_id=cenario.conceito(), cards=PEDIDOS, origem=OrigemDoCard.MANUAL
    )

    assert cenario.iniciar_sessao().executar().cards == ()


def test_conceito_inexistente_nao_aceita_cards() -> None:
    cenario = Cenario()

    with pytest.raises(ConceitoInexistente):
        cenario.propor_cards().executar(
            conceito_id=ConceitoId(UUID(int=999)), cards=PEDIDOS, origem=OrigemDoCard.MANUAL
        )

    assert cenario.cards.todos() == []


def test_conceito_descartado_nao_aceita_cards() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(SituacaoDeAprovacao.DESCARTADO)

    with pytest.raises(ConceitoDescartado):
        cenario.propor_cards().executar(
            conceito_id=conceito_id, cards=PEDIDOS, origem=OrigemDoCard.MANUAL
        )


def test_conceito_proposto_aceita_cards_propostos() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(SituacaoDeAprovacao.PROPOSTO)

    ids = cenario.propor_cards().executar(
        conceito_id=conceito_id, cards=PEDIDOS, origem=OrigemDoCard.DESPEJO
    )

    assert len(ids) == 2


def test_propoe_todos_ou_nenhum() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    pedidos = [PEDIDOS[0], CardProposto(frente="sem verso", verso="  ")]

    with pytest.raises(ConteudoDeCardInvalido):
        cenario.propor_cards().executar(
            conceito_id=conceito_id, cards=pedidos, origem=OrigemDoCard.MANUAL
        )

    assert cenario.cards.todos() == []


def test_aprovar_card_coloca_o_card_na_fila_de_novos() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    [card_id] = cenario.propor_cards().executar(
        conceito_id=conceito_id, cards=PEDIDOS[:1], origem=OrigemDoCard.MANUAL
    )

    cenario.aprovar_card().executar(card_id=card_id)

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.situacao is SituacaoDoCard.ATIVO
    assert [c.card_id for c in cenario.iniciar_sessao().executar().novos] == [card_id]


@pytest.mark.parametrize("situacao", [SituacaoDeAprovacao.PROPOSTO, SituacaoDeAprovacao.DESCARTADO])
def test_card_so_e_aprovado_com_o_conceito_aprovado(situacao: SituacaoDeAprovacao) -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(SituacaoDeAprovacao.PROPOSTO)
    [card_id] = cenario.propor_cards().executar(
        conceito_id=conceito_id, cards=PEDIDOS[:1], origem=OrigemDoCard.DESPEJO
    )
    cenario.conceitos.definir(conceito_id, situacao)

    with pytest.raises(ConceitoNaoAprovado):
        cenario.aprovar_card().executar(card_id=card_id)

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.situacao is SituacaoDoCard.PROPOSTO


def test_aprovar_depois_de_aprovar_o_conceito() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(SituacaoDeAprovacao.PROPOSTO)
    [card_id] = cenario.propor_cards().executar(
        conceito_id=conceito_id, cards=PEDIDOS[:1], origem=OrigemDoCard.DESPEJO
    )
    cenario.conceitos.definir(conceito_id, SituacaoDeAprovacao.APROVADO)

    cenario.aprovar_card().executar(card_id=card_id)

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.situacao is SituacaoDoCard.ATIVO


def test_descartar_card_proposto() -> None:
    cenario = Cenario()
    [card_id] = cenario.propor_cards().executar(
        conceito_id=cenario.conceito(), cards=PEDIDOS[:1], origem=OrigemDoCard.MANUAL
    )

    cenario.descartar_card().executar(card_id=card_id)

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.situacao is SituacaoDoCard.DESCARTADO
    assert cenario.iniciar_sessao().executar().cards == ()


def test_card_ativo_nao_e_descartado() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    with pytest.raises(TransicaoDeCardInvalida):
        cenario.descartar_card().executar(card_id=card_id)


@pytest.mark.parametrize("decidir", ["aprovar_card", "descartar_card"])
def test_decidir_card_inexistente(decidir: str) -> None:
    cenario = Cenario()
    inexistente = CardId(UUID(int=999))

    with pytest.raises(CardNaoEncontrado):
        getattr(cenario, decidir)().executar(card_id=inexistente)
