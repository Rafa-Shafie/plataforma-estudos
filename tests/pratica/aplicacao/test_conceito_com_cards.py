"""Conceito e cards de uma vez: aprovar tudo, descartar tudo, propor junto, listar (ADR 0025)."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.erros import (
    CardNaoEncontrado,
    ConceitoDescartado,
    ConceitoInexistente,
)
from estudos.pratica.aplicacao.propor_cards import CardProposto
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.card import OrigemDoCard, SituacaoDoCard
from estudos.pratica.dominio.conteudo import PerguntaResposta
from estudos.pratica.dominio.erros import ConteudoDeCardInvalido, TransicaoDeCardInvalida
from tests.pratica.aplicacao.cenario import MEIO_DIA, Cenario
from tests.pratica.aplicacao.fakes import RegraDeConhecimentoNoFake

PROPOSTO = SituacaoDeAprovacao.PROPOSTO
INEXISTENTE = ConceitoId(UUID(int=404))


def _situacoes(cenario: Cenario, *card_ids: CardId) -> list[SituacaoDoCard]:
    situacoes = []
    for card_id in card_ids:
        card = cenario.cards.obter(card_id)
        assert card is not None
        situacoes.append(card.situacao)
    return situacoes


# --- aprovar o conceito e todos os cards ---------------------------------------------------------


def test_aprovar_tudo_aprova_o_conceito_e_os_cards_propostos_dele() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(PROPOSTO)
    cards = cenario.cards_propostos(conceito_id, "p1", "p2")
    outro = cenario.conceito(PROPOSTO)
    [card_de_outro] = cenario.cards_propostos(outro, "não é deste")

    aprovados = cenario.aprovar_conceito_com_cards().executar(conceito_id=conceito_id)

    assert aprovados == cards
    assert cenario.conceitos.situacao_do(conceito_id) is SituacaoDeAprovacao.APROVADO
    assert _situacoes(cenario, *cards) == [SituacaoDoCard.ATIVO] * 2
    assert _situacoes(cenario, card_de_outro) == [SituacaoDoCard.PROPOSTO]
    assert cenario.conceitos.situacao_do(outro) is PROPOSTO


def test_aprovar_tudo_deixa_de_fora_os_cards_ja_descartados() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(PROPOSTO)
    fica, sai = cenario.cards_propostos(conceito_id, "fica", "sai")
    cenario.descartar_card().executar(card_id=sai)

    aprovados = cenario.aprovar_conceito_com_cards().executar(conceito_id=conceito_id)

    assert aprovados == [fica]
    assert _situacoes(cenario, fica, sai) == [SituacaoDoCard.ATIVO, SituacaoDoCard.DESCARTADO]


def test_com_o_conceito_ja_aprovado_aprova_so_os_cards_novos() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()  # aprovado
    antigo = cenario.card_ativo(conceito_id)
    novos = cenario.cards_propostos(conceito_id, "novo 1", "novo 2")

    aprovados = cenario.aprovar_conceito_com_cards().executar(conceito_id=conceito_id)

    assert aprovados == novos
    assert _situacoes(cenario, antigo, *novos) == [SituacaoDoCard.ATIVO] * 3


def test_aprovar_tudo_sem_cards_aprova_so_o_conceito() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(PROPOSTO)

    assert cenario.aprovar_conceito_com_cards().executar(conceito_id=conceito_id) == []
    assert cenario.conceitos.situacao_do(conceito_id) is SituacaoDeAprovacao.APROVADO


def test_aprovar_tudo_de_conceito_descartado_ou_inexistente_e_recusado() -> None:
    cenario = Cenario()
    descartado = cenario.conceito(SituacaoDeAprovacao.DESCARTADO)

    with pytest.raises(ConceitoDescartado):
        cenario.aprovar_conceito_com_cards().executar(conceito_id=descartado)
    with pytest.raises(ConceitoInexistente):
        cenario.aprovar_conceito_com_cards().executar(conceito_id=INEXISTENTE)


# --- descartar o conceito leva junto os cards propostos ------------------------------------------


def test_descartar_conceito_descarta_junto_os_cards_propostos_dele() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito(PROPOSTO)
    cards = cenario.cards_propostos(conceito_id, "p1", "p2")
    outro = cenario.conceito(PROPOSTO)
    [card_de_outro] = cenario.cards_propostos(outro, "não é deste")

    descartados = cenario.descartar_conceito_com_cards().executar(conceito_id=conceito_id)

    assert descartados == cards
    assert cenario.conceitos.situacao_do(conceito_id) is SituacaoDeAprovacao.DESCARTADO
    assert _situacoes(cenario, *cards) == [SituacaoDoCard.DESCARTADO] * 2
    assert _situacoes(cenario, card_de_outro) == [SituacaoDoCard.PROPOSTO]


def test_conceito_aprovado_nao_e_descartado_e_os_cards_ficam_como_estao() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()  # aprovado
    ativo = cenario.card_ativo(conceito_id)
    [proposto] = cenario.cards_propostos(conceito_id, "novo")

    with pytest.raises(RegraDeConhecimentoNoFake):  # a regra é de Conhecimento (ADR 0011)
        cenario.descartar_conceito_com_cards().executar(conceito_id=conceito_id)

    assert _situacoes(cenario, ativo, proposto) == [SituacaoDoCard.ATIVO, SituacaoDoCard.PROPOSTO]


def test_descartar_conceito_inexistente_e_recusado_por_conhecimento() -> None:
    with pytest.raises(RegraDeConhecimentoNoFake):
        Cenario().descartar_conceito_com_cards().executar(conceito_id=INEXISTENTE)


# --- propor o conceito já com os cards -----------------------------------------------------------


def test_propor_conceito_com_cards_cria_tudo_proposto() -> None:
    cenario = Cenario()

    criado = cenario.propor_conceito_com_cards().executar(
        nome="Heap",
        area="Árvores",
        cards=[
            CardProposto(frente="O que é?", verso="Uma árvore."),
            CardProposto("Custo?", "O(1)"),
        ],
        origem=OrigemDoCard.MANUAL,
    )

    assert cenario.conceitos.situacao_do(criado.conceito_id) is PROPOSTO
    assert len(criado.card_ids) == 2
    for card_id in criado.card_ids:
        card = cenario.cards.obter(card_id)
        assert card is not None
        assert card.situacao is SituacaoDoCard.PROPOSTO
        assert card.conceito_id == criado.conceito_id
        assert card.origem is OrigemDoCard.MANUAL
        assert card.criado_em == MEIO_DIA


def test_propor_conceito_sem_cards() -> None:
    cenario = Cenario()

    criado = cenario.propor_conceito_com_cards().executar(
        nome="Heap", area=None, cards=[], origem=OrigemDoCard.MANUAL
    )

    assert criado.card_ids == ()
    assert cenario.conceitos.situacao_do(criado.conceito_id) is PROPOSTO


def test_card_invalido_nao_deixa_nem_o_conceito_criado() -> None:
    cenario = Cenario()

    with pytest.raises(ConteudoDeCardInvalido):
        cenario.propor_conceito_com_cards().executar(
            nome="Heap",
            area=None,
            cards=[CardProposto("ok", "ok"), CardProposto("sem verso", "  ")],
            origem=OrigemDoCard.MANUAL,
        )

    assert cenario.conceitos.propostos() == []
    assert cenario.cards.todos() == []


# --- editar card ----------------------------------------------------------------------------------


def test_editar_card_proposto() -> None:
    cenario = Cenario()
    [card_id] = cenario.cards_propostos(cenario.conceito(PROPOSTO), "O que e heap")

    cenario.editar_card().executar(card_id=card_id, frente="O que é um heap?", verso="Uma árvore.")

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.conteudo == PerguntaResposta(frente="O que é um heap?", verso="Uma árvore.")


def test_editar_card_ativo_inexistente_ou_vazio_e_recusado() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    ativo = cenario.card_ativo(conceito_id)
    [proposto] = cenario.cards_propostos(conceito_id, "p")

    with pytest.raises(TransicaoDeCardInvalida):
        cenario.editar_card().executar(card_id=ativo, frente="f", verso="v")
    with pytest.raises(CardNaoEncontrado):
        cenario.editar_card().executar(card_id=CardId(UUID(int=404)), frente="f", verso="v")
    with pytest.raises(ConteudoDeCardInvalido):
        cenario.editar_card().executar(card_id=proposto, frente=" ", verso="v")


# --- listar o que espera o Rafael -----------------------------------------------------------------


def test_listar_propostas_agrupa_por_conceito_em_ordem_de_nome() -> None:
    cenario = Cenario()
    pilha = cenario.conceito(PROPOSTO, nome="pilha")
    sem_cards = cenario.conceito(PROPOSTO, nome="Fila")
    arvore = cenario.conceito(nome="Árvore B")  # aprovado, com card novo proposto
    sem_pendencia = cenario.conceito(nome="AVL")  # aprovado, nada esperando
    cenario.card_ativo(sem_pendencia)
    cenario.card_ativo(arvore)
    p1, p2 = cenario.cards_propostos(pilha, "p1", "p2")
    [novo] = cenario.cards_propostos(arvore, "novo")
    cenario.descartar_card().executar(card_id=p2)

    propostas = cenario.listar_propostas().executar()

    assert [(p.nome, p.situacao) for p in propostas] == [
        ("Fila", PROPOSTO),
        ("pilha", PROPOSTO),
        ("Árvore B", SituacaoDeAprovacao.APROVADO),
    ]
    fila, pilha_listada, arvore_listada = propostas
    assert fila.conceito_id == sem_cards
    assert fila.cards == ()
    assert [c.card_id for c in pilha_listada.cards] == [p1]
    assert [c.card_id for c in arvore_listada.cards] == [novo]
    assert pilha_listada.cards[0].frente == "p1"
    assert pilha_listada.cards[0].verso == "resposta"
    assert pilha_listada.cards[0].origem is OrigemDoCard.MANUAL


def test_sem_nada_esperando_a_lista_e_vazia() -> None:
    cenario = Cenario()
    cenario.card_ativo(cenario.conceito())

    assert cenario.listar_propostas().executar() == ()
