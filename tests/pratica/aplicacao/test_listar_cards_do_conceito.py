"""Os cards de um conceito, para a página dele na PWA (ADR 0030)."""

from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.erros import ConceitoInexistente
from estudos.pratica.aplicacao.listar_cards_do_conceito import ListarCardsDoConceito
from estudos.pratica.dominio.card import SituacaoDoCard
from tests.pratica.aplicacao.cenario import Cenario


def _listar(cenario: Cenario) -> ListarCardsDoConceito:
    return ListarCardsDoConceito(cards=cenario.cards, conceitos=cenario.conceitos)


def test_traz_os_ativos_e_os_propostos_so_daquele_conceito_do_mais_antigo() -> None:
    cenario = Cenario()
    heap = cenario.conceito()
    primeiro = cenario.card_ativo(heap, frente="primeiro")
    cenario.card_ativo(cenario.conceito(), frente="de outro conceito")
    cenario.relogio.avancar(timedelta(minutes=5))
    [segundo] = cenario.cards_propostos(heap, "segundo")

    lista = _listar(cenario).executar(conceito_id=heap)

    assert [(card.card_id, card.situacao) for card in lista.cards] == [
        (primeiro, SituacaoDoCard.ATIVO),
        (segundo, SituacaoDoCard.PROPOSTO),
    ]
    assert lista.cards[0].frente == "primeiro"
    assert (lista.suspensos, lista.arquivados) == (0, 0)


def test_suspensos_e_arquivados_nao_aparecem_mas_sao_contados() -> None:
    cenario = Cenario()
    heap = cenario.conceito()
    fica = cenario.card_ativo(heap, frente="fica")
    suspenso = cenario.cards.obter(cenario.card_ativo(heap, frente="suspenso"))
    arquivado = cenario.cards.obter(cenario.card_ativo(heap, frente="arquivado"))
    assert suspenso is not None
    assert arquivado is not None
    suspenso.suspender()
    cenario.cards.salvar(suspenso)
    arquivado.arquivar(cenario.relogio.agora())
    cenario.cards.salvar(arquivado)

    lista = _listar(cenario).executar(conceito_id=heap)

    assert [card.card_id for card in lista.cards] == [fica]
    assert (lista.suspensos, lista.arquivados) == (1, 1)


def test_descartado_nao_aparece_nem_conta() -> None:
    cenario = Cenario()
    heap = cenario.conceito()
    [card_id] = cenario.cards_propostos(heap, "ruim")
    cenario.descartar_card().executar(card_id=card_id)

    lista = _listar(cenario).executar(conceito_id=heap)

    assert lista.cards == ()
    assert (lista.suspensos, lista.arquivados) == (0, 0)


def test_conceito_que_nao_existe_e_erro() -> None:
    with pytest.raises(ConceitoInexistente):
        _listar(Cenario()).executar(conceito_id=ConceitoId(uuid4()))
