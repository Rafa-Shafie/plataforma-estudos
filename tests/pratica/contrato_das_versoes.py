"""Contrato do que o repositório de cards faz com cards suspensos e versões antigas (ADR 0031).

Mesmo esquema de `contrato_repositorios.py`: o fake e o Postgres precisam se comportar igual.
"""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId, VersaoId
from estudos.pratica.dominio.card import SituacaoDoCard, VersaoAnterior
from estudos.pratica.dominio.conteudo import PerguntaResposta
from tests.pratica.contrato_repositorios import (
    AGORA,
    BASE,
    CONCEITO,
    FIM_DO_DIA,
    um_card,
    uma_agenda,
)

OUTRO_CONCEITO = ConceitoId(UUID(int=2000))


def uma_versao(numero: int, *, card: int, minutos: int = 0) -> VersaoAnterior:
    return VersaoAnterior(
        id=VersaoId(UUID(int=numero)),
        card_id=CardId(UUID(int=card)),
        conteudo=PerguntaResposta(frente=f'antes "{numero}": ção', verso=f"r{numero}"),
        substituida_em=BASE + timedelta(minutes=minutos),
    )


class ContratoDasVersoesDeCard:
    def test_suspenso_nao_vence_nao_e_novo_e_e_listado_como_suspenso(
        self, cards: RepositorioDeCards
    ) -> None:
        vencido = uma_agenda(AGORA - timedelta(days=1), por_dia=True)
        cards.salvar(um_card(1, situacao=SituacaoDoCard.SUSPENSO, agenda=vencido))
        cards.salvar(um_card(2, situacao=SituacaoDoCard.SUSPENSO))

        assert not cards.listar_vencidos(agora=AGORA, fim_do_dia_de_estudo=FIM_DO_DIA)
        assert not cards.listar_novos(limite=10)
        suspensos = cards.listar_por_situacao(situacao=SituacaoDoCard.SUSPENSO)
        assert [card.id.int for card in suspensos] == [1, 2]

    def test_versoes_voltam_inteiras_da_mais_antiga_a_mais_nova(
        self, cards: RepositorioDeCards
    ) -> None:
        cards.salvar(um_card(1))
        for numero, minutos in ((13, 5), (12, 1), (11, 5)):  # fora de ordem de propósito
            cards.guardar_versao(uma_versao(numero, card=1, minutos=minutos))

        versoes = cards.versoes_do_conceito(CONCEITO)

        assert [v.id.int for v in versoes] == [12, 11, 13]  # empate de instante pelo id
        assert versoes[0] == uma_versao(12, card=1, minutos=1)

    def test_cada_conceito_ve_so_as_suas_versoes(self, cards: RepositorioDeCards) -> None:
        cards.salvar(um_card(1))
        cards.salvar(um_card(2, conceito_id=OUTRO_CONCEITO))
        cards.guardar_versao(uma_versao(11, card=1))
        cards.guardar_versao(uma_versao(12, card=2))

        assert [v.id.int for v in cards.versoes_do_conceito(OUTRO_CONCEITO)] == [12]
