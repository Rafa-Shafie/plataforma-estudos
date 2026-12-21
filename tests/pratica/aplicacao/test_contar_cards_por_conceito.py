"""ContarCardsPorConceito: só os ativos contam, conceito por conceito."""

from __future__ import annotations

from estudos.pratica.aplicacao.contar_cards_por_conceito import ContarCardsPorConceito
from tests.pratica.aplicacao.cenario import Cenario


def test_conta_so_os_cards_ativos_de_cada_conceito() -> None:
    cenario = Cenario()
    heap = cenario.conceito(nome="Heap")
    pilha = cenario.conceito(nome="Pilha")
    cenario.card_ativo(heap, frente="a")
    cenario.card_ativo(heap, frente="b")
    cenario.card_ativo(pilha, frente="c")
    cenario.cards_propostos(pilha, "ainda não aprovado")

    totais = ContarCardsPorConceito(cards=cenario.cards).executar()

    assert totais == {heap: 2, pilha: 1}


def test_sem_cards_ativos_nao_ha_totais() -> None:
    assert ContarCardsPorConceito(cards=Cenario().cards).executar() == {}
