"""ResponderCard: a agenda é atualizada, a revisão fica registrada e o evento é publicado."""

from __future__ import annotations

from datetime import datetime, timedelta
from uuid import UUID

import pytest

from estudos.pratica.aplicacao.erros import CardNaoEncontrado
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.contratos.confianca import Confianca
from estudos.pratica.contratos.eventos import RevisaoRegistrada
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.erros import CardNaoEstaAtivo
from tests.pratica.aplicacao.cenario import MEIO_DIA, SAO_PAULO, Cenario
from tests.pratica.aplicacao.fakes import INTERVALOS


@pytest.mark.parametrize("nota", list(Nota))
def test_resposta_agenda_o_card_conforme_o_agendador(nota: Nota) -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    resultado = cenario.responder_card().executar(card_id=card_id, nota=nota)

    assert resultado.vence_em == MEIO_DIA + INTERVALOS[nota]
    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.agenda is not None
    assert card.agenda.vence_em == resultado.vence_em


def test_primeira_resposta_chama_o_agendador_sem_estado_anterior() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    [(estado, nota, instante)] = cenario.agendador.chamadas
    assert estado is None
    assert nota is Nota.BOM
    assert instante == MEIO_DIA


def test_segunda_resposta_entrega_ao_agendador_a_agenda_anterior() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)
    cenario.relogio.avancar(timedelta(days=3))

    cenario.responder_card().executar(card_id=card_id, nota=Nota.FACIL)

    estado_anterior, _, _ = cenario.agendador.chamadas[1]
    assert estado_anterior is not None
    assert estado_anterior.dados_do_algoritmo == "teste:bom"


def test_a_revisao_fica_registrada() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    card_id = cenario.card_ativo(conceito_id)

    cenario.responder_card().executar(card_id=card_id, nota=Nota.DIFICIL)

    [revisao] = cenario.revisoes.revisoes
    assert revisao.card_id == card_id
    assert revisao.conceito_id == conceito_id
    assert revisao.nota is Nota.DIFICIL
    assert revisao.revisada_em == MEIO_DIA
    assert revisao.era_nova
    assert revisao.dia_de_estudo == MEIO_DIA.date()


def test_o_evento_revisao_registrada_e_publicado() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    card_id = cenario.card_ativo(conceito_id)

    resultado = cenario.responder_card().executar(card_id=card_id, nota=Nota.ERREI)

    assert cenario.publicador.eventos == [
        RevisaoRegistrada(
            ocorreu_em=MEIO_DIA,
            card_id=card_id,
            conceito_id=conceito_id,
            nota=Nota.ERREI,
            dia_de_estudo=MEIO_DIA.date(),
            era_nova=True,
            confianca=None,
            revisao_id=resultado.revisao_id,
        )
    ]


@pytest.mark.parametrize("confianca", list(Confianca))
def test_a_confianca_marcada_vai_na_revisao_e_no_evento(confianca: Confianca) -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM, confianca=confianca)

    [revisao] = cenario.revisoes.revisoes
    assert revisao.confianca is confianca
    [evento] = cenario.publicador.eventos
    assert isinstance(evento, RevisaoRegistrada)
    assert evento.confianca is confianca


def test_sem_confianca_a_revisao_fica_sem_ela() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())

    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    [revisao] = cenario.revisoes.revisoes
    assert revisao.confianca is None


def test_a_confianca_nao_muda_a_agenda() -> None:
    # A calibração é da Avaliação (ADR 0037); o agendador só recebe a nota.
    com, sem = Cenario(), Cenario()
    card_com, card_sem = com.card_ativo(com.conceito()), sem.card_ativo(sem.conceito())

    a = com.responder_card().executar(card_id=card_com, nota=Nota.BOM, confianca=Confianca.CHUTANDO)
    b = sem.responder_card().executar(card_id=card_sem, nota=Nota.BOM)

    assert a.vence_em == b.vence_em


def test_resposta_de_madrugada_conta_para_o_dia_de_estudo_anterior() -> None:
    cenario = Cenario(inicio=datetime(2026, 12, 3, 2, 30, tzinfo=SAO_PAULO))
    card_id = cenario.card_ativo(cenario.conceito())

    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    [revisao] = cenario.revisoes.revisoes
    assert revisao.dia_de_estudo == datetime(2026, 12, 2, tzinfo=SAO_PAULO).date()


def test_card_inexistente() -> None:
    cenario = Cenario()

    with pytest.raises(CardNaoEncontrado):
        cenario.responder_card().executar(card_id=CardId(UUID(int=999)), nota=Nota.BOM)


def test_card_proposto_nao_pode_ser_respondido_e_nada_e_registrado() -> None:
    cenario = Cenario()
    [card_id] = cenario.propor_cards().executar(
        conceito_id=cenario.conceito(),
        cards=[CardProposto(frente="p", verso="r")],
        origem=OrigemDoCard.MANUAL,
    )

    with pytest.raises(CardNaoEstaAtivo):
        cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    assert cenario.revisoes.revisoes == []
    assert cenario.publicador.eventos == []
