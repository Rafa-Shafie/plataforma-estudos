"""Cards pedidos por um assistente: sem repetir e com limite por pedido (ADR 0027 e ADR 0029)."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.conhecimento.contratos.conceito import ConceitoId, SituacaoDeAprovacao
from estudos.pratica.aplicacao.comandos_de_cards import ComandosDeCardsPelosCasosDeUso
from estudos.pratica.aplicacao.erros import (
    ConceitoDescartado,
    ConceitoInexistente,
    PedidoGrandeDemais,
)
from estudos.pratica.aplicacao.propor_cards_sem_repetir import (
    MAXIMO_DE_CARDS_POR_PEDIDO,
    TAMANHO_MAXIMO_DA_FRENTE,
    TAMANHO_MAXIMO_DO_VERSO,
    ProporCardsSemRepetir,
)
from estudos.pratica.contratos.card import CardProposto, OrigemDoCard
from estudos.pratica.dominio.card import SituacaoDoCard
from estudos.pratica.dominio.erros import ConteudoDeCardInvalido
from tests.pratica.aplicacao.cenario import Cenario


def _caso(cenario: Cenario) -> ProporCardsSemRepetir:
    return ProporCardsSemRepetir(
        cards=cenario.cards,
        conceitos=cenario.conceitos,
        ids=cenario.ids,
        relogio=cenario.relogio,
    )


def _pedidos(*frentes: str) -> list[CardProposto]:
    return [CardProposto(frente=frente, verso="resposta") for frente in frentes]


def test_propoe_com_a_origem_pedida() -> None:
    cenario = Cenario()

    resultado = _caso(cenario).executar(
        conceito_id=cenario.conceito(), cards=_pedidos("O que é?"), origem=OrigemDoCard.DESPEJO
    )

    [card] = cenario.cards.todos()
    assert resultado.card_ids == (card.id,)
    assert resultado.frentes_repetidas == ()
    assert card.origem is OrigemDoCard.DESPEJO
    assert card.situacao is SituacaoDoCard.PROPOSTO


def test_repetir_o_mesmo_pedido_nao_duplica_e_a_resposta_avisa() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    caso = _caso(cenario)
    caso.executar(conceito_id=conceito_id, cards=_pedidos("O que é?"), origem=OrigemDoCard.DESPEJO)

    de_novo = caso.executar(
        conceito_id=conceito_id,
        cards=_pedidos("  o que   É? ", "Custo?"),
        origem=OrigemDoCard.DESPEJO,
    )

    assert de_novo.frentes_repetidas == ("  o que   É? ",)
    assert len(de_novo.card_ids) == 1
    assert len(cenario.cards.todos()) == 2


def test_frentes_iguais_no_mesmo_pedido_entram_uma_vez() -> None:
    cenario = Cenario()

    resultado = _caso(cenario).executar(
        conceito_id=cenario.conceito(),
        cards=_pedidos("Custo?", "custo?"),
        origem=OrigemDoCard.DESPEJO,
    )

    assert len(resultado.card_ids) == 1
    assert resultado.frentes_repetidas == ("custo?",)


def test_card_ativo_ou_descartado_tambem_conta_como_repetido() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    cenario.card_ativo(conceito_id, "Ativo?")
    [descartado] = cenario.cards_propostos(conceito_id, "Descartado?")
    cenario.descartar_card().executar(card_id=descartado)

    resultado = _caso(cenario).executar(
        conceito_id=conceito_id,
        cards=_pedidos("Ativo?", "Descartado?"),
        origem=OrigemDoCard.DESPEJO,
    )

    assert resultado.card_ids == ()
    assert resultado.frentes_repetidas == ("Ativo?", "Descartado?")


def test_a_mesma_frente_em_outro_conceito_nao_e_repeticao() -> None:
    cenario = Cenario()
    cenario.cards_propostos(cenario.conceito(), "Custo?")

    resultado = _caso(cenario).executar(
        conceito_id=cenario.conceito(), cards=_pedidos("Custo?"), origem=OrigemDoCard.DESPEJO
    )

    assert len(resultado.card_ids) == 1


def test_conceito_inexistente_e_recusado_mesmo_sem_cards() -> None:
    with pytest.raises(ConceitoInexistente):
        _caso(Cenario()).executar(
            conceito_id=ConceitoId(UUID(int=999)), cards=[], origem=OrigemDoCard.DESPEJO
        )


def test_conceito_descartado_nao_aceita_cards() -> None:
    cenario = Cenario()

    with pytest.raises(ConceitoDescartado):
        _caso(cenario).executar(
            conceito_id=cenario.conceito(SituacaoDeAprovacao.DESCARTADO),
            cards=_pedidos("O que é?"),
            origem=OrigemDoCard.DESPEJO,
        )


@pytest.mark.parametrize(
    "pedidos",
    [
        _pedidos(*(f"pergunta {n}" for n in range(MAXIMO_DE_CARDS_POR_PEDIDO + 1))),
        [CardProposto(frente="x" * (TAMANHO_MAXIMO_DA_FRENTE + 1), verso="v")],
        [CardProposto(frente="f", verso="x" * (TAMANHO_MAXIMO_DO_VERSO + 1))],
    ],
    ids=["cards demais", "frente longa", "verso longo"],
)
def test_pedido_acima_do_limite_e_recusado_sem_gravar_nada(pedidos: list[CardProposto]) -> None:
    cenario = Cenario()

    with pytest.raises(PedidoGrandeDemais):
        _caso(cenario).executar(
            conceito_id=cenario.conceito(), cards=pedidos, origem=OrigemDoCard.DESPEJO
        )

    assert cenario.cards.todos() == []


def test_card_invalido_nao_deixa_os_outros_pela_metade() -> None:
    cenario = Cenario()

    with pytest.raises(ConteudoDeCardInvalido):
        _caso(cenario).executar(
            conceito_id=cenario.conceito(),
            cards=[*_pedidos("ok"), CardProposto(frente="sem verso", verso=" ")],
            origem=OrigemDoCard.DESPEJO,
        )

    assert cenario.cards.todos() == []


def test_os_comandos_publicados_seguem_a_mesma_regra() -> None:
    cenario = Cenario()
    conceito_id = cenario.conceito()
    cenario.cards_propostos(conceito_id, "Já existe?")
    comandos = ComandosDeCardsPelosCasosDeUso(
        cards=cenario.cards,
        conceitos=cenario.conceitos,
        ids=cenario.ids,
        relogio=cenario.relogio,
    )

    resultado = comandos.propor_sem_repetir(
        conceito_id=conceito_id,
        cards=_pedidos("Já existe?", "Nova?"),
        origem=OrigemDoCard.DESPEJO,
    )

    assert len(resultado.card_ids) == 1
    assert resultado.frentes_repetidas == ("Já existe?",)
