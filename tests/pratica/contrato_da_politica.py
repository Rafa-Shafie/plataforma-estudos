"""Contrato do interruptor e do rastro da aprovação (ADR 0042): fake e Postgres iguais."""

from __future__ import annotations

from datetime import timedelta

from estudos.pratica.aplicacao.portas import RepositorioDaPolitica, RepositorioDeCards
from estudos.pratica.dominio.card import Aprovacao, Aprovador, SituacaoDoCard
from estudos.pratica.dominio.politica_de_aprovacao import PoliticaDeAprovacao
from tests.pratica.contrato_repositorios import BASE, um_card


class ContratoDaPolitica:
    def test_sem_nada_guardado_esta_desligada(self, politica: RepositorioDaPolitica) -> None:
        assert politica.obter() == PoliticaDeAprovacao(ligada=False, mudada_em=None)

    def test_guarda_a_ultima_mudanca(self, politica: RepositorioDaPolitica) -> None:
        politica.salvar(PoliticaDeAprovacao(ligada=True, mudada_em=BASE))
        politica.salvar(PoliticaDeAprovacao(ligada=False, mudada_em=BASE + timedelta(hours=1)))

        assert politica.obter() == PoliticaDeAprovacao(
            ligada=False, mudada_em=BASE + timedelta(hours=1)
        )


class ContratoDoRastroDeAprovacao:
    def test_o_rastro_e_o_motivo_voltam_com_o_card(self, cards: RepositorioDeCards) -> None:
        aprovado = um_card(1, situacao=SituacaoDoCard.PROPOSTO)
        aprovacao = Aprovacao(em=BASE, por=Aprovador.POLITICA, versao_da_politica=1)
        aprovado.aprovar(aprovacao)
        segurado = um_card(2, situacao=SituacaoDoCard.PROPOSTO)
        segurado.segurar("Frente muito parecida com “p1”.")

        cards.salvar(aprovado)
        cards.salvar(segurado)

        um, dois = cards.obter(aprovado.id), cards.obter(segurado.id)
        assert um is not None
        assert dois is not None
        assert (um.aprovacao, um.retido_por) == (aprovacao, None)
        assert (dois.aprovacao, dois.retido_por) == (None, "Frente muito parecida com “p1”.")

    def test_voltar_para_a_fila_apaga_o_rastro(self, cards: RepositorioDeCards) -> None:
        card = um_card(1, situacao=SituacaoDoCard.PROPOSTO)
        card.aprovar(Aprovacao(em=BASE, por=Aprovador.LOTE))
        cards.salvar(card)

        card.devolver_a_fila()
        cards.salvar(card)

        guardado = cards.obter(card.id)
        assert guardado is not None
        assert (guardado.situacao, guardado.aprovacao) == (SituacaoDoCard.PROPOSTO, None)

    def test_travar_nao_atrapalha_quem_esta_sozinho(self, cards: RepositorioDeCards) -> None:
        cards.travar_propostas()
        cards.travar_propostas()  # a mesma transação pode pedir de novo

        cards.salvar(um_card(1))
        assert cards.obter(um_card(1).id) is not None
