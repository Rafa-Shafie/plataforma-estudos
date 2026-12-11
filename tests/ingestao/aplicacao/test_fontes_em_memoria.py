"""O contrato das fontes contra o fake."""

from __future__ import annotations

import pytest

from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from tests.ingestao.aplicacao.fakes import RepositorioDeDespejosEmMemoria
from tests.ingestao.contrato_das_fontes import ContratoDasFontes


class TestFontesEmMemoria(ContratoDasFontes):
    @pytest.fixture
    def despejos(self) -> RepositorioDeDespejos:
        return RepositorioDeDespejosEmMemoria()
