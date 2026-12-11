"""O que todo repositório de cards faz com o Arquivo (ADR 0045): fake e Postgres."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.dominio.card import Card, SituacaoDoCard
from tests.pratica.contrato_repositorios import AGORA, CONCEITO, um_card, uma_agenda

FIM_DO_DIA = AGORA + timedelta(hours=12)


def _guardado(card: Card) -> Card:
    card.arquivar(AGORA)
    return card


def _ids(cards: Sequence[Card]) -> list[int]:
    return [card.id.int for card in cards]


class ContratoDoArquivo:
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        raise NotImplementedError

    def test_a_data_do_arquivo_vai_e_volta(self, cards: RepositorioDeCards) -> None:
        cards.salvar(_guardado(um_card(1)))

        card = cards.obter(um_card(1).id)

        assert card is not None
        assert card.arquivado_em == AGORA
        card.trazer_de_volta()
        cards.salvar(card)
        assert _ids(cards.listar_arquivados()) == []

    def test_o_guardado_so_aparece_no_arquivo_e_no_conceito(
        self, cards: RepositorioDeCards
    ) -> None:
        ontem = AGORA - timedelta(days=1)
        daqui_a_pouco = AGORA + timedelta(minutes=5)
        cards.salvar(_guardado(um_card(1, agenda=uma_agenda(ontem, por_dia=True))))
        cards.salvar(_guardado(um_card(2, agenda=uma_agenda(daqui_a_pouco, por_dia=False))))
        cards.salvar(_guardado(um_card(3)))
        cards.salvar(um_card(4))

        vencidos = cards.listar_vencidos(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)
        aguardando = cards.vencimentos_aguardando(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)

        assert (_ids(vencidos), list(aguardando)) == ([], [])
        assert _ids(cards.listar_novos(limite=10)) == [4]
        assert _ids(cards.listar_por_situacao(situacao=SituacaoDoCard.ATIVO)) == [4]
        assert _ids(cards.listar_arquivados()) == [1, 2, 3]
        do_conceito = cards.listar_do_conceito(conceito_id=CONCEITO, situacao=SituacaoDoCard.ATIVO)
        assert _ids(do_conceito) == [1, 2, 3, 4]
