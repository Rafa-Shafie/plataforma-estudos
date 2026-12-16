"""O fake do diário de dúvidas cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeDuvidas
from tests.pratica.aplicacao.fakes import RepositorioDeDuvidasEmMemoria
from tests.pratica.contrato_das_duvidas import ContratoDasDuvidas


class TestDuvidasEmMemoria(ContratoDasDuvidas):
    @pytest.fixture
    def duvidas(self) -> RepositorioDeDuvidas:
        return RepositorioDeDuvidasEmMemoria()
