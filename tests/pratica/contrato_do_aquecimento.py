"""O que o aquecimento pede ao repositório de revisões (ADR 0062): o fake e o Postgres iguais."""

from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from estudos.pratica.contratos.card import CardId
from tests.pratica.contrato_do_historico import DIA, revisao
from tests.pratica.contrato_repositorios import BASE


class ContratoDoAquecimentoNasRevisoes:
    def test_guarda_que_a_revisao_veio_do_aquecimento(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        guardada = replace(revisao(1), aquecimento=True)
        revisoes.registrar(guardada)

        assert revisoes.obter(guardada.id) == guardada

    def test_conta_os_aquecimentos_do_dia_sem_os_anulados(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        revisoes.registrar(replace(revisao(1), aquecimento=True))
        revisoes.registrar(replace(revisao(2, minutos=1), aquecimento=True))
        revisoes.registrar(revisao(3, minutos=2))
        revisoes.anular(replace(revisao(2, minutos=1), aquecimento=True, anulada_em=BASE))

        assert revisoes.contar_aquecimentos_no_dia(DIA) == 1

    def test_a_ultima_valida_de_cada_card_dos_conceitos_pedidos(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        card, conceito = CardId(UUID(int=900)), ConceitoId(UUID(int=901))
        antiga = replace(revisao(1), card_id=card, conceito_id=conceito)
        nova = replace(revisao(2, minutos=5), card_id=card, conceito_id=conceito)
        anulada = replace(revisao(3, minutos=9), card_id=card, conceito_id=conceito)
        de_outro = replace(revisao(4, minutos=7), conceito_id=ConceitoId(UUID(int=902)))
        for item in (antiga, nova, anulada, de_outro):
            revisoes.registrar(item)
        revisoes.anular(replace(anulada, anulada_em=BASE))

        assert list(revisoes.ultimas_dos_conceitos([conceito])) == [nova]
        assert list(revisoes.ultimas_dos_conceitos([])) == []
