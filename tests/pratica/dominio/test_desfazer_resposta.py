"""Desfazer a resposta: a agenda volta, a revisão fica anulada e sai o evento (ADR 0032)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.contratos.card import CardId, OrigemDoCard, RevisaoId
from estudos.pratica.contratos.eventos import RevisaoDesfeita
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import Card
from estudos.pratica.dominio.conteudo import PerguntaResposta
from estudos.pratica.dominio.erros import RespostaNaoPodeSerDesfeita
from estudos.pratica.dominio.revisao import Revisao

AGORA = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
DEPOIS = AGORA + timedelta(minutes=2)
DIA = date(2026, 12, 2)


def _card_ativo() -> Card:
    card = Card.propor(
        id=CardId(UUID(int=1)),
        conceito_id=ConceitoId(UUID(int=2)),
        conteudo=PerguntaResposta(frente="O que é um heap?", verso="Uma árvore."),
        origem=OrigemDoCard.MANUAL,
        criado_em=AGORA,
    )
    card.aprovar()
    return card


def _agenda(dias: int) -> EstadoDeAgenda:
    return EstadoDeAgenda(
        vence_em=AGORA + timedelta(days=dias), por_dia=True, dados_do_algoritmo=f"dados:{dias}"
    )


def _responder(card: Card, *, dias: int, numero: int = 10) -> Revisao:
    return card.responder(
        revisao_id=RevisaoId(UUID(int=numero)),
        nota=Nota.BOM,
        nova_agenda=_agenda(dias),
        instante=AGORA,
        dia_de_estudo=DIA,
    )


def test_a_resposta_guarda_a_agenda_que_o_card_tinha() -> None:
    card = _card_ativo()

    primeira = _responder(card, dias=1)
    segunda = _responder(card, dias=4, numero=11)

    assert primeira.agenda_anterior is not None
    assert primeira.agenda_anterior.agenda is None  # era novo
    assert segunda.agenda_anterior is not None
    assert segunda.agenda_anterior.agenda == _agenda(1)


def test_desfazer_devolve_a_agenda_de_antes_e_anula_a_revisao() -> None:
    card = _card_ativo()
    _responder(card, dias=1)
    segunda = _responder(card, dias=4, numero=11)
    card.retirar_eventos()

    anulada = card.desfazer_resposta(segunda, instante=DEPOIS)

    assert card.agenda == _agenda(1)
    assert anulada.anulada_em == DEPOIS
    assert anulada.id == segunda.id
    assert anulada.nota is segunda.nota  # nada se perde: só ganha a marca


def test_desfazer_a_primeira_resposta_faz_o_card_voltar_a_ser_novo() -> None:
    card = _card_ativo()
    primeira = _responder(card, dias=1)

    card.desfazer_resposta(primeira, instante=DEPOIS)

    assert card.agenda is None
    assert card.e_novo


def test_desfazer_publica_o_evento() -> None:
    card = _card_ativo()
    revisao = _responder(card, dias=1)
    card.retirar_eventos()

    card.desfazer_resposta(revisao, instante=DEPOIS)

    assert card.retirar_eventos() == (
        RevisaoDesfeita(
            ocorreu_em=DEPOIS,
            revisao_id=revisao.id,
            card_id=card.id,
            conceito_id=card.conceito_id,
        ),
    )


def test_nao_desfaz_duas_vezes() -> None:
    card = _card_ativo()
    revisao = _responder(card, dias=1)
    anulada = card.desfazer_resposta(revisao, instante=DEPOIS)

    with pytest.raises(RespostaNaoPodeSerDesfeita, match="já foi desfeita"):
        card.desfazer_resposta(anulada, instante=DEPOIS)


def test_resposta_de_antes_do_desfazer_nao_se_desfaz() -> None:
    card = _card_ativo()
    revisao = _responder(card, dias=1)
    antiga = replace(revisao, agenda_anterior=None)

    with pytest.raises(RespostaNaoPodeSerDesfeita, match="antes de o desfazer existir"):
        card.desfazer_resposta(antiga, instante=DEPOIS)
    assert card.agenda == _agenda(1)


def test_nao_desfaz_resposta_de_outro_card() -> None:
    card = _card_ativo()
    revisao = _responder(card, dias=1)

    with pytest.raises(RespostaNaoPodeSerDesfeita, match="outro card"):
        card.desfazer_resposta(replace(revisao, card_id=CardId(UUID(int=99))), instante=DEPOIS)


def test_nao_desfaz_se_o_card_saiu_da_revisao() -> None:
    card = _card_ativo()
    revisao = _responder(card, dias=1)
    card.suspender()

    with pytest.raises(RespostaNaoPodeSerDesfeita, match="não está mais na revisão"):
        card.desfazer_resposta(revisao, instante=DEPOIS)
    assert card.agenda == _agenda(1)
