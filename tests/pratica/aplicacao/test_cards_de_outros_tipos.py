"""Cards de múltipla escolha e de termo, do pedido do assistente até a revisão (ADR 0056)."""

from __future__ import annotations

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.corrigir_aprovado import CorrigirCard, ListarSuspensos, SuspenderCard
from estudos.pratica.aplicacao.erros import PedidoGrandeDemais
from estudos.pratica.aplicacao.listar_cards_do_conceito import ListarCardsDoConceito
from estudos.pratica.aplicacao.propor_cards_sem_repetir import (
    TAMANHO_MAXIMO_DA_ALTERNATIVA,
    TAMANHO_MAXIMO_DA_CAMADA,
)
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.conferencia import Veredito
from estudos.pratica.dominio.conteudo import MultiplaEscolha, Termo
from estudos.pratica.dominio.erros import ConteudoDeCardInvalido
from tests.pratica.aplicacao.cenario import Cenario

ALTERNATIVAS = ["Árvore binária", "Fila", "Pilha"]


def _multipla(frente: str = "Qual estrutura tem a propriedade de heap?") -> CardProposto:
    return CardProposto(
        frente=frente,
        verso="A árvore binária completa.",
        tipo="multipla_escolha",
        detalhes={"alternativas": ALTERNATIVAS, "correta": 0},
    )


def _termo(frente: str = "Idempotência") -> CardProposto:
    return CardProposto(
        frente=frente,
        verso="Repetir a operação não muda o resultado.",
        tipo="termo",
        detalhes={
            "como_funciona": "A chave evita aplicar duas vezes.",
            "onde_aparece": "Pagamentos.",
        },
    )


def _propor(cenario: Cenario, conceito: ConceitoId, *pedidos: CardProposto) -> tuple[CardId, ...]:
    return (
        cenario.propor_cards_sem_repetir()
        .executar(conceito_id=conceito, cards=list(pedidos), origem=OrigemDoCard.ASSISTENTE)
        .card_ids
    )


def _card(cenario: Cenario, card_id: CardId) -> Card:
    card = cenario.cards.obter(card_id)
    assert card is not None
    return card


def test_o_assistente_propoe_multipla_escolha_e_termo() -> None:
    cenario = Cenario()

    multipla, termo = _propor(cenario, cenario.conceito(), _multipla(), _termo())

    assert _card(cenario, multipla).conteudo == MultiplaEscolha(
        frente="Qual estrutura tem a propriedade de heap?",
        verso="A árvore binária completa.",
        alternativas=tuple(ALTERNATIVAS),
        correta=0,
    )
    assert isinstance(_card(cenario, termo).conteudo, Termo)
    assert _card(cenario, termo).situacao is SituacaoDoCard.PROPOSTO


def test_pedido_com_um_card_invalido_nao_deixa_os_outros_pela_metade() -> None:
    cenario = Cenario()
    sem_certa = CardProposto(
        frente="Pergunta?",
        verso="r",
        tipo="multipla_escolha",
        detalhes={"alternativas": ALTERNATIVAS, "correta": 7},
    )

    with pytest.raises(ConteudoDeCardInvalido):
        _propor(cenario, cenario.conceito(), _termo(), sem_certa)

    assert cenario.cards.todos() == []


def test_a_mesma_frente_nao_entra_duas_vezes_mesmo_com_outro_tipo() -> None:
    cenario = Cenario()
    conceito = cenario.conceito()
    _propor(cenario, conceito, _termo("Idempotência"))

    de_novo = cenario.propor_cards_sem_repetir().executar(
        conceito_id=conceito,
        cards=[CardProposto(frente="idempotência", verso="outra")],
        origem=OrigemDoCard.ASSISTENTE,
    )

    assert de_novo.card_ids == ()
    assert de_novo.frentes_repetidas == ("idempotência",)


def test_alternativa_ou_camada_grande_demais_e_recusada() -> None:
    cenario = Cenario()
    conceito = cenario.conceito()
    grande = CardProposto(
        frente="p",
        verso="r",
        tipo="multipla_escolha",
        detalhes={
            "alternativas": ["a" * (TAMANHO_MAXIMO_DA_ALTERNATIVA + 1), "b", "c"],
            "correta": 1,
        },
    )
    camada = CardProposto(
        frente="p",
        verso="r",
        tipo="termo",
        detalhes={"como_funciona": "c" * (TAMANHO_MAXIMO_DA_CAMADA + 1), "onde_aparece": "o"},
    )

    with pytest.raises(PedidoGrandeDemais):
        _propor(cenario, conceito, grande)
    with pytest.raises(PedidoGrandeDemais):
        _propor(cenario, conceito, camada)


def test_a_sessao_leva_o_tipo_e_os_campos_extras() -> None:
    cenario = Cenario()
    conceito = cenario.conceito()
    multipla, termo, comum = _propor(
        cenario, conceito, _multipla(), _termo(), CardProposto(frente="Comum?", verso="r")
    )
    for card_id in (multipla, termo, comum):
        cenario.aprovar_card().executar(card_id=card_id)

    cards = {c.card_id: c for c in cenario.iniciar_sessao().executar().novos}

    assert cards[multipla].tipo == "multipla_escolha"
    assert cards[multipla].detalhes == {"alternativas": ALTERNATIVAS, "correta": 0}
    assert cards[termo].tipo == "termo"
    assert set(cards[termo].detalhes) == {"como_funciona", "onde_aparece"}
    assert cards[comum].tipo == "pergunta_resposta"
    assert cards[comum].detalhes == {}


def test_as_listas_mostram_o_tipo_para_o_rafael_decidir() -> None:
    cenario = Cenario()
    conceito = cenario.conceito()
    [multipla] = _propor(cenario, conceito, _multipla())

    [proposta] = cenario.listar_propostas().executar()
    [do_conceito] = (
        ListarCardsDoConceito(cards=cenario.cards, conceitos=cenario.conceitos)
        .executar(conceito_id=conceito)
        .cards
    )
    [listado] = cenario.listar_cards().executar(situacao=SituacaoDoCard.PROPOSTO)

    assert proposta.cards[0].tipo == "multipla_escolha"
    assert proposta.cards[0].detalhes["correta"] == 0
    assert do_conceito.tipo == listado.tipo == "multipla_escolha"
    assert do_conceito.card_id == listado.card_id == multipla


def test_editar_so_o_texto_mantem_as_alternativas() -> None:
    cenario = Cenario()
    [multipla] = _propor(cenario, cenario.conceito(), _multipla())

    cenario.editar_card().executar(card_id=multipla, frente="Enunciado novo?", verso="Nova.")

    conteudo = _card(cenario, multipla).conteudo
    assert isinstance(conteudo, MultiplaEscolha)
    assert (conteudo.frente, conteudo.alternativas, conteudo.correta) == (
        "Enunciado novo?",
        tuple(ALTERNATIVAS),
        0,
    )


def test_editar_as_alternativas_revalida_o_card() -> None:
    cenario = Cenario()
    [multipla] = _propor(cenario, cenario.conceito(), _multipla())

    cenario.editar_card().executar(
        card_id=multipla,
        frente="p",
        verso="r",
        detalhes={"alternativas": ["x", "y", "z", "w"], "correta": 2},
    )
    with pytest.raises(ConteudoDeCardInvalido):
        cenario.editar_card().executar(
            card_id=multipla, frente="p", verso="r", detalhes={"alternativas": ["x"], "correta": 0}
        )

    conteudo = _card(cenario, multipla).conteudo
    assert isinstance(conteudo, MultiplaEscolha)
    assert (conteudo.alternativas, conteudo.correta) == (("x", "y", "z", "w"), 2)


def test_corrigir_um_termo_aprovado_guarda_a_versao_e_mantem_as_camadas() -> None:
    cenario = Cenario()
    [termo] = _propor(cenario, cenario.conceito(), _termo())
    cenario.aprovar_card().executar(card_id=termo)

    CorrigirCard(cards=cenario.cards, ids=cenario.ids, relogio=cenario.relogio).executar(
        card_id=termo, frente="Idempotência", verso="Mesmo resultado ao repetir."
    )

    conteudo = _card(cenario, termo).conteudo
    assert isinstance(conteudo, Termo)
    assert conteudo.verso == "Mesmo resultado ao repetir."
    assert conteudo.onde_aparece == "Pagamentos."


def test_suspensos_mostram_o_tipo_para_dar_para_corrigir() -> None:
    cenario = Cenario()
    [multipla] = _propor(cenario, cenario.conceito(), _multipla())
    cenario.aprovar_card().executar(card_id=multipla)
    SuspenderCard(cards=cenario.cards).executar(card_id=multipla)

    [suspenso] = ListarSuspensos(cards=cenario.cards, conceitos=cenario.conceitos).executar()

    assert suspenso.tipo == "multipla_escolha"
    assert suspenso.detalhes["alternativas"] == ALTERNATIVAS


def test_a_conferencia_recebe_o_tipo_e_os_campos_extras() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica(conferencia=True)
    [multipla] = _propor(cenario, cenario.conceito(), _multipla())

    [para_conferir] = cenario.listar_para_conferir().executar()

    assert para_conferir.card_id == multipla
    assert para_conferir.tipo == "multipla_escolha"
    assert para_conferir.detalhes["correta"] == 0


def test_o_segundo_modelo_corrige_o_texto_e_a_multipla_escolha_continua_valida() -> None:
    cenario = Cenario()
    cenario.ligar_aprovacao_automatica(conferencia=True)
    [multipla] = _propor(cenario, cenario.conceito(), _multipla())

    cenario.dar_parecer().executar(
        card_id=multipla,
        veredito=Veredito.CORRIGIR,
        motivo="enunciado ambíguo",
        modelo="claude-opus-5-5",
        frente="Qual estrutura de dados tem a propriedade de heap?",
        verso=None,
    )

    conteudo = _card(cenario, multipla).conteudo
    assert isinstance(conteudo, MultiplaEscolha)
    assert conteudo.frente == "Qual estrutura de dados tem a propriedade de heap?"
    assert conteudo.alternativas == tuple(ALTERNATIVAS)
