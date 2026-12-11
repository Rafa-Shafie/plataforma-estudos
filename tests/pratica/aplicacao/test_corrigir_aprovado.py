"""Suspender, corrigir e devolver um card aprovado, sem apagar nada (ADR 0031)."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.consultar_conceitos import ConsultarConceitos
from estudos.pratica.aplicacao.corrigir_aprovado import (
    CorrigirCard,
    ListarSuspensos,
    ReativarCard,
    SuspenderCard,
)
from estudos.pratica.aplicacao.erros import CardNaoEncontrado
from estudos.pratica.aplicacao.propor_cards_sem_repetir import ProporCardsSemRepetir
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.card import SituacaoDoCard
from estudos.pratica.dominio.erros import ConteudoDeCardInvalido
from tests.pratica.aplicacao.cenario import Cenario


def _corrigir(cenario: Cenario) -> CorrigirCard:
    return CorrigirCard(cards=cenario.cards, ids=cenario.ids, relogio=cenario.relogio)


def _propor_de_novo(cenario: Cenario, conceito: ConceitoId, frente: str) -> tuple[str, ...]:
    resultado = ProporCardsSemRepetir(
        cards=cenario.cards,
        conceitos=cenario.conceitos,
        ids=cenario.ids,
        relogio=cenario.relogio,
    ).executar(
        conceito_id=conceito,
        cards=[CardProposto(frente=frente, verso="v")],
        origem=OrigemDoCard.ASSISTENTE,
    )
    return resultado.frentes_repetidas


def test_suspender_tira_da_sessao_e_reativar_devolve() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito(), "Está errada?")

    SuspenderCard(cards=cenario.cards).executar(card_id=card_id)
    sem_ele = cenario.iniciar_sessao().executar()

    assert [card.card_id for card in sem_ele.novos] == []

    ReativarCard(cards=cenario.cards).executar(card_id=card_id)
    com_ele = cenario.iniciar_sessao().executar()

    assert [card.card_id for card in com_ele.novos] == [card_id]


def test_suspensos_aparecem_com_o_conceito() -> None:
    cenario = Cenario()
    conceito = cenario.conceito(nome="Heap")
    card_id = cenario.card_ativo(conceito, "Está errada?")
    SuspenderCard(cards=cenario.cards).executar(card_id=card_id)

    [suspenso] = ListarSuspensos(cards=cenario.cards, conceitos=cenario.conceitos).executar()

    assert (suspenso.card_id, suspenso.conceito_id) == (card_id, conceito)
    assert (suspenso.conceito, suspenso.frente, suspenso.verso) == (
        "Heap",
        "Está errada?",
        "resposta",
    )


def test_corrigir_guarda_o_que_dizia_e_as_revisoes_ficam() -> None:
    cenario = Cenario()
    conceito = cenario.conceito()
    card_id = cenario.card_ativo(conceito, "Pergunta torta?")
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    _corrigir(cenario).executar(card_id=card_id, frente="Pergunta certa?", verso="Sim.")

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert (card.conteudo.frente, card.conteudo.verso) == ("Pergunta certa?", "Sim.")
    assert card.situacao is SituacaoDoCard.ATIVO
    assert card.agenda is not None
    [versao] = cenario.cards.versoes_do_conceito(conceito)
    assert versao.conteudo.frente == "Pergunta torta?"
    assert versao.substituida_em == cenario.relogio.agora()
    dia = cenario.parametros.dia_de_estudo(cenario.relogio.agora())
    assert len(cenario.revisoes.listar_no_periodo(de=dia, ate=dia)) == 1


def test_corrigir_como_novo_volta_para_a_fila_de_novos() -> None:
    cenario = Cenario()
    card_id = cenario.card_ativo(cenario.conceito())
    cenario.responder_card().executar(card_id=card_id, nota=Nota.BOM)

    _corrigir(cenario).executar(
        card_id=card_id, frente="Outra coisa?", verso="Sim.", tratar_como_novo=True
    )

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.e_novo


def test_correcao_vazia_nao_muda_nada() -> None:
    cenario = Cenario()
    conceito = cenario.conceito()
    card_id = cenario.card_ativo(conceito, "Fica?")

    with pytest.raises(ConteudoDeCardInvalido):
        _corrigir(cenario).executar(card_id=card_id, frente="  ", verso="x")

    card = cenario.cards.obter(card_id)
    assert card is not None
    assert card.conteudo.frente == "Fica?"
    assert not cenario.cards.versoes_do_conceito(conceito)


def test_o_assistente_nao_traz_de_volta_o_erro_nem_o_suspenso() -> None:
    cenario = Cenario()
    conceito = cenario.conceito(nome="Heap")
    corrigido = cenario.card_ativo(conceito, "Frase errada?")
    suspenso = cenario.card_ativo(conceito, "Frase suspensa?")
    _corrigir(cenario).executar(card_id=corrigido, frente="Frase certa?", verso="Sim.")
    SuspenderCard(cards=cenario.cards).executar(card_id=suspenso)

    for frente in ("frase  ERRADA?", "Frase suspensa?", "Frase certa?"):
        assert _propor_de_novo(cenario, conceito, frente) == (frente,)

    consulta = ConsultarConceitos(cards=cenario.cards, conceitos=cenario.conceitos)
    [achado] = consulta.executar(termo="Heap").conceitos
    assert achado.frentes == ("Frase certa?", "Frase suspensa?")


@pytest.mark.parametrize(
    "tentar",
    [
        lambda c, card_id: SuspenderCard(cards=c.cards).executar(card_id=card_id),
        lambda c, card_id: ReativarCard(cards=c.cards).executar(card_id=card_id),
        lambda c, card_id: _corrigir(c).executar(card_id=card_id, frente="a?", verso="b"),
    ],
    ids=["suspender", "reativar", "corrigir"],
)
def test_card_que_nao_existe(tentar: Callable[[Cenario, CardId], None]) -> None:
    with pytest.raises(CardNaoEncontrado):
        tentar(Cenario(), CardId(UUID(int=999)))
