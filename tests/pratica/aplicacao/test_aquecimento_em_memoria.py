from __future__ import annotations

import pytest

from estudos.pratica.aplicacao.portas import RepositorioDeRevisoes
from tests.pratica.aplicacao.fakes import RepositorioDeRevisoesEmMemoria
from tests.pratica.contrato_do_aquecimento import ContratoDoAquecimentoNasRevisoes


class TestAquecimentoEmMemoria(ContratoDoAquecimentoNasRevisoes):
    @pytest.fixture
    def revisoes(self) -> RepositorioDeRevisoes:
        return RepositorioDeRevisoesEmMemoria()
