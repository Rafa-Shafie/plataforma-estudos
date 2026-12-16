"""O fake de revisões cumpre o contrato do desfazer."""

from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from tests.pratica.aplicacao.fakes import RepositorioDeRevisoesEmMemoria
from tests.pratica.contrato_do_desfazer import ContratoDoDesfazerRevisoes


class TestDesfazerEmMemoria(ContratoDoDesfazerRevisoes):
    @pytest.fixture
    def revisoes(self) -> RepositorioDeRevisoes:
        return RepositorioDeRevisoesEmMemoria()
