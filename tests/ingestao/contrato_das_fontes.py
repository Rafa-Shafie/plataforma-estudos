"""Achar o despejo pelo card (ADR 0046): o fake e o Postgres precisam se comportar igual."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from estudos.ingestao.aplicacao.textos_dos_cards import TextosDosCards
from estudos.ingestao.contratos.despejo import DespejoId
from estudos.ingestao.dominio.despejo import Despejo
from estudos.pratica.contratos.card import CardId

AGORA = datetime(2026, 12, 11, 15, 0, tzinfo=UTC)


def _card(numero: int) -> CardId:
    return CardId(UUID(int=numero))


def _despejo(numero: int, texto: str, *cards: int) -> Despejo:
    return Despejo(
        id=DespejoId(UUID(int=numero)),
        texto=texto,
        dia_de_estudo=date(2026, 12, 11),
        registrado_em=AGORA + timedelta(minutes=numero),
        card_ids=tuple(_card(c) for c in cards),
    )


class ContratoDasFontes:
    @pytest.fixture
    def despejos(self) -> RepositorioDeDespejos:
        raise NotImplementedError

    def test_acha_o_texto_de_cada_card(self, despejos: RepositorioDeDespejos) -> None:
        despejos.salvar(_despejo(1, "primeiro", 11, 12))
        despejos.salvar(_despejo(2, "segundo", 21))

        textos = TextosDosCards(despejos=despejos).textos([_card(12), _card(21), _card(99)])

        assert textos == {_card(12): "primeiro", _card(21): "segundo"}

    def test_sem_card_pedido_nao_vem_nada(self, despejos: RepositorioDeDespejos) -> None:
        despejos.salvar(_despejo(1, "primeiro", 11))

        assert despejos.listar_dos_cards([]) == []
        assert despejos.listar_dos_cards([_card(99)]) == []
