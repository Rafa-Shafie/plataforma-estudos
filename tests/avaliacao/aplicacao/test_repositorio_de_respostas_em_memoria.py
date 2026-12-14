"""O fake cumpre o mesmo contrato que o Postgres."""

from __future__ import annotations

import pytest

from estudos.avaliacao.aplicacao.portas import RepositorioDeRespostas
from tests.avaliacao.aplicacao.fakes import RepositorioDeRespostasEmMemoria
from tests.avaliacao.contrato_repositorios import ContratoDoRepositorioDeRespostas


class TestRepositorioDeRespostasEmMemoria(ContratoDoRepositorioDeRespostas):
    @pytest.fixture
    def respostas(self) -> RepositorioDeRespostas:
        return RepositorioDeRespostasEmMemoria()
