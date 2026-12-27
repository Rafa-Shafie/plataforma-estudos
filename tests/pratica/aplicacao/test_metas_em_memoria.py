"""O fake das metas cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeMetas
from tests.pratica.aplicacao.fakes import RepositorioDeMetasEmMemoria
from tests.pratica.contrato_das_metas import ContratoDasMetas


class TestMetasEmMemoria(ContratoDasMetas):
    @pytest.fixture
    def metas(self) -> RepositorioDeMetas:
        return RepositorioDeMetasEmMemoria()
