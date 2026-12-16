"""A sessão diz quanto cada nota deixaria o card sem vencer, sem gravar nada (ADR 0032)."""

from __future__ import annotations

from datetime import timedelta

from estudos.pratica.contratos.nota import Nota
from tests.pratica.aplicacao.cenario import Cenario
from tests.pratica.aplicacao.fakes import INTERVALOS


def test_cada_card_vem_com_o_intervalo_de_cada_nota() -> None:
    cenario = Cenario()
    cenario.card_ativo(cenario.conceito())

    [card] = cenario.iniciar_sessao().executar().novos

    assert dict(card.previa) == INTERVALOS


def test_a_previa_vale_para_os_vencidos_tambem() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    cenario.relogio.avancar(timedelta(days=3))

    [card] = cenario.iniciar_sessao().executar().vencidos

    assert card.card_id == card_id
    assert set(card.previa) == set(Nota)


def test_ver_a_previa_nao_responde_nem_agenda_nada() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    cenario.iniciar_sessao().executar()

    assert cenario.agendador.chamadas == []
    assert cenario.revisoes.revisoes == []
    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.agenda is None
