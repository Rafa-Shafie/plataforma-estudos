"""Contrato das consultas de histórico do repositório de revisões (ADR 0043).

Mesmo esquema de `contrato_repositorios.py`: o fake e o Postgres precisam se comportar igual.
"""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.revisao import Revisao
from tests.pratica.contrato_repositorios import BASE

DIA = date(2026, 12, 2)


def revisao(numero: int, *, dia: date = DIA, minutos: int = 0) -> Revisao:
    return Revisao(
        id=RevisaoId(UUID(int=numero)),
        card_id=CardId(UUID(int=numero + 100)),
        conceito_id=ConceitoId(UUID(int=1000)),
        nota=Nota.DIFICIL,
        revisada_em=BASE + timedelta(minutes=minutos),
        dia_de_estudo=dia,
        era_nova=numero == 1,
    )


class ContratoDoHistoricoDeRevisoes:
    def test_traz_os_dias_pedidos_do_instante_mais_antigo_ao_mais_novo(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        for numero, minutos in ((3, 5), (2, 1), (1, 5)):  # fora de ordem de propósito
            revisoes.registrar(revisao(numero, minutos=minutos))
        revisoes.registrar(revisao(4, dia=DIA - timedelta(days=1)))
        revisoes.registrar(revisao(5, dia=DIA + timedelta(days=1), minutos=9))

        achadas = revisoes.listar_no_periodo(de=DIA, ate=DIA + timedelta(days=1))

        assert [r.id.int for r in achadas] == [2, 1, 3, 5]  # empate de instante pelo id

    def test_devolve_a_revisao_com_tudo(self, revisoes: RepositorioDeRevisoes) -> None:
        guardada = revisao(1)
        revisoes.registrar(guardada)

        [achada] = revisoes.listar_no_periodo(de=DIA, ate=DIA)

        assert achada == guardada

    def test_o_primeiro_dia_e_o_mais_antigo_e_sem_revisao_nao_ha(
        self, revisoes: RepositorioDeRevisoes
    ) -> None:
        assert revisoes.primeiro_dia_de_estudo() is None

        revisoes.registrar(revisao(1))
        revisoes.registrar(revisao(2, dia=DIA - timedelta(days=3)))

        assert revisoes.primeiro_dia_de_estudo() == DIA - timedelta(days=3)
