"""O contrato das fontes contra o Postgres."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.ingestao.adaptadores.saida.repositorio_de_despejos import (
    RepositorioDeDespejosPostgres,
)
from estudos.ingestao.aplicacao.portas import RepositorioDeDespejos
from tests.ingestao.contrato_das_fontes import ContratoDasFontes

pytestmark = pytest.mark.integracao


class TestFontesPostgres(ContratoDasFontes):
    @pytest.fixture
    def despejos(self, sessao: Session) -> RepositorioDeDespejos:
        return RepositorioDeDespejosPostgres(sessao)
