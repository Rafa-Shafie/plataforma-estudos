"""O fake dos resultados cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.avaliacao.aplicacao.portas import RepositorioDeResultados
from tests.avaliacao.aplicacao.fakes import RepositorioDeResultadosEmMemoria
from tests.avaliacao.contrato_dos_resultados import ContratoDosResultados


class TestResultadosEmMemoria(ContratoDosResultados):
    @pytest.fixture
    def resultados(self) -> RepositorioDeResultados:
        return RepositorioDeResultadosEmMemoria()
