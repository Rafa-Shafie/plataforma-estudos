"""Contrato da listagem de despejos por período (ADR 0043): fake e Postgres iguais."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from estudos.ingestao.contratos.despejo import DespejoId
from estudos.ingestao.dominio.despejo import Despejo
from estudos.pratica.contratos.card import CardId

DIA = date(2026, 12, 7)
AGORA = datetime(2026, 12, 7, 15, 0, tzinfo=UTC)


def despejo(numero: int, *, dia: date = DIA, minutos: int = 0) -> Despejo:
    return Despejo(
        id=DespejoId(UUID(int=numero)),
        texto=f"despejo {numero}",
        dia_de_estudo=dia,
        registrado_em=AGORA + timedelta(minutes=minutos),
        conceito_ids=(ConceitoId(UUID(int=numero + 100)),),
        card_ids=(CardId(UUID(int=numero + 200)), CardId(UUID(int=numero + 300))),
    )


class ContratoDaListagemDeDespejos:
    def test_traz_os_dias_pedidos_do_mais_antigo_ao_mais_novo(
        self, despejos: RepositorioDeDespejos
    ) -> None:
        despejos.salvar(despejo(2, minutos=10))
        despejos.salvar(despejo(1, minutos=5))
        despejos.salvar(despejo(3, dia=DIA - timedelta(days=1)))

        [primeiro, segundo] = despejos.listar_no_periodo(de=DIA, ate=DIA)

        assert (primeiro.id.int, segundo.id.int) == (1, 2)
        assert len(primeiro.conceito_ids) == 1
        assert primeiro.card_ids == despejo(1).card_ids

    def test_periodo_sem_despejo_vem_vazio(self, despejos: RepositorioDeDespejos) -> None:
        despejos.salvar(despejo(1))

        assert list(despejos.listar_no_periodo(de=date(2026, 1, 1), ate=date(2026, 1, 31))) == []
