""" "Não quero este assunto": tirar um conceito inteiro da revisão, com volta (ADR 0060)."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.corrigir_aprovado import ReativarConceito, SuspenderConceito
from estudos.pratica.aplicacao.erros import ConceitoInexistente
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from tests.pratica.aplicacao.cenario import Cenario


def _suspender(cenario: Cenario, conceito_id: ConceitoId) -> list[CardId]:
    return SuspenderConceito(cards=cenario.cards, conceitos=cenario.conceitos).executar(
        conceito_id=conceito_id
    )


def _reativar(cenario: Cenario, conceito_id: ConceitoId) -> list[CardId]:
    return ReativarConceito(cards=cenario.cards, conceitos=cenario.conceitos).executar(
        conceito_id=conceito_id
    )


def _card(cenario: Cenario, card_id: CardId) -> Card:
    card = cenario.cards.obter(card_id)
    assert card is not None
    return card


def test_tira_todos_os_ativos_so_daquele_conceito() -> None:
    cenario = Cenario()
    fora, fica = cenario.conceito(), cenario.conceito()
    tirados = [cenario.card_ativo(fora, "a"), cenario.card_ativo(fora, "b")]
    mantido = cenario.card_ativo(fica, "c")
    [proposto] = cenario.cards_propostos(fora, "d")

    assert _suspender(cenario, fora) == tirados

    assert [c.card_id for c in cenario.iniciar_sessao().executar().novos] == [mantido]
    assert _card(cenario, proposto).situacao is SituacaoDoCard.PROPOSTO


def test_na_volta_a_agenda_e_a_mesma() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    card_id = cenario.card_ativo(conceito_id)
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    agenda = _card(cenario, card_id).agenda

    _suspender(cenario, conceito_id)
    assert _reativar(cenario, conceito_id) == [card_id]

    assert _card(cenario, card_id).situacao is SituacaoDoCard.ATIVO
    assert _card(cenario, card_id).agenda == agenda


def test_o_que_esta_no_arquivo_nao_muda() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    guardado = _card(cenario, cenario.card_ativo(conceito_id))
    guardado.arquivar(cenario.relogio.agora())
    cenario.cards.salvar(guardado)

    assert _suspender(cenario, conceito_id) == []
    assert _card(cenario, guardado.id).situacao is SituacaoDoCard.ATIVO


def test_repetir_nao_da_erro_e_conceito_que_nao_existe_da() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    cenario.card_ativo(conceito_id)
    _suspender(cenario, conceito_id)

    assert _suspender(cenario, conceito_id) == []
    with pytest.raises(ConceitoInexistente):
        _suspender(cenario, ConceitoId(UUID(int=999)))
