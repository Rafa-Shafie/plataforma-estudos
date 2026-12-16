"""Contrato do desfazer no repositório de revisões (ADR 0032): o fake e o Postgres iguais."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from uuid import UUID

from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from estudos.pratica.contratos.card import RevisaoId
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.revisao import AgendaAnterior, Revisao
from tests.pratica.contrato_do_historico import DIA, revisao
from tests.pratica.contrato_repositorios import BASE

ANTES = EstadoDeAgenda(
    vence_em=BASE + timedelta(days=2), por_dia=True, dados_do_algoritmo="fsrs-6:antes"
)


def com_agenda(numero: int, agenda: EstadoDeAgenda | None, *, minutos: int = 0) -> Revisao:
    return replace(revisao(numero, minutos=minutos), agenda_anterior=AgendaAnterior(agenda))


class ContratoDoDesfazerRevisoes:
    def test_guarda_a_agenda_de_antes_e_devolve_igual(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        revisoes.registrar(com_agenda(1, ANTES))
        revisoes.registrar(com_agenda(2, None))

        assert revisoes.obter(RevisaoId(UUID(int=1))) == com_agenda(1, ANTES)
        assert revisoes.obter(RevisaoId(UUID(int=2))) == com_agenda(2, None)

    def test_revisao_de_antes_do_desfazer_volta_sem_agenda_guardada(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        revisoes.registrar(revisao(1))

        achada = revisoes.obter(RevisaoId(UUID(int=1)))

        assert achada is not None
        assert achada.agenda_anterior is None  # diferente de "era novo", que é AgendaAnterior(None)

    def test_obter_o_que_nao_existe(self, revisoes: RepositorioDeRevisoes) -> None:
        assert revisoes.obter(RevisaoId(UUID(int=404))) is None

    def test_a_ultima_valida_e_a_mais_recente_e_ignora_as_anuladas(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        assert revisoes.ultima_valida() is None
        revisoes.registrar(com_agenda(1, None, minutos=1))
        revisoes.registrar(com_agenda(2, None, minutos=2))
        revisoes.registrar(com_agenda(3, None, minutos=3))
        ultima = revisoes.ultima_valida()
        assert ultima is not None
        assert ultima.id.int == 3

        revisoes.anular(replace(com_agenda(3, None, minutos=3), anulada_em=BASE))

        ultima = revisoes.ultima_valida()
        assert ultima is not None
        assert ultima.id.int == 2

    def test_anular_marca_sem_apagar(self, revisoes: RepositorioDeRevisoes) -> None:
        revisoes.registrar(com_agenda(1, ANTES))
        anulada = replace(com_agenda(1, ANTES), anulada_em=BASE + timedelta(minutes=5))

        revisoes.anular(anulada)

        assert revisoes.obter(RevisaoId(UUID(int=1))) == anulada

    def test_anulada_nao_conta_em_nada(self, revisoes: RepositorioDeRevisoes) -> None:
        revisoes.registrar(com_agenda(1, None))  # numero 1 é a revisão de card novo
        revisoes.registrar(com_agenda(2, ANTES, minutos=1))
        assert revisoes.contar_novas_no_dia(DIA) == 1

        revisoes.anular(replace(com_agenda(1, None), anulada_em=BASE))

        assert revisoes.contar_novas_no_dia(DIA) == 0
        assert [r.id.int for r in revisoes.listar_no_periodo(de=DIA, ate=DIA)] == [2]
        assert revisoes.primeiro_dia_de_estudo() == DIA
        revisoes.anular(replace(com_agenda(2, ANTES, minutos=1), anulada_em=BASE))
        assert revisoes.primeiro_dia_de_estudo() is None
