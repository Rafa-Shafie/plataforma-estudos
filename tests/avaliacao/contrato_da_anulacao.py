"""Contrato da anulação no repositório de respostas (ADR 0032): o fake e o Postgres iguais."""

from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from estudos.avaliacao.aplicacao.portas import RepositorioDeRespostas
from estudos.pratica.contratos.card import RevisaoId
from tests.avaliacao.contrato_repositorios import AGORA, uma_resposta


def _revisao(numero: int) -> RevisaoId:
    return RevisaoId(UUID(int=numero))


class ContratoDaAnulacaoDeRespostas:
    def test_a_resposta_anulada_sai_da_lista_mas_a_posicao_continua_guardada(
        self, respostas: RepositorioDeRespostas
    ) -> None:
        respostas.registrar(
            [
                replace(uma_resposta(1), revisao_id=_revisao(11)),
                replace(uma_resposta(2), revisao_id=_revisao(12)),
            ]
        )

        respostas.anular([_revisao(12)], em=AGORA)

        assert [r.posicao for r in respostas.listar()] == [1]
        assert respostas.ultima_posicao() == 2

    def test_anular_de_novo_ou_o_que_nao_existe_nao_muda_nada(
        self, respostas: RepositorioDeRespostas
    ) -> None:
        respostas.registrar([replace(uma_resposta(1), revisao_id=_revisao(11)), uma_resposta(2)])

        respostas.anular([_revisao(11), _revisao(404)], em=AGORA)
        respostas.anular([_revisao(11)], em=AGORA)
        respostas.anular([], em=AGORA)

        assert [r.posicao for r in respostas.listar()] == [2]

    def test_registrar_de_novo_nao_traz_a_anulada_de_volta(
        self, respostas: RepositorioDeRespostas
    ) -> None:
        anulada = replace(uma_resposta(1), revisao_id=_revisao(11))
        respostas.registrar([anulada])
        respostas.anular([_revisao(11)], em=AGORA)

        respostas.registrar([anulada])  # a releitura do outbox repete posições

        assert list(respostas.listar()) == []

    def test_a_resposta_sem_id_de_revisao_nunca_e_anulada_por_engano(
        self, respostas: RepositorioDeRespostas
    ) -> None:
        respostas.registrar([uma_resposta(1)])

        respostas.anular([_revisao(1)], em=AGORA)

        assert [r.posicao for r in respostas.listar()] == [1]

    def test_guarda_o_id_da_revisao(self, respostas: RepositorioDeRespostas) -> None:
        com_id = replace(uma_resposta(1), revisao_id=_revisao(11))

        respostas.registrar([com_id])

        assert list(respostas.listar()) == [com_id]
