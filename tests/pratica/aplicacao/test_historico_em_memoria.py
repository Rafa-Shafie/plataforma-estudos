"""O fake de revisões cumpre o contrato do histórico."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from tests.pratica.aplicacao.fakes import RepositorioDeRevisoesEmMemoria
from tests.pratica.contrato_do_historico import ContratoDoHistoricoDeRevisoes


class TestHistoricoEmMemoria(ContratoDoHistoricoDeRevisoes):
    @pytest.fixture
    def revisoes(self) -> RepositorioDeRevisoes:
        return RepositorioDeRevisoesEmMemoria()
