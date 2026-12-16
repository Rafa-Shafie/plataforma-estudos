"""O modelo de leitura do caderno de erros num Postgres de verdade (Testcontainers)."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from estudos.avaliacao.adaptadores.saida.repositorio_de_resultados import (
    RepositorioDeResultadosPostgres,
)
from estudos.avaliacao.aplicacao.portas import RepositorioDeResultados
from tests.avaliacao.contrato_dos_resultados import ContratoDosResultados

pytestmark = pytest.mark.integracao


class TestResultadosPostgres(ContratoDosResultados):
    @pytest.fixture
    def resultados(self, sessao: Session) -> RepositorioDeResultados:
        return RepositorioDeResultadosPostgres(sessao)
