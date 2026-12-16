"""DesfazerResposta: só a última resposta, sem apagar nada e sem contar depois (ADR 0032)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from estudos.pratica.aplicacao.erros import RespostaNaoEhAUltima, RevisaoNaoEncontrada
from estudos.pratica.contratos.card import RevisaoId
from estudos.pratica.contratos.eventos import RevisaoDesfeita
from estudos.pratica.contratos.nota import Nota
from tests.pratica.aplicacao.cenario import MEIO_DIA, Cenario
from tests.pratica.aplicacao.fakes import INTERVALOS


def test_desfazer_devolve_a_agenda_anterior_e_o_card_volta_a_ser_novo() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    resposta = cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    cenario.desfazer_resposta().executar(revisao_id=resposta.revisao_id)

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.agenda is None
    assert card.e_novo


def test_desfazer_a_segunda_resposta_volta_a_agenda_da_primeira() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    primeira = cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    cenario.relogio.avancar(timedelta(days=3))
    segunda = cenario.responder_card().executar(card_id=card_id, nota=Nota.FACIL)

    cenario.desfazer_resposta().executar(revisao_id=segunda.revisao_id)

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.agenda is not None
    assert card.agenda.vence_em == primeira.vence_em == MEIO_DIA + INTERVALOS[Nota.BOM]


def test_a_revisao_continua_no_historico_como_anulada_e_nao_conta() -> None:
    cenario = Cenario(meta_de_novos=1)
    card_id = cenario.card_ativo(cenario.conceito())
    resposta = cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    assert cenario.revisoes.contar_novas_no_dia(MEIO_DIA.date()) == 1

    cenario.desfazer_resposta().executar(revisao_id=resposta.revisao_id)

    guardada = cenario.revisoes.obter(resposta.revisao_id)
    assert guardada is not None
    assert guardada.anulada_em == MEIO_DIA
    assert cenario.revisoes.contar_novas_no_dia(MEIO_DIA.date()) == 0
    assert cenario.revisoes.listar_no_periodo(de=MEIO_DIA.date(), ate=MEIO_DIA.date()) == []
    assert cenario.revisoes.primeiro_dia_de_estudo() is None


def test_o_card_desfeito_volta_a_caber_na_meta_de_novos() -> None:
    cenario = Cenario(meta_de_novos=1)
    card_id = cenario.card_ativo(cenario.conceito())
    resposta = cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    assert cenario.iniciar_sessao().executar().novos == ()

    cenario.desfazer_resposta().executar(revisao_id=resposta.revisao_id)

    sessao = cenario.iniciar_sessao().executar()
    assert [c.card_id for c in sessao.novos] == [card_id]
    assert sessao.novos_hoje == 0


def test_publica_o_evento_de_revisao_desfeita() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    resposta = cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    cenario.relogio.avancar(timedelta(minutes=1))

    cenario.desfazer_resposta().executar(revisao_id=resposta.revisao_id)

    desfeitas = [e for e in cenario.publicador.eventos if isinstance(e, RevisaoDesfeita)]
    assert [(e.revisao_id, e.card_id, e.ocorreu_em) for e in desfeitas] == [
        (resposta.revisao_id, card_id, MEIO_DIA + timedelta(minutes=1))
    ]


def test_so_a_ultima_resposta_pode_ser_desfeita() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    primeiro = cenario.card_ativo(conceito_id, "um")
    segundo = cenario.card_ativo(conceito_id, "dois")
    antiga = cenario.responder_card().executar(card_id=primeiro, nota=Nota.BOM)
    cenario.relogio.avancar(timedelta(minutes=1))
    cenario.responder_card().executar(card_id=segundo, nota=Nota.BOM)

    with pytest.raises(RespostaNaoEhAUltima):
        cenario.desfazer_resposta().executar(revisao_id=antiga.revisao_id)

    card = cenario.cards.obter(primeiro)
    assert card is not None
    assert card.agenda is not None  # nada mudou


def test_depois_de_desfeita_a_anterior_passa_a_ser_a_ultima() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    primeiro = cenario.card_ativo(conceito_id, "um")
    segundo = cenario.card_ativo(conceito_id, "dois")
    antiga = cenario.responder_card().executar(card_id=primeiro, nota=Nota.BOM)
    cenario.relogio.avancar(timedelta(minutes=1))
    recente = cenario.responder_card().executar(card_id=segundo, nota=Nota.BOM)

    cenario.desfazer_resposta().executar(revisao_id=recente.revisao_id)
    cenario.desfazer_resposta().executar(revisao_id=antiga.revisao_id)

    assert cenario.revisoes.ultima_valida() is None


def test_nao_desfaz_duas_vezes_a_mesma() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    resposta = cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    cenario.desfazer_resposta().executar(revisao_id=resposta.revisao_id)

    with pytest.raises(RespostaNaoEhAUltima):
        cenario.desfazer_resposta().executar(revisao_id=resposta.revisao_id)


def test_revisao_que_nao_existe() -> None:
    from uuid import UUID

    with pytest.raises(RevisaoNaoEncontrada):
        Cenario().desfazer_resposta().executar(revisao_id=RevisaoId(UUID(int=404)))
