"""Contrato: o repositório guarda e devolve cada tipo de card inteiro (ADR 0056).

A classe não é coletada pelo pytest. O fake e o Postgres herdam e fornecem a fixture `cards`.
"""

from __future__ import annotations

from uuid import UUID

from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId, OrigemDoCard
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from estudos.pratica.dominio.conteudo import ConteudoDoCard, MultiplaEscolha, Termo
from tests.pratica.contrato_repositorios import BASE, CONCEITO

MULTIPLA = MultiplaEscolha(
    frente='Qual é "a" certa? ção',
    verso="A segunda.",
    alternativas=("Primeira", "Segunda", "Terceira", "Quarta"),
    correta=1,
)
TERMO = Termo(
    frente="Idempotência",
    verso="Repetir não muda o resultado.",
    como_funciona="Uma chave evita aplicar duas vezes.",
    onde_aparece="Pagamentos e filas.",
)


def card_do_tipo(numero: int, conteudo: ConteudoDoCard) -> Card:
    return Card(
        id=CardId(UUID(int=numero)),
        conceito_id=CONCEITO,
        conteudo=conteudo,
        origem=OrigemDoCard.ASSISTENTE,
        situacao=SituacaoDoCard.PROPOSTO,
        agenda=None,
        criado_em=BASE,
    )


class ContratoDosTiposDeCard:
    def test_multipla_escolha_volta_com_as_alternativas_e_a_certa(
        self, cards: RepositorioDeCards
    ) -> None:
        cards.salvar(card_do_tipo(1, MULTIPLA))

        guardado = cards.obter(CardId(UUID(int=1)))

        assert guardado is not None
        assert guardado.conteudo == MULTIPLA
        assert guardado.tipo.value == "multipla_escolha"

    def test_termo_volta_com_as_tres_camadas(self, cards: RepositorioDeCards) -> None:
        cards.salvar(card_do_tipo(2, TERMO))

        guardado = cards.obter(CardId(UUID(int=2)))

        assert guardado is not None
        assert guardado.conteudo == TERMO

    def test_editar_os_campos_extras_vale_depois_de_guardar(
        self, cards: RepositorioDeCards
    ) -> None:
        card = card_do_tipo(3, MULTIPLA)
        cards.salvar(card)
        card.editar(
            conteudo=MultiplaEscolha(
                frente="Nova?", verso="v", alternativas=("a", "b", "c"), correta=2
            )
        )
        cards.salvar(card)

        guardado = cards.obter(card.id)

        assert guardado is not None
        assert isinstance(guardado.conteudo, MultiplaEscolha)
        assert (guardado.conteudo.alternativas, guardado.conteudo.correta) == (("a", "b", "c"), 2)
