"""O fake do repositório de despejos cumpre o mesmo contrato que o Postgres."""

from __future__ import annotations

import pytest

from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from tests.ingestao.aplicacao.fakes import RepositorioDeDespejosEmMemoria
from tests.ingestao.contrato_repositorios import ContratoDoRepositorioDeDespejos


class TestRepositorioDeDespejosEmMemoria(ContratoDoRepositorioDeDespejos):
    @pytest.fixture
    def despejos(self) -> RepositorioDeDespejos:
        return RepositorioDeDespejosEmMemoria()
