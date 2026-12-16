"""O fake do caderno de erros cumpre o contrato."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeTentativas
from tests.pratica.aplicacao.fakes import RepositorioDeTentativasEmMemoria
from tests.pratica.contrato_das_tentativas import ContratoDasTentativas


class TestTentativasEmMemoria(ContratoDasTentativas):
    @pytest.fixture
    def tentativas(self) -> RepositorioDeTentativas:
        return RepositorioDeTentativasEmMemoria()
