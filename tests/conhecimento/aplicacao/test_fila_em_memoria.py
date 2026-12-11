"""O fake do repositório da fila cumpre o mesmo contrato que o Postgres."""

from __future__ import annotations

import pytest

from estudos.conhecimento.aplicacao.portas import RepositorioDaFila
from tests.conhecimento.aplicacao.fakes import RepositorioDaFilaEmMemoria
from tests.conhecimento.contrato_da_fila import ContratoDoRepositorioDaFila


class TestRepositorioDaFilaEmMemoria(ContratoDoRepositorioDaFila):
    @pytest.fixture
    def fila(self) -> RepositorioDaFila:
        return RepositorioDaFilaEmMemoria()
