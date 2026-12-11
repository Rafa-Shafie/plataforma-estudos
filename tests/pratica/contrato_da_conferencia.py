"""O que todo repositório guarda para a conferência (ADR 0046): fake e Postgres."""

from __future__ import annotations

from uuid import UUID

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDaPolitica, RepositorioDeCards
from estudos.pratica.contratos.card import CardId, OrigemDoCard, VersaoId
from estudos.pratica.dominio.card import Aprovador, Card, SituacaoDoCard
from estudos.pratica.dominio.conferencia import Parecer, Veredito
from estudos.pratica.dominio.conteudo import PerguntaResposta
from estudos.pratica.dominio.politica_de_aprovacao import PoliticaDeAprovacao
from tests.pratica.contrato_repositorios import AGORA, CONCEITO, um_card


class ContratoDaConferencia:
    @pytest.fixture
    def cards(self) -> RepositorioDeCards:
        raise NotImplementedError

    @pytest.fixture
    def politica(self) -> RepositorioDaPolitica:
        raise NotImplementedError

    def test_a_espera_e_o_modelo_declarado_vao_e_voltam(self, cards: RepositorioDeCards) -> None:
        card = Card.propor(
            id=CardId(UUID(int=1)),
            conceito_id=CONCEITO,
            conteudo=PerguntaResposta(frente="p1", verso="r1"),
            origem=OrigemDoCard.DESPEJO,
            criado_em=AGORA,
            modelo_declarado="GPT Sol",
        )
        card.aguardar_conferencia()
        cards.salvar(card)

        lido = cards.obter(card.id)

        assert lido is not None
        assert (lido.aguarda_conferencia, lido.modelo_declarado, lido.parecer) == (
            True,
            "GPT Sol",
            None,
        )

    def test_o_parecer_e_a_aprovacao_vao_e_voltam(self, cards: RepositorioDeCards) -> None:
        card = um_card(1, situacao=SituacaoDoCard.PROPOSTO)
        card.aguardar_conferencia()
        cards.salvar(card)
        parecer = Parecer(
            veredito=Veredito.APROVAR, motivo="Certo.", modelo="claude-opus-5-5", em=AGORA
        )
        card.conferir(parecer, conteudo=None, versao_id=VersaoId(UUID(int=9)), versao_da_politica=1)
        cards.salvar(card)

        lido = cards.obter(card.id)

        assert lido is not None
        assert lido.parecer == parecer
        assert lido.aprovacao is not None
        assert lido.aprovacao.por is Aprovador.CONFERENCIA

    def test_a_politica_guarda_a_conferencia(self, politica: RepositorioDaPolitica) -> None:
        assert politica.obter().conferencia is False

        politica.salvar(PoliticaDeAprovacao(ligada=True, mudada_em=AGORA, conferencia=True))

        assert politica.obter() == PoliticaDeAprovacao(
            ligada=True, mudada_em=AGORA, conferencia=True
        )
